from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from scripts.build_npm_packages import build_package
from tests.test_http_server_mode import EvaServerFixture, _EvaHandler


@pytest.fixture(scope="module")
def node_cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    package = tmp_path_factory.mktemp("node-cli") / "cli"
    build_package(package)
    return package / "bin" / "eva.js"


def run_node(
    executable: Path,
    *arguments: str,
    environment_overrides: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment.update(environment_overrides or {})
    return subprocess.run(
        ["node", str(executable), *arguments],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=environment,
        check=False,
    )


def test_node_cli_has_machine_readable_help_version_and_errors(node_cli: Path) -> None:
    root = run_node(node_cli, "--help")
    version = run_node(node_cli, "version")
    invalid = run_node(node_cli, "stock", "bars", "--unknown")

    assert root.returncode == 0
    assert root.stderr == ""
    assert root.stdout.startswith("NAME\n    eva\n\nPURPOSE\n")
    assert json.loads(version.stdout)["node"]
    assert invalid.returncode == 2
    assert invalid.stdout == ""
    assert json.loads(invalid.stderr) == {
        "code": "INVALID_ARGUMENT",
        "message": "No such option: --unknown",
        "retryable": False,
    }


def test_every_node_leaf_command_has_offline_help(node_cli: Path) -> None:
    paths = [
        ("health",), ("version",), ("config", "set"), ("config", "show"),
        ("instrument", "list"), ("instrument", "search"),
        ("instrument", "resolve"), ("instrument", "show"),
        ("local-data", "list"),
        ("stock", "quotes"), ("stock", "bars"),
        ("index", "quotes"), ("index", "bars"), ("index", "constituents"),
        ("futures", "quotes"), ("futures", "bars"),
        ("crypto", "quotes"), ("crypto", "bars"),
    ]
    for command_path in paths:
        result = run_node(node_cli, *command_path, "--help")
        assert result.returncode == 0, (command_path, result.stderr)
        assert result.stderr == ""
        assert "Options:" in result.stdout

    stock_bars = run_node(node_cli, "stock", "bars", "--help")
    assert "[default: forward]" in stock_bars.stdout


def test_node_configuration_is_local_secure_and_masks_keys(
    node_cli: Path, tmp_path: Path,
) -> None:
    configuration = tmp_path / "config.json"
    configured = run_node(
        node_cli, "--config", str(configuration), "config", "set",
        "--base-url", "http://127.0.0.1:8765", "--api-key", "eva_test_secret",
    )
    shown = run_node(node_cli, "--config", str(configuration), "config", "show")

    assert configured.returncode == 0, configured.stderr
    assert json.loads(shown.stdout) == {
        "path": str(configuration.resolve()),
        "base_url": "http://127.0.0.1:8765",
        "api_key": "********",
    }
    assert "eva_test_secret" not in shown.stdout
    if os.name != "nt":
        assert configuration.stat().st_mode & 0o777 == 0o600


def test_node_cli_matches_server_paths_and_authentication(node_cli: Path) -> None:
    with EvaServerFixture() as url:
        health = run_node(node_cli, "--server-url", url, "--api-key", "eva_test_secret", "health")
        listing = run_node(
            node_cli, "--server-url", url, "instrument", "list",
            "--type", "equity", "--limit", "1",
        )
        quote = run_node(
            node_cli, "--server-url", url, "stock", "quotes", "--symbol", "000001",
        )
        bars = run_node(
            node_cli, "--server-url", url, "stock", "bars", "--symbol", "000001",
            "--interval", "5m", "--start", "2026-08-01", "--end", "2026-08-15",
            "--as-of", "2026-08-15", "--limit", "1",
        )
        raw_bars = run_node(
            node_cli, "--server-url", url, "stock", "bars", "--symbol", "000001",
            "--interval", "1d", "--start", "2026-08-14", "--end", "2026-08-15",
            "--adjustment", "none", "--limit", "1",
        )

    assert json.loads(health.stdout) == {"status": "ok", "providers": 1}
    assert json.loads(listing.stdout)["next_cursor"] == "next-page"
    assert json.loads(quote.stdout) == {"last": "11.11"}
    assert json.loads(bars.stdout) == [
        {"trading_date": "2026-08-14", "close": "11.11"},
    ]
    assert raw_bars.returncode == 0, raw_bars.stderr
    assert _EvaHandler.authorization_headers[0] == "Bearer eva_test_secret"
    assert ("POST", "/v1/instrument-resolve", {
        "query": "000001",
        "context": {"instrument_type": "equity", "capability": "bars"},
    }) in _EvaHandler.requests
    assert ("GET", (
        "/v1/instruments/cn%3Aequity%3AXSHE%3A000001/bars?"
        "interval=5m&start=2026-08-01&end=2026-08-15&adjustment=forward&as_of=2026-08-15"
    ), None) in _EvaHandler.requests
    assert ("GET", (
        "/v1/instruments/cn%3Aequity%3AXSHE%3A000001/bars?"
        "interval=1d&start=2026-08-14&end=2026-08-15&adjustment=none"
    ), None) in _EvaHandler.requests


def test_node_canonical_instrument_id_skips_redundant_resolution(node_cli: Path) -> None:
    with EvaServerFixture() as url:
        quote = run_node(
            node_cli, "--server-url", url, "stock", "quotes",
            "--symbol", "cn:equity:XSHE:000001",
        )

    assert quote.returncode == 0
    assert not any(method == "POST" for method, _path, _body in _EvaHandler.requests)
    assert ("GET", "/v1/instruments/cn%3Aequity%3AXSHE%3A000001/quote", None) in _EvaHandler.requests


def test_node_crypto_commands_require_and_preserve_exchange_venue(node_cli: Path) -> None:
    missing = run_node(node_cli, "crypto", "quotes", "--symbol", "BTC-USDT")
    with EvaServerFixture() as url:
        quote = run_node(
            node_cli, "--server-url", url, "crypto", "quotes",
            "--symbol", "BTC-USDT", "--venue", "BINANCE",
        )
        bars = run_node(
            node_cli, "--server-url", url, "crypto", "bars",
            "--symbol", "BTC-USDT", "--venue", "COINBASE",
            "--interval", "1m", "--limit", "1",
        )

    assert missing.returncode == 2
    assert "--venue" in json.loads(missing.stderr)["message"]
    assert json.loads(quote.stdout) == {"last": "11.11"}
    assert json.loads(bars.stdout) == [
        {"trading_date": "2026-08-14", "close": "11.11"},
    ]
    assert ("POST", "/v1/instrument-resolve", {
        "query": "BTC-USDT",
        "context": {
            "instrument_type": "crypto", "capability": "quote", "venue": "BINANCE",
        },
    }) in _EvaHandler.requests
    assert ("POST", "/v1/instrument-resolve", {
        "query": "BTC-USDT",
        "context": {
            "instrument_type": "crypto", "capability": "bars", "venue": "COINBASE",
        },
    }) in _EvaHandler.requests


def test_node_futures_commands_resolve_and_query_daily_exchange_data(node_cli: Path) -> None:
    with EvaServerFixture() as url:
        listing = run_node(
            node_cli, "--server-url", url, "instrument", "list",
            "--type", "future", "--limit", "1",
        )
        quote = run_node(
            node_cli, "--server-url", url, "futures", "quotes", "--symbol", "IF2609",
        )
        bars = run_node(
            node_cli, "--server-url", url, "futures", "bars", "--symbol", "IF2609",
            "--interval", "1d", "--start", "2026-08-01", "--end", "2026-08-21",
            "--limit", "1",
        )

    assert listing.returncode == 0, listing.stderr
    assert json.loads(quote.stdout) == {"last": "11.11"}
    assert json.loads(bars.stdout) == [
        {"trading_date": "2026-08-14", "close": "11.11"},
    ]
    assert ("POST", "/v1/instrument-resolve", {
        "query": "IF2609",
        "context": {"instrument_type": "future", "capability": "quote"},
    }) in _EvaHandler.requests
    assert ("GET", (
        "/v1/instruments/cn%3Afuture%3ACFFEX%3AIF2609/bars?"
        "interval=1d&start=2026-08-01&end=2026-08-21&adjustment=none"
    ), None) in _EvaHandler.requests


def test_node_global_futures_and_server_inventory_commands(node_cli: Path) -> None:
    with EvaServerFixture() as url:
        global_bars = run_node(
            node_cli, "--server-url", url, "futures", "bars",
            "--symbol", "XAU", "--interval", "1d", "--limit", "1",
        )
        local = run_node(
            node_cli, "--server-url", url, "local-data", "list",
            "--type", "future", "--market", "GLOBAL", "--interval", "1d",
            "--limit", "10", "--offset", "0",
        )

    assert global_bars.returncode == 0, global_bars.stderr
    assert json.loads(local.stdout)["items"][0]["instrument_id"] == "global:future:OTC:XAU"
    assert ("GET", "/v1/local-data/instruments?type=future&market=GLOBAL&interval=1d&limit=10&offset=0", None) in _EvaHandler.requests


def test_node_cli_covers_discovery_and_index_constituent_commands(node_cli: Path) -> None:
    with EvaServerFixture() as url:
        search = run_node(
            node_cli, "--server-url", url, "instrument", "search",
            "--query", "平安银行", "--type", "equity",
        )
        resolved = run_node(
            node_cli, "--server-url", url, "instrument", "resolve",
            "--query", "000300", "--type", "index", "--capability", "bars",
        )
        shown = run_node(
            node_cli, "--server-url", url, "instrument", "show",
            "--id", "cn:equity:XSHE:000001",
        )
        constituents = run_node(
            node_cli, "--server-url", url, "index", "constituents",
            "--symbol", "000300", "--as-of", "2026-08-15",
        )

    assert json.loads(search.stdout) == [
        {"instrument_id": "cn:equity:XSHE:000001", "name": "平安银行"},
    ]
    assert json.loads(resolved.stdout)["status"] == "resolved"
    assert json.loads(shown.stdout)["instrument_id"] == "cn:equity:XSHE:000001"
    assert json.loads(constituents.stdout) == [
        {"constituent_symbol": "600000", "rank": 1},
    ]
    assert ("GET", "/v1/instruments/cn%3Aequity%3AXSHE%3A000001", None) in _EvaHandler.requests
    assert ("GET", (
        "/v1/indices/cn%3Aindex%3ACSI%3A000300/constituents?as_of=2026-08-15"
    ), None) in _EvaHandler.requests


def test_node_cli_exports_csv_and_rejects_overwrite(node_cli: Path, tmp_path: Path) -> None:
    output = tmp_path / "bars.csv"
    parquet_output = tmp_path / "bars.parquet"
    with EvaServerFixture() as url:
        exported = run_node(
            node_cli, "--server-url", url, "index", "bars", "--symbol", "000300",
            "--limit", "1", "--output", str(output), "--format", "csv",
        )
        duplicate = run_node(
            node_cli, "--server-url", url, "index", "bars", "--symbol", "000300",
            "--limit", "1", "--output", str(output), "--format", "csv",
        )
        parquet = run_node(
            node_cli, "--server-url", url, "index", "bars", "--symbol", "000300",
            "--limit", "1", "--output", str(parquet_output), "--format", "parquet",
        )

    assert json.loads(exported.stdout) == {"path": str(output.resolve()), "records": 1}
    assert output.read_text() == "trading_date,close\n2026-08-14,11.11\n"
    assert duplicate.returncode == 1
    assert json.loads(duplicate.stderr)["code"] == "OUTPUT_EXISTS"
    assert parquet.returncode == 1
    assert json.loads(parquet.stderr)["code"] == "PARQUET_UNAVAILABLE"
    assert not parquet_output.exists()
