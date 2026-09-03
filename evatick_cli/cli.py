from __future__ import annotations

import json
import platform
import sys
from pathlib import Path
from typing import Any, Callable, TypeVar
from urllib.parse import quote, urlencode

import click

from evatick_cli import __version__
from evatick_cli.config import (
    CliConfiguration,
    ConfigurationError,
    default_configuration_path,
    load_configuration,
    save_configuration,
)
from evatick_cli.http_client import EvaTickHttpClient, InvocationError
from evatick_cli.output import export_result
from evatick_cli.serialization import SerializationError, dumps

DEFAULT_SERVER_URL = "https://api.evatick.com"

F = TypeVar("F", bound=Callable[..., Any])


class EvaTickRoot(click.Group):
    """Render compact deterministic root help for people and models."""

    def format_help(self, ctx: click.Context, formatter: click.HelpFormatter) -> None:
        formatter.write("NAME\n    eva\n\n")
        formatter.write("PURPOSE\n    通过 EVA 查询股票、指数、国内与国际期货、交易所加密货币及服务端本地数据。\n\n")
        formatter.write("USAGE\n    eva [--config PATH] [--server-url URL] [--api-key KEY] COMMAND [OPTIONS]\n\n")
        formatter.write("OPTIONS\n    --config PATH\n    --server-url URL\n    --api-key KEY\n\n")
        formatter.write("COMMANDS\n")
        for name in self.list_commands(ctx):
            formatter.write(f"    {name}\n")


def data_options(function: F) -> F:
    decorators = [
        click.option("--limit", type=click.IntRange(min=1)),
        click.option("--output", type=click.Path(path_type=Path)),
        click.option("--format", "output_format", type=click.Choice(["json", "jsonl", "csv", "parquet"])),
        click.option("--overwrite", is_flag=True, default=False),
        click.option("--timeout", type=click.FloatRange(min=0.1), default=120.0, show_default=True),
        click.option("--retries", type=click.IntRange(min=0), default=2, show_default=True),
    ]
    for decorator in reversed(decorators):
        function = decorator(function)
    return function


def _client(timeout: float, retries: int) -> EvaTickHttpClient:
    params = click.get_current_context().find_root().params
    return EvaTickHttpClient(params["server_url"], timeout, retries, params["api_key"])


def _emit(
    value: Any,
    *,
    limit: int | None,
    output: Path | None,
    output_format: str | None,
    overwrite: bool,
) -> None:
    if output is None:
        if output_format is not None:
            raise click.UsageError("--format requires --output")
        click.echo(dumps(value, limit=limit))
        return
    click.echo(dumps(export_result(
        value,
        output=output,
        output_format=output_format,
        overwrite=overwrite,
        limit=limit,
    )))


def _query(values: dict[str, Any]) -> str:
    return urlencode({key: value for key, value in values.items() if value is not None})


def _resolve(
    client: EvaTickHttpClient,
    symbol: str,
    instrument_type: str,
    capability: str,
    venue: str | None = None,
) -> str:
    return client.resolve(symbol, instrument_type, capability, venue)


@click.group(cls=EvaTickRoot)
@click.option(
    "--config",
    "configuration_path",
    type=click.Path(path_type=Path, dir_okay=False),
    default=None,
    help="统一配置文件路径。",
)
@click.option(
    "--server-url",
    envvar="EVA_SERVER_URL",
    default=None,
)
@click.option("--api-key", envvar="EVA_API_KEY", default=None, hidden=True)
def cli(configuration_path: Path | None, server_url: str | None, api_key: str | None) -> None:
    """EVA market data client."""
    path = (configuration_path or default_configuration_path()).expanduser()
    configuration = load_configuration(path)
    context = click.get_current_context()
    context.params["configuration_path"] = path
    context.params["server_url"] = server_url or configuration.base_url or DEFAULT_SERVER_URL
    context.params["api_key"] = api_key or configuration.api_key


@cli.group("config")
def config_group() -> None:
    """Manage the unified CLI configuration file."""


