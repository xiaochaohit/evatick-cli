# EVA Tick CLI

`evatick` 0.3 is a small HTTP client for EVA Tick Server v1. It does not load
AKShare, choose data sources, run provider workers, maintain a function
registry, or cache market data locally. Those responsibilities belong to the
server and its Cordis provider plugins.

The first release supports mainland A-share equities and SSE, SZSE, and CSI
indices.

## Install the CLI

EVA Tick CLI requires CPython 3.11 or newer.

```shell
python -m pip install .
evatick --help
evatick version
```

The CLI reads the server address and API key from one owner-only JSON
configuration file. The default path is `~/.config/evatick/config.json`
(`$XDG_CONFIG_HOME` and `$EVATICK_CONFIG` are honored):

```shell
evatick config set --base-url https://market.example.com --api-key 'mk_...'
evatick config show
evatick health
```

The file retains schema `market.cli-config.v1` for compatibility and is written
with mode `0600`.
`config show` redacts the key. For temporary overrides, use `--server-url`,
`--api-key`, `EVATICK_SERVER_URL`, or `EVATICK_API_KEY`; explicit options
take precedence over environment variables, which take precedence over the file.
The default server address remains `http://127.0.0.1:8765` when no value is set.

## Commands

```text
evatick health
evatick version
evatick config set|show

evatick instrument list|search|resolve|show
evatick stock quotes|bars
evatick index quotes|bars|constituents
```

Examples:

```shell
evatick instrument search --query 平安银行 --type equity
evatick stock quotes --symbol 000001
evatick stock bars --symbol 000001 --start 2026-08-01 --limit 5
evatick index constituents --symbol 000300 --limit 5
```

List data commands accept `--output`, `--format`, `--overwrite`, and `--limit`.
Supported file formats are JSON, JSONL, CSV, and optional Parquet:

```shell
python -m pip install 'evatick[parquet]'
evatick stock bars --symbol 000001 \
  --output bars.parquet --format parquet
```

The server runtime, provider plugins, and OpenAPI source of truth live in the
separate `evatick-server` repository.

Minute bars are available for stocks and indices:

```shell
evatick stock bars --symbol 000001 --interval 5m --start 2026-08-14 --end 2026-08-14
evatick index bars --symbol 000300 --interval 15m --start 2026-08-14 --end 2026-08-14
```

## Development

```shell
python -m pip install -e '.[test,parquet]'
python -m pytest
```

Market data is provided for research and reference only and does not constitute
investment advice. Users are responsible for complying with each provider and
source site's terms.
