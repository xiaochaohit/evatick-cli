# EVA v1 command guide

## Connection and configuration

The default service URL is `https://api.evatick.com`. Persist connection settings with:

```shell
eva config set --base-url https://api.example.com --api-key 'eva_...'
eva config show
```

The default configuration path on macOS and Linux is
`~/.config/eva/config.json`. Overrides are:

- `EVA_CONFIG`: configuration path
- `EVA_SERVER_URL`: service URL
- `EVA_API_KEY`: API key

Explicit command options take precedence over environment variables, which take
precedence over the configuration file. Never display the raw API key.

## Command tree

```shell
eva health
eva version
eva config set|show

eva instrument list [--type equity|index|future|crypto] [--venue VENUE] [--publisher PUBLISHER]
eva instrument search --query TEXT [--type equity|index|future|crypto] [--venue VENUE]
eva instrument resolve --query TEXT [--type equity|index|future|crypto] [--venue VENUE]
eva instrument show --id CANONICAL_ID

eva local-data list [--query TEXT] [--type equity|index|future|crypto] [--market CN|GLOBAL] [--interval 1m|1d] [--limit N] [--offset N]

eva stock quotes --symbol SYMBOL_OR_ID
eva stock bars --symbol SYMBOL_OR_ID [--interval INTERVAL] [--start DATE] [--end DATE] [--adjustment none|forward|backward] [--as-of DATE]

eva index quotes --symbol SYMBOL_OR_ID
eva index bars --symbol SYMBOL_OR_ID [--interval INTERVAL] [--start DATE] [--end DATE]
eva index constituents --symbol SYMBOL_OR_ID [--as-of DATE]

eva futures quotes --symbol SYMBOL_OR_ID
eva futures bars --symbol SYMBOL_OR_ID [--interval 1d] [--start DATE] [--end DATE]

eva crypto quotes --symbol SYMBOL_OR_ID --venue BINANCE|COINBASE
eva crypto bars --symbol SYMBOL_OR_ID --venue BINANCE|COINBASE [--interval INTERVAL] [--start DATE] [--end DATE]
```

Supported bar intervals are `1m`, `5m`, `15m`, `30m`, `60m`, `1d`, `1w`, and
`1mo`. Stock bars use forward adjustment by default. Pass `--adjustment none`
for raw prices or `--adjustment backward` for backward-adjusted prices.
`--as-of` selects the forward-adjustment anchor date; indices and
cryptocurrencies only support unadjusted bars. Coinbase supports `1m`, `5m`,
`15m`, `60m`, and `1d`; Binance
supports every listed interval. Cryptocurrency commands require an exchange
venue and never fall back to the other exchange. Mainland futures cover CFFEX,
SHFE, INE, CZCE, DCE, and GFEX and support unadjusted daily bars; the EVA
service selects the actual upstream source.
International XAU, XAG, GC, SI, CL, and Brent data are daily reference or
continuous series rather than official exchange month-contract bars.

`local-data list` inspects only instruments with bars already persisted in that
service's local warehouse. Its `market` filter distinguishes `CN` domestic data
from `GLOBAL` international futures and cryptocurrency data.

## Results and files

Successful data commands unwrap the service envelope and write one strict JSON
value to stdout.

- `--limit N`: retain the first N returned records.
- `--output PATH`: atomically write data and return a JSON path/record summary.
- `--format json|jsonl|csv|parquet`: explicitly select the file format.
- `--overwrite`: replace an existing regular file only when authorized.
- CSV requires consistent flat records. JSONL and Parquet require record lists.
- Parquet requires the optional Python dependency `evatick[parquet]`; Node.js npm CLI installations support JSON, JSONL, and CSV.

Example:

```shell
eva stock bars --symbol 000001 \
  --start 2026-08-01 --end 2026-08-15 \
  --output /absolute/path/bars.csv --format csv
```

## Errors

stderr contains one JSON object, for example:

```json
{"code":"SERVER_UNAVAILABLE","message":"EVA service is unavailable","retryable":true}
```

- `INVALID_ARGUMENT`: correct the command or options; do not retry unchanged input.
- `API_KEY_REQUIRED`: configure a valid EVA API key without exposing it.
- `SERVER_UNAVAILABLE` or `TIMEOUT`: check `eva health` and the configured service URL; for a self-hosted service, also check its process.
- `AMBIGUOUS_INSTRUMENT`: search first or pass a canonical instrument ID.
- `INSTRUMENT_NOT_FOUND`: verify the catalog and instrument type.
- `OUTPUT_EXISTS`: choose another path or obtain authorization for `--overwrite`.
- `PARQUET_UNAVAILABLE`: use the Python distribution with its optional extra or choose another format.
- Provider errors are service responsibilities; do not call a data source directly.