@config_group.command("set")
@click.option("--base-url")
@click.option("--api-key", hidden=True)
def config_set_command(base_url: str | None, api_key: str | None) -> None:
    if base_url is None and api_key is None:
        raise click.UsageError("at least one of --base-url or --api-key is required")
    root = click.get_current_context().find_root()
    path: Path = root.params["configuration_path"]
    current = load_configuration(path)
    updated = CliConfiguration(
        base_url=base_url if base_url is not None else current.base_url,
        api_key=api_key if api_key is not None else current.api_key,
    )
    if updated.base_url and not updated.base_url.startswith(("http://", "https://")):
        raise click.UsageError("--base-url must start with http:// or https://")
    save_configuration(path, updated)
    click.echo(dumps({"path": str(path.resolve()), "updated": True}))


@config_group.command("show")
def config_show_command() -> None:
    root = click.get_current_context().find_root()
    path: Path = root.params["configuration_path"]
    configuration = load_configuration(path)
    click.echo(dumps({
        "path": str(path.resolve()),
        "base_url": configuration.base_url,
        "api_key": "********" if configuration.api_key else None,
    }))


@cli.command("health")
@click.option("--timeout", type=click.FloatRange(min=0.1), default=10.0)
@click.option("--retries", type=click.IntRange(min=0), default=0)
def health_command(timeout: float, retries: int) -> None:
    response = _client(timeout, retries).request("GET", "/v1/health")
    click.echo(dumps(response.get("data", {})))


@cli.command("version")
def version_command() -> None:
    click.echo(dumps({
        "eva_cli": __version__,
        "eva_server_api": "v1",
        "python": platform.python_version(),
    }))


@cli.group("instrument")
def instrument_group() -> None:
    """Discover and resolve canonical instruments."""


@instrument_group.command("list")
@click.option("--type", "instrument_type", type=click.Choice(["equity", "index", "future", "crypto"]))
@click.option("--venue")
@click.option("--publisher")
@click.option("--capability", type=click.Choice(["quote", "bars", "constituents"]))
@click.option("--cursor")
@data_options
def instrument_list_command(
    instrument_type: str | None,
    venue: str | None,
    publisher: str | None,
    capability: str | None,
    cursor: str | None,
    **options: Any,
) -> None:
    limit = options["limit"] or 100
    query_string = _query({
        "instrument_type": instrument_type,
        "venue": venue,
        "publisher": publisher,
        "capability": capability,
        "cursor": cursor,
        "limit": min(limit, 1000),
    })
    response = _client(options["timeout"], options["retries"]).request(
        "GET",
        f"/v1/instruments?{query_string}",
    )
    _emit(
        {"items": response.get("data", []), "next_cursor": response.get("page", {}).get("next_cursor")},
        limit=None,
        output=options["output"],
        output_format=options["output_format"],
        overwrite=options["overwrite"],
    )


@instrument_group.command("search")
@click.option("--query", required=True)
@click.option("--type", "instrument_type", type=click.Choice(["equity", "index", "future", "crypto"]))
@click.option("--venue")
@click.option("--publisher")
@click.option("--capability", type=click.Choice(["quote", "bars", "constituents"]))
@data_options
def instrument_search_command(
    query: str,
    instrument_type: str | None,
    venue: str | None,
    publisher: str | None,
    capability: str | None,
    **options: Any,
) -> None:
    limit = min(options["limit"] or 20, 200)
    query_string = _query({
        "q": query,
        "instrument_type": instrument_type,
        "venue": venue,
        "publisher": publisher,
        "capability": capability,
        "limit": limit,
    })
    response = _client(options["timeout"], options["retries"]).request(
        "GET",
        f"/v1/instrument-search?{query_string}",
    )
    _emit(
        response.get("data", []),
        limit=limit,
        output=options["output"],
        output_format=options["output_format"],
        overwrite=options["overwrite"],
    )


@instrument_group.command("resolve")
@click.option("--query", required=True)
@click.option("--type", "instrument_type", type=click.Choice(["equity", "index", "future", "crypto"]))
@click.option("--venue")
@click.option("--publisher")
@click.option("--capability", type=click.Choice(["quote", "bars", "constituents"]))
@click.option("--timeout", type=click.FloatRange(min=0.1), default=120.0)
@click.option("--retries", type=click.IntRange(min=0), default=2)
def instrument_resolve_command(
    query: str,
    instrument_type: str | None,
    venue: str | None,
    publisher: str | None,
    capability: str | None,
    timeout: float,
    retries: int,
) -> None:
    context = {
        "instrument_type": instrument_type,
        "venue": venue,
        "publisher": publisher,
        "capability": capability,
    }
    response = _client(timeout, retries).request(
        "POST",
        "/v1/instrument-resolve",
        {"query": query, "context": {key: value for key, value in context.items() if value is not None}},
    )
    click.echo(dumps(response.get("data", {})))


