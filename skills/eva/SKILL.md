---
name: eva
description: Query and export mainland A-share, Chinese index, domestic futures, international commodity reference series, exchange-scoped cryptocurrency data, and server-local inventory through the installed EVA CLI and EVA service. Use for instrument and local-data discovery; stock, index, futures, or crypto quotes and bars; index constituents; service health checks; and CLI HTTP or authentication troubleshooting.
---

# Use EVA

Treat `eva` as a thin HTTP client. Let the EVA service own data-source selection,
fallback, retries, normalization, and catalog persistence.

## Workflow

1. Verify the CLI with `command -v eva`.
2. Verify the service with `eva health`. The default URL is `https://api.evatick.com`; use `--server-url URL` or `EVA_SERVER_URL` when needed.
3. If authentication fails, check `eva config show`, `EVA_CONFIG`, and `EVA_API_KEY` without printing or exposing the key.
4. Resolve uncertain user input with `eva instrument search` or `eva instrument resolve`.
5. Run leaf help before unfamiliar calls.
6. Parse stdout as one strict JSON value. Treat a nonzero status and the single stderr JSON object as failure.
7. Report the canonical instrument, requested period, and data limitations. Do not present results as investment advice.

Read [references/command-guide.md](references/command-guide.md) for the complete
v1 command tree, output options, configuration, and error handling.

## Guardrails

- Use named options only.
- Prefer canonical instrument IDs when a symbol or name is ambiguous.
- For cryptocurrency queries, always pass `--venue BINANCE` or `--venue COINBASE`; never combine or substitute prices across venues.
- Use ISO dates such as `2026-08-15` for `--start`, `--end`, and `--as-of`.
- Use `--output PATH` for large results. Add `--format` only to select `json`, `jsonl`, `csv`, or `parquet`.
- Do not add `--overwrite` without user authorization.
- Never expose API keys from environment variables or configuration files.
- Let the EVA service handle provider routing. Report retryable service failures instead of calling providers directly.
- `eva local-data list` reports only series already stored in the server warehouse; do not describe it as the full instrument catalog.
- Mainland futures cover CFFEX, SHFE, INE, CZCE, DCE, and GFEX with unadjusted daily bars; the EVA service selects the actual upstream source. International XAU, XAG, GC, SI, CL, and Brent data are reference/continuous daily series, not official exchange month-contract data. Do not invent unsupported commands for funds, options, bonds, FX, macro data, calendars, or alternative data.

## Quick sequence

```shell
eva health
eva instrument search --query 平安银行 --type equity
eva stock bars --help
eva stock bars --symbol 000001 --start 2026-08-01 --end 2026-08-15 --limit 20
eva local-data list --type future --market GLOBAL --interval 1d
eva crypto quotes --symbol BTC-USDT --venue BINANCE
```
