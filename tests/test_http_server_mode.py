from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from tests.test_cli_entrypoint import run_cli


class _EvaHandler(BaseHTTPRequestHandler):
    requests: list[tuple[str, str, Any]] = []
    authorization_headers: list[str | None] = []

    def log_message(self, format: str, *args: object) -> None:
        pass

    def _send(self, payload: object, status: int = 200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        _EvaHandler.authorization_headers.append(self.headers.get("Authorization"))
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length))
        self.requests.append(("POST", self.path, body))
        instrument_type = body.get("context", {}).get("instrument_type", "equity")
        instrument_id = (
            f"global:crypto:{body.get('context', {}).get('venue')}:BTC-USDT"
            if instrument_type == "crypto"
            else "global:future:OTC:XAU"
            if instrument_type == "future" and body.get("query") == "XAU"
            else {
                "index": "cn:index:CSI:000300",
                "future": "cn:future:CFFEX:IF2609",
            }.get(instrument_type, "cn:equity:XSHE:000001")
        )
        self._send({
            "schema": "eva.instrument-resolution.v1",
            "data": {
                "status": "resolved",
                "instrument": {"instrument_id": instrument_id},
                "candidates": [],
            },
            "meta": {},
        })

    def do_GET(self) -> None:
        _EvaHandler.authorization_headers.append(self.headers.get("Authorization"))
        self.requests.append(("GET", self.path, None))
        if self.path == "/v1/health":
            self._send({"schema": "eva.health.v1", "data": {"status": "ok", "providers": 1}})
        elif self.path.startswith("/v1/instrument-search"):
            self._send({
                "schema": "eva.instrument-search.v1",
                "data": [{"instrument_id": "cn:equity:XSHE:000001", "name": "平安银行"}],
                "page": {"next_cursor": None},
                "meta": {},
            })
        elif self.path.startswith("/v1/instruments?"):
            self._send({
                "schema": "eva.instrument-list.v1",
                "data": [{"instrument_id": "cn:equity:XSHE:000001", "name": "平安银行"}],
                "page": {"next_cursor": "next-page"},
                "meta": {},
            })
        elif self.path.startswith("/v1/local-data/instruments?"):
            self._send({
                "schema": "eva.local-instrument-list.v1",
                "data": [{
                    "instrument_id": "global:future:OTC:XAU", "symbol": "XAU",
                    "type": "future", "market": "GLOBAL", "daily_records": 42,
                }],
                "page": {"total": 1, "limit": 10, "offset": 0},
                "meta": {
                    "local_only": True,
                    "storage": {"daily_bars": 42, "minute_bars": 0, "database_bytes": 4096},
                },
            })
        elif self.path.endswith("/quote"):
            self._send({"schema": "eva.quote.v1", "data": {"last": "11.11"}, "meta": {}})
        elif self.path.endswith("/constituents?as_of=2026-08-15"):
            self._send({
                "schema": "eva.index-constituent-list.v1",
                "data": [{"constituent_symbol": "600000", "rank": 1}],
                "page": {"next_cursor": None},
                "meta": {},
            })
        elif "/bars?" in self.path:
            self._send({
                "schema": "eva.bar-list.v1",
                "data": [
                    {"trading_date": "2026-08-14", "close": "11.11"},
                    {"trading_date": "2026-08-15", "close": "11.20"},
                ],
                "page": {"next_cursor": None},
                "meta": {},
            })
        else:
            self._send({
                "schema": "eva.instrument.v1",
                "data": {"instrument_id": "cn:equity:XSHE:000001", "name": "平安银行"},
                "meta": {},
            })


class EvaServerFixture:
    def __enter__(self) -> str:
        _EvaHandler.requests = []
        _EvaHandler.authorization_headers = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _EvaHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return f"http://127.0.0.1:{self.server.server_port}"

    def __exit__(self, *args: object) -> None:
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()


def test_health_and_instrument_discovery_use_the_server_contract() -> None:
    with EvaServerFixture() as url:
        health = run_cli("--server-url", url, "health")
        listing = run_cli("--server-url", url, "instrument", "list", "--type", "equity", "--limit", "1")
        search = run_cli("--server-url", url, "instrument", "search", "--query", "平安银行", "--type", "equity")

    assert json.loads(health.stdout) == {"status": "ok", "providers": 1}
    assert json.loads(listing.stdout) == {
        "items": [{"instrument_id": "cn:equity:XSHE:000001", "name": "平安银行"}],
        "next_cursor": "next-page",
    }
    assert json.loads(search.stdout) == [
        {"instrument_id": "cn:equity:XSHE:000001", "name": "平安银行"}
    ]