@instrument_group.command("show")
@click.option("--id", "instrument_id", required=True)
@click.option("--timeout", type=click.FloatRange(min=0.1), default=120.0)
@click.option("--retries", type=click.IntRange(min=0), default=2)
def instrument_show_command(instrument_id: str, timeout: float, retries: int) -> None:
    response = _client(timeout, retries).request(
        "GET", f"/v1/instruments/{quote(instrument_id, safe='')}"
    )
    click.echo(dumps(response.get("data", {})))


@cli.group("local-data")
def local_data_group() -> None:
    """Inspect instruments stored in the server's local data warehouse."""


@local_data_group.command("list")
@click.option("--query")
@click.option("--type", "instrument_type", type=click.Choice(["equity", "index", "future", "crypto"]))
@click.option("--market", type=click.Choice(["CN", "GLOBAL"], case_sensitive=False))
@click.option("--interval", type=click.Choice(["1m", "1d"]))
@click.option("--limit", type=click.IntRange(min=1, max=100), default=30, show_default=True)
@click.option("--offset", type=click.IntRange(min=0), default=0, show_default=True)
@click.option("--timeout", type=click.FloatRange(min=0.1), default=120.0, show_default=True)
@click.option("--retries", type=click.IntRange(min=0), default=2, show_default=True)
def local_data_list_command(
    query: str | None,
    instrument_type: str | None,
    market: str | None,
    interval: str | None,
    limit: int,
    offset: int,
    timeout: float,
    retries: int,
) -> None:
    query_string = _query({
        "q": query,
        "type": instrument_type,
        "market": market.upper() if market else None,
        "interval": interval,
        "limit": limit,
        "offset": offset,
    })
    response = _client(timeout, retries).request(
        "GET", f"/v1/local-data/instruments?{query_string}"
    )
    click.echo(dumps({
        "items": response.get("data", []),
        "page": response.get("page", {}),
        "storage": response.get("meta", {}).get("storage"),
    }))


def quote_command(instrument_type: str) -> Callable[..., None]:
    @click.command("quotes")
    @click.option("--symbol", required=True)
    @click.option("--timeout", type=click.FloatRange(min=0.1), default=120.0)
    @click.option("--retries", type=click.IntRange(min=0), default=2)
    def command(symbol: str, timeout: float, retries: int) -> None:
        client = _client(timeout, retries)
        instrument_id = _resolve(client, symbol, instrument_type, "quote")
        response = client.request(
            "GET", f"/v1/instruments/{quote(instrument_id, safe='')}/quote"
        )
        click.echo(dumps(response.get("data", {})))
    return command


def bars_command(instrument_type: str) -> Callable[..., None]:
    default_adjustment = "forward" if instrument_type == "equity" else "none"

    @click.command("bars")
    @click.option("--symbol", required=True)
    @click.option("--interval", type=click.Choice(["1m", "5m", "15m", "30m", "60m", "1d", "1w", "1mo"]), default="1d")
    @click.option("--start")
    @click.option("--end")
    @click.option(
        "--adjustment",
        type=click.Choice(["none", "forward", "backward"]),
        default=default_adjustment,
        show_default=True,
    )
    @click.option("--as-of")
    @data_options
    def command(
        symbol: str,
        interval: str,
        start: str | None,
        end: str | None,
        adjustment: str,
        as_of: str | None,
        **options: Any,
    ) -> None:
        client = _client(options["timeout"], options["retries"])
        instrument_id = _resolve(client, symbol, instrument_type, "bars")
        query_string = _query({
            "interval": interval,
            "start": start,
            "end": end,
            "adjustment": adjustment,
            "as_of": as_of,
        })
        response = client.request(
            "GET",
            f"/v1/instruments/{quote(instrument_id, safe='')}/bars?{query_string}",
        )
        _emit(
            response.get("data", []),
            limit=options["limit"],
            output=options["output"],
            output_format=options["output_format"],
            overwrite=options["overwrite"],
        )
    return command