def test_api_key_is_optional_and_sent_only_when_configured() -> None:
    with EvaServerFixture() as url:
        without_api_key = run_cli(
            "--server-url", url, "health",
            environment_overrides={"EVA_API_KEY": ""},
        )
        with_api_key = run_cli(
            "--server-url", url, "--api-key", "eva_test_secret", "health",
            environment_overrides={"EVA_API_KEY": ""},
        )

    assert without_api_key.returncode == 0
    assert with_api_key.returncode == 0
    assert _EvaHandler.authorization_headers == [None, "Bearer eva_test_secret"]


def test_unified_configuration_supplies_base_url_and_api_key(tmp_path: Path) -> None:
    configuration = tmp_path / "config.json"
    with EvaServerFixture() as url:
        configured = run_cli(
            "--config", str(configuration), "config", "set",
            "--base-url", url, "--api-key", "eva_test_secret",
        )
        health = run_cli(
            "--config", str(configuration), "health",
            environment_overrides={"EVA_SERVER_URL": "", "EVA_API_KEY": ""},
        )
        shown = run_cli("--config", str(configuration), "config", "show")

    assert configured.returncode == 0
    assert json.loads(health.stdout)["status"] == "ok"
    assert _EvaHandler.authorization_headers == ["Bearer eva_test_secret"]
    assert json.loads(shown.stdout) == {
        "path": str(configuration.resolve()),
        "base_url": url,
        "api_key": "********",
    }
    if os.name != "nt":
        assert configuration.stat().st_mode & 0o777 == 0o600
    assert json.loads(configuration.read_text()) == {
        "schema": "eva.cli-config.v1",
        "base_url": url,
        "api_key": "eva_test_secret",
    }


def test_stock_commands_resolve_then_query_normalized_data() -> None:
    with EvaServerFixture() as url:
        quote = run_cli("--server-url", url, "stock", "quotes", "--symbol", "000001")
        bars = run_cli(
            "--server-url", url, "stock", "bars", "--symbol", "000001",
            "--interval", "5m", "--start", "2026-08-01", "--end", "2026-08-15",
            "--as-of", "2026-08-15", "--limit", "1",
        )
        raw_bars = run_cli(
            "--server-url", url, "stock", "bars", "--symbol", "000001",
            "--interval", "1d", "--start", "2026-08-14", "--end", "2026-08-15",
            "--adjustment", "none", "--limit", "1",
        )

    assert json.loads(quote.stdout) == {"last": "11.11"}
    assert json.loads(bars.stdout) == [{"trading_date": "2026-08-14", "close": "11.11"}]
    assert raw_bars.returncode == 0
    assert ("POST", "/v1/instrument-resolve", {
        "query": "000001", "context": {"instrument_type": "equity", "capability": "bars"},
    }) in _EvaHandler.requests
    assert ("GET", "/v1/instruments/cn%3Aequity%3AXSHE%3A000001/bars?interval=5m&start=2026-08-01&end=2026-08-15&adjustment=forward&as_of=2026-08-15", None) in _EvaHandler.requests
    assert ("GET", "/v1/instruments/cn%3Aequity%3AXSHE%3A000001/bars?interval=1d&start=2026-08-14&end=2026-08-15&adjustment=none", None) in _EvaHandler.requests


def test_canonical_instrument_id_skips_redundant_resolution() -> None:
    with EvaServerFixture() as url:
        quote = run_cli(
            "--server-url", url, "stock", "quotes",
            "--symbol", "cn:equity:XSHE:000001",
        )

    assert quote.returncode == 0
    assert not any(method == "POST" for method, _path, _body in _EvaHandler.requests)
    assert ("GET", "/v1/instruments/cn%3Aequity%3AXSHE%3A000001/quote", None) in _EvaHandler.requests