@cli.group("stock")
def stock_group() -> None:
    """Query mainland A-share data."""


stock_group.add_command(quote_command("equity"))
stock_group.add_command(bars_command("equity"))


@cli.group("index")
def index_group() -> None:
    """Query SSE, SZSE, and CSI index data."""


index_group.add_command(quote_command("index"))
index_group.add_command(bars_command("index"))


@cli.group("futures")
def futures_group() -> None:
    """Query mainland futures and global commodity reference series."""


futures_group.add_command(quote_command("future"))
futures_group.add_command(bars_command("future"))


@cli.group("crypto")
def crypto_group() -> None:
    """Query exchange-scoped cryptocurrency market data."""


@crypto_group.command("quotes")
@click.option("--symbol", required=True)
@click.option(
    "--venue",
    required=True,
    type=click.Choice(["BINANCE", "COINBASE"], case_sensitive=False),
)
@click.option("--timeout", type=click.FloatRange(min=0.1), default=120.0)
@click.option("--retries", type=click.IntRange(min=0), default=2)
def crypto_quotes_command(
    symbol: str,
    venue: str,
    timeout: float,
    retries: int,
) -> None:
    client = _client(timeout, retries)
    instrument_id = _resolve(client, symbol, "crypto", "quote", venue.upper())
    response = client.request(
        "GET", f"/v1/instruments/{quote(instrument_id, safe='')}/quote"
    )
    click.echo(dumps(response.get("data", {})))


@crypto_group.command("bars")
@click.option("--symbol", required=True)
@click.option(
    "--venue",
    required=True,
    type=click.Choice(["BINANCE", "COINBASE"], case_sensitive=False),
)
@click.option("--interval", type=click.Choice(["1m", "5m", "15m", "30m", "60m", "1d", "1w", "1mo"]), default="1d")
@click.option("--start")
@click.option("--end")
@data_options
def crypto_bars_command(
    symbol: str,
    venue: str,
    interval: str,
    start: str | None,
    end: str | None,
    **options: Any,
) -> None:
    client = _client(options["timeout"], options["retries"])
    instrument_id = _resolve(client, symbol, "crypto", "bars", venue.upper())
    query_string = _query({
        "interval": interval,
        "start": start,
        "end": end,
        "adjustment": "none",
    })
    response = client.request(
        "GET",
        f"/v1/instruments/{quote(instrument_id, safe='')}/bars?{query_string}",
    )
    _emit(
        response.get("data", []),
        limit=options["limit"],
        output=options["output"],
        output_format=options["output_format"],
        overwrite=options["overwrite"],
    )


@index_group.command("constituents")
@click.option("--symbol", required=True)
@click.option("--as-of")
@data_options
def index_constituents_command(symbol: str, as_of: str | None, **options: Any) -> None:
    client = _client(options["timeout"], options["retries"])
    instrument_id = _resolve(client, symbol, "index", "constituents")
    suffix = f"?{_query({'as_of': as_of})}" if as_of else ""
    response = client.request(
        "GET", f"/v1/indices/{quote(instrument_id, safe='')}/constituents{suffix}"
    )
    _emit(
        response.get("data", []),
        limit=options["limit"],
        output=options["output"],
        output_format=options["output_format"],
        overwrite=options["overwrite"],
    )


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    try:
        cli.main(prog_name="eva", standalone_mode=False)
    except click.UsageError as error:
        _fail("INVALID_ARGUMENT", error.format_message(), False, 2)
    except SerializationError as error:
        _fail(error.code, error.message, False, 1)
    except InvocationError as error:
        _fail(error.code, error.message, error.retryable, 1)
    except ConfigurationError as error:
        _fail("INVALID_CONFIGURATION", str(error), False, 1)


def _fail(code: str, message: str, retryable: bool, exit_code: int) -> None:
    click.echo(json.dumps(
        {"code": code, "message": message, "retryable": retryable},
        ensure_ascii=False,
        separators=(",", ":"),
    ), err=True)
    raise SystemExit(exit_code)