def test_futures_commands_resolve_and_query_daily_exchange_data() -> None:
    with EvaServerFixture() as url:
        bars = run_cli(
            "--server-url", url, "futures", "bars", "--symbol", "IF2609",
            "--interval", "1d", "--start", "2026-08-01", "--end", "2026-08-21",
        )

    assert bars.returncode == 0
    assert json.loads(bars.stdout)[0]["trading_date"] == "2026-08-14"
    assert ("POST", "/v1/instrument-resolve", {
        "query": "IF2609", "context": {
            "instrument_type": "future", "capability": "bars",
        },
    }) in _EvaHandler.requests
    assert ("GET", "/v1/instruments/cn%3Afuture%3ACFFEX%3AIF2609/bars?interval=1d&start=2026-08-01&end=2026-08-21&adjustment=none", None) in _EvaHandler.requests


def test_futures_commands_query_global_reference_series() -> None:
    with EvaServerFixture() as url:
        bars = run_cli(
            "--server-url", url, "futures", "bars", "--symbol", "XAU",
            "--interval", "1d", "--limit", "1",
        )

    assert bars.returncode == 0
    assert ("POST", "/v1/instrument-resolve", {
        "query": "XAU", "context": {
            "instrument_type": "future", "capability": "bars",
        },
    }) in _EvaHandler.requests
    assert ("GET", "/v1/instruments/global%3Afuture%3AOTC%3AXAU/bars?interval=1d&adjustment=none", None) in _EvaHandler.requests


def test_server_local_data_list() -> None:
    with EvaServerFixture() as url:
        local = run_cli(
            "--server-url", url, "local-data", "list", "--query", "gold",
            "--type", "future", "--market", "GLOBAL", "--interval", "1d",
            "--limit", "10", "--offset", "0",
        )

    assert json.loads(local.stdout) == {
        "items": [{
            "instrument_id": "global:future:OTC:XAU", "symbol": "XAU",
            "type": "future", "market": "GLOBAL", "daily_records": 42,
        }],
        "page": {"total": 1, "limit": 10, "offset": 0},
        "storage": {"daily_bars": 42, "minute_bars": 0, "database_bytes": 4096},
    }
    assert ("GET", "/v1/local-data/instruments?q=gold&type=future&market=GLOBAL&interval=1d&limit=10&offset=0", None) in _EvaHandler.requests


def test_crypto_commands_require_and_preserve_exchange_venue() -> None:
    missing = run_cli("crypto", "quotes", "--symbol", "BTC-USDT")
    with EvaServerFixture() as url:
        quote = run_cli(
            "--server-url", url, "crypto", "quotes",
            "--symbol", "BTC-USDT", "--venue", "BINANCE",
        )
        bars = run_cli(
            "--server-url", url, "crypto", "bars",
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
    assert ("GET", "/v1/instruments/global%3Acrypto%3ACOINBASE%3ABTC-USDT/bars?interval=1m&adjustment=none", None) in _EvaHandler.requests


def test_index_constituents_and_file_export_use_shared_options(tmp_path: Path) -> None:
    output = tmp_path / "bars.csv"
    with EvaServerFixture() as url:
        constituents = run_cli(
            "--server-url", url, "index", "constituents", "--symbol", "000300",
            "--as-of", "2026-08-15",
        )
        exported = run_cli(
            "--server-url", url, "index", "bars", "--symbol", "000300",
            "--limit", "1", "--output", str(output), "--format", "csv",
        )

    assert json.loads(constituents.stdout) == [{"constituent_symbol": "600000", "rank": 1}]
    assert json.loads(exported.stdout) == {"path": str(output.resolve()), "records": 1}
    assert output.read_text() == "trading_date,close\n2026-08-14,11.11\n"


def test_parquet_export_uses_the_server_contract(tmp_path: Path) -> None:
    parquet = pytest.importorskip("pyarrow.parquet")
    output = tmp_path / "bars.parquet"

    with EvaServerFixture() as url:
        exported = run_cli(
            "--server-url", url, "stock", "bars", "--symbol", "000001",
            "--limit", "1", "--output", str(output), "--format", "parquet",
        )

    assert exported.returncode == 0
    assert json.loads(exported.stdout) == {"path": str(output.resolve()), "records": 1}
    assert parquet.read_table(output).to_pylist() == [
        {"trading_date": "2026-08-14", "close": "11.11"},
    ]
