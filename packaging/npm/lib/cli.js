"use strict";

const path = require("node:path");
const {
  defaultConfigurationPath,
  expandHome,
  loadConfiguration,
  saveConfiguration,
} = require("./config.js");
const { EvaError, usage } = require("./errors.js");
const { EvaHttpClient } = require("./http-client.js");
const { dumps, emit } = require("./output.js");

const DEFAULT_SERVER_URL = "https://api.evatick.com";
const VERSION = require("../package.json").version;
const INTERVALS = ["1m", "5m", "15m", "30m", "60m", "1d", "1w", "1mo"];

const ROOT_HELP = `NAME
    eva

PURPOSE
    通过 EVA 查询股票、指数、国内与国际期货、交易所加密货币及服务端本地数据。

USAGE
    eva [--config PATH] [--server-url URL] [--api-key KEY] COMMAND [OPTIONS]

OPTIONS
    --config PATH
    --server-url URL
    --api-key KEY

COMMANDS
    config
    crypto
    futures
    health
    index
    instrument
    local-data
    stock
    version
`;

const HELP = {
  config: "Usage: eva config [OPTIONS] COMMAND [ARGS]...\n\n  Manage the unified CLI configuration file.\n\nOptions:\n  --help  Show this message and exit.\n\nCommands:\n  set\n  show\n",
  "config set": "Usage: eva config set [OPTIONS]\n\nOptions:\n  --base-url TEXT\n  --help\n",
  "config show": "Usage: eva config show [OPTIONS]\n\nOptions:\n  --help\n",
  health: "Usage: eva health [OPTIONS]\n\nOptions:\n  --timeout FLOAT  [default: 10]\n  --retries INTEGER  [default: 0]\n  --help\n",
  version: "Usage: eva version [OPTIONS]\n\nOptions:\n  --help\n",
  instrument: "Usage: eva instrument [OPTIONS] COMMAND [ARGS]...\n\n  Discover and resolve canonical instruments.\n\nOptions:\n  --help  Show this message and exit.\n\nCommands:\n  list\n  resolve\n  search\n  show\n",
  "instrument list": "Usage: eva instrument list [OPTIONS]\n\nOptions:\n  --type [equity|index|future|crypto]\n  --venue TEXT\n  --publisher TEXT\n  --capability [quote|bars|constituents]\n  --cursor TEXT\n  --limit INTEGER\n  --output PATH\n  --format [json|jsonl|csv|parquet]\n  --overwrite\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "instrument search": "Usage: eva instrument search [OPTIONS]\n\nOptions:\n  --query TEXT  [required]\n  --type [equity|index|future|crypto]\n  --venue TEXT\n  --publisher TEXT\n  --capability [quote|bars|constituents]\n  --limit INTEGER\n  --output PATH\n  --format [json|jsonl|csv|parquet]\n  --overwrite\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "instrument resolve": "Usage: eva instrument resolve [OPTIONS]\n\nOptions:\n  --query TEXT  [required]\n  --type [equity|index|future|crypto]\n  --venue TEXT\n  --publisher TEXT\n  --capability [quote|bars|constituents]\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "instrument show": "Usage: eva instrument show [OPTIONS]\n\nOptions:\n  --id TEXT  [required]\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "local-data": "Usage: eva local-data [OPTIONS] COMMAND [ARGS]...\n\n  Inspect instruments stored in the server's local data warehouse.\n\nOptions:\n  --help  Show this message and exit.\n\nCommands:\n  list\n",
  "local-data list": "Usage: eva local-data list [OPTIONS]\n\nOptions:\n  --query TEXT\n  --type [equity|index|future|crypto]\n  --market [CN|GLOBAL]\n  --interval [1m|1d]\n  --offset INTEGER  [default: 0]\n  --limit INTEGER  [default: 30]\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  stock: "Usage: eva stock [OPTIONS] COMMAND [ARGS]...\n\n  Query mainland A-share data.\n\nOptions:\n  --help  Show this message and exit.\n\nCommands:\n  bars\n  quotes\n",
  index: "Usage: eva index [OPTIONS] COMMAND [ARGS]...\n\n  Query SSE, SZSE, and CSI index data.\n\nOptions:\n  --help  Show this message and exit.\n\nCommands:\n  bars\n  constituents\n  quotes\n",
  futures: "Usage: eva futures [OPTIONS] COMMAND [ARGS]...\n\n  Query mainland futures and global commodity reference series.\n\nOptions:\n  --help  Show this message and exit.\n\nCommands:\n  bars\n  quotes\n",
  crypto: "Usage: eva crypto [OPTIONS] COMMAND [ARGS]...\n\n  Query exchange-scoped cryptocurrency market data.\n\nOptions:\n  --help  Show this message and exit.\n\nCommands:\n  bars\n  quotes\n",
  "stock quotes": "Usage: eva stock quotes [OPTIONS]\n\nOptions:\n  --symbol TEXT  [required]\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "index quotes": "Usage: eva index quotes [OPTIONS]\n\nOptions:\n  --symbol TEXT  [required]\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "futures quotes": "Usage: eva futures quotes [OPTIONS]\n\nOptions:\n  --symbol TEXT  [required]\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "crypto quotes": "Usage: eva crypto quotes [OPTIONS]\n\nOptions:\n  --symbol TEXT  [required]\n  --venue [BINANCE|COINBASE]  [required]\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "stock bars": "Usage: eva stock bars [OPTIONS]\n\nOptions:\n  --symbol TEXT  [required]\n  --interval [1m|5m|15m|30m|60m|1d|1w|1mo]  [default: 1d]\n  --start TEXT\n  --end TEXT\n  --adjustment [none|forward|backward]  [default: forward]\n  --as-of TEXT\n  --limit INTEGER\n  --output PATH\n  --format [json|jsonl|csv|parquet]\n  --overwrite\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "index bars": "Usage: eva index bars [OPTIONS]\n\nOptions:\n  --symbol TEXT  [required]\n  --interval [1m|5m|15m|30m|60m|1d|1w|1mo]  [default: 1d]\n  --start TEXT\n  --end TEXT\n  --adjustment [none|forward|backward]  [default: none]\n  --as-of TEXT\n  --limit INTEGER\n  --output PATH\n  --format [json|jsonl|csv|parquet]\n  --overwrite\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "futures bars": "Usage: eva futures bars [OPTIONS]\n\nOptions:\n  --symbol TEXT  [required]\n  --interval [1m|5m|15m|30m|60m|1d|1w|1mo]  [default: 1d]\n  --start TEXT\n  --end TEXT\n  --adjustment [none|forward|backward]  [default: none]\n  --as-of TEXT\n  --limit INTEGER\n  --output PATH\n  --format [json|jsonl|csv|parquet]\n  --overwrite\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "crypto bars": "Usage: eva crypto bars [OPTIONS]\n\nOptions:\n  --symbol TEXT  [required]\n  --venue [BINANCE|COINBASE]  [required]\n  --interval [1m|5m|15m|30m|60m|1d|1w|1mo]  [default: 1d]\n  --start TEXT\n  --end TEXT\n  --limit INTEGER\n  --output PATH\n  --format [json|jsonl|csv|parquet]\n  --overwrite\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
  "index constituents": "Usage: eva index constituents [OPTIONS]\n\nOptions:\n  --symbol TEXT  [required]\n  --as-of TEXT\n  --limit INTEGER\n  --output PATH\n  --format [json|jsonl|csv|parquet]\n  --overwrite\n  --timeout FLOAT  [default: 120]\n  --retries INTEGER  [default: 2]\n  --help\n",
};

const rootDefinitions = {
  config: { type: "string" },
  "server-url": { type: "string" },
  "api-key": { type: "string" },
};
const requestDefinitions = {
  timeout: { type: "number", min: 0.1, default: 120 },
  retries: { type: "integer", min: 0, default: 2 },
};
const dataDefinitions = {
  limit: { type: "integer", min: 1 },
  output: { type: "string" },
  format: { type: "choice", choices: ["json", "jsonl", "csv", "parquet"] },
  overwrite: { type: "boolean", default: false },
  ...requestDefinitions,
};
const discoveryDefinitions = {
  type: { type: "choice", choices: ["equity", "index", "future", "crypto"] },
  venue: { type: "string" },
  publisher: { type: "string" },
  capability: { type: "choice", choices: ["quote", "bars", "constituents"] },
};

function parseValue(name, raw, definition) {
  if (definition.type === "string") return raw;
  if (definition.type === "choice") {
    if (!definition.choices.includes(raw)) {
      throw usage(`Invalid value for '--${name}': '${raw}' is not one of ${definition.choices.join(", ")}.`);
    }
    return raw;
  }
  const value = Number(raw);
  const valid = definition.type === "integer" ? Number.isInteger(value) : Number.isFinite(value);
  if (!valid || value < definition.min) {
    throw usage(`Invalid value for '--${name}': ${raw}`);
  }
  return value;
}

function parseOptions(arguments_, definitions, required = []) {
  const values = {};
  for (const [name, definition] of Object.entries(definitions)) {
    if (definition.default !== undefined) values[toProperty(name)] = definition.default;
  }
  for (let index = 0; index < arguments_.length; index += 1) {
    const argument = arguments_[index];
    if (!argument.startsWith("--")) throw usage(`Got unexpected extra argument (${argument})`);
    const separator = argument.indexOf("=");
    const name = argument.slice(2, separator === -1 ? undefined : separator);
    const definition = definitions[name];
    if (!definition) throw usage(`No such option: --${name}`);
    const property = toProperty(name);
    if (definition.type === "boolean") {
      if (separator !== -1) throw usage(`Option '--${name}' does not take a value.`);
      values[property] = true;
      continue;
    }
    let raw;
    if (separator !== -1) raw = argument.slice(separator + 1);
    else {
      index += 1;
      raw = arguments_[index];
      if (raw === undefined || raw.startsWith("--")) throw usage(`Option '--${name}' requires an argument.`);
    }
    values[property] = parseValue(name, raw, definition);
  }
  for (const name of required) {
    if (values[toProperty(name)] === undefined) throw usage(`Missing option '--${name}'.`);
  }
  return values;
}

function toProperty(name) {
  return name.replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
}

function parseRoot(arguments_) {
  const optionArguments = [];
  let index = 0;
  while (index < arguments_.length && arguments_[index].startsWith("--")) {
    const argument = arguments_[index];
    if (argument === "--help") return { help: true };
    optionArguments.push(argument);
    const name = argument.slice(2).split("=", 1)[0];
    if (!rootDefinitions[name]) throw usage(`No such option: --${name}`);
    if (!argument.includes("=")) {
      index += 1;
      if (arguments_[index] === undefined) throw usage(`Option '--${name}' requires an argument.`);
      optionArguments.push(arguments_[index]);
    }
    index += 1;
  }
  return {
    options: parseOptions(optionArguments, rootDefinitions),
    remaining: arguments_.slice(index),
  };
}

function queryString(values) {
  const query = new URLSearchParams();
  for (const [name, value] of Object.entries(values)) {
    if (value !== undefined && value !== null) query.set(name, String(value));
  }
  return query.toString();
}

function leaf(pathParts, arguments_) {
  const key = pathParts.join(" ");
  if (arguments_.includes("--help")) {
    process.stdout.write(HELP[key]);
    return null;
  }
  return key;
}

function contextFrom(rootOptions, environment) {
  const configurationPath = path.resolve(expandHome(
    rootOptions.config || defaultConfigurationPath(environment),
  ));
  const configuration = loadConfiguration(configurationPath);
  return {
    configurationPath,
    configuration,
    baseUrl: rootOptions.serverUrl || environment.EVA_SERVER_URL || configuration.baseUrl || DEFAULT_SERVER_URL,
    apiKey: rootOptions.apiKey || environment.EVA_API_KEY || configuration.apiKey,
  };
}

function client(context, options) {
  return new EvaHttpClient(
    context.baseUrl,
    options.timeout,
    options.retries,
    context.apiKey,
    VERSION,
  );
}

async function dispatch(context, command, subcommand, arguments_) {
  const key = leaf(subcommand ? [command, subcommand] : [command], arguments_);
  if (key === null) return;

  if (key === "version") {
    parseOptions(arguments_, {});
    process.stdout.write(`${dumps({
      eva_cli: VERSION,
      eva_server_api: "v1",
      node: process.versions.node,
    })}\n`);
    return;
  }
  if (key === "config show") {
    parseOptions(arguments_, {});
    process.stdout.write(`${dumps({
      path: context.configurationPath,
      base_url: context.configuration.baseUrl || null,
      api_key: context.configuration.apiKey ? "********" : null,
    })}\n`);
    return;
  }
  if (key === "config set") {
    const options = parseOptions(arguments_, {
      "base-url": { type: "string" },
      "api-key": { type: "string" },
    });
    if (options.baseUrl === undefined && options.apiKey === undefined) {
      throw usage("at least one of --base-url or --api-key is required");
    }
    const updated = {
      baseUrl: options.baseUrl === undefined ? context.configuration.baseUrl : options.baseUrl,
      apiKey: options.apiKey === undefined ? context.configuration.apiKey : options.apiKey,
    };
    if (updated.baseUrl && !(updated.baseUrl.startsWith("http://") || updated.baseUrl.startsWith("https://"))) {
      throw usage("--base-url must start with http:// or https://");
    }
    saveConfiguration(context.configurationPath, updated);
    process.stdout.write(`${dumps({ path: context.configurationPath, updated: true })}\n`);
    return;
  }
  if (key === "health") {
    const options = parseOptions(arguments_, {
      timeout: { type: "number", min: 0.1, default: 10 },
      retries: { type: "integer", min: 0, default: 0 },
    });
    const response = await client(context, options).request("GET", "/v1/health");
    process.stdout.write(`${dumps(response.data ?? {})}\n`);
    return;
  }
  if (key === "instrument list") {
    const options = parseOptions(arguments_, {
      ...discoveryDefinitions,
      cursor: { type: "string" },
      ...dataDefinitions,
    });
    const limit = options.limit || 100;
    const response = await client(context, options).request(
      "GET",
      `/v1/instruments?${queryString({
        instrument_type: options.type,
        venue: options.venue,
        publisher: options.publisher,
        capability: options.capability,
        cursor: options.cursor,
        limit: Math.min(limit, 1000),
      })}`,
    );
    emit(
      { items: response.data ?? [], next_cursor: (response.page || {}).next_cursor ?? null },
      { ...options, limit: undefined },
    );
    return;
  }
  if (key === "instrument search") {
    const options = parseOptions(arguments_, {
      query: { type: "string" }, ...discoveryDefinitions, ...dataDefinitions,
    }, ["query"]);
    const limit = Math.min(options.limit || 20, 200);
    const response = await client(context, options).request(
      "GET",
      `/v1/instrument-search?${queryString({
        q: options.query,
        instrument_type: options.type,
        venue: options.venue,
        publisher: options.publisher,
        capability: options.capability,
        limit,
      })}`,
    );
    emit(response.data ?? [], { ...options, limit });
    return;
  }
  if (key === "instrument resolve") {
    const options = parseOptions(arguments_, {
      query: { type: "string" }, ...discoveryDefinitions, ...requestDefinitions,
    }, ["query"]);
    const resolutionContext = {};
    if (options.type !== undefined) resolutionContext.instrument_type = options.type;
    if (options.venue !== undefined) resolutionContext.venue = options.venue;
    if (options.publisher !== undefined) resolutionContext.publisher = options.publisher;
    if (options.capability !== undefined) resolutionContext.capability = options.capability;
    const response = await client(context, options).request("POST", "/v1/instrument-resolve", {
      query: options.query,
      context: resolutionContext,
    });
    process.stdout.write(`${dumps(response.data ?? {})}\n`);
    return;
  }
  if (key === "instrument show") {
    const options = parseOptions(arguments_, {
      id: { type: "string" }, ...requestDefinitions,
    }, ["id"]);
    const response = await client(context, options).request(
      "GET",
      `/v1/instruments/${encodeURIComponent(options.id)}`,
    );
    process.stdout.write(`${dumps(response.data ?? {})}\n`);
    return;
  }
  if (key === "local-data list") {
    const options = parseOptions(arguments_, {
      query: { type: "string" },
      type: { type: "choice", choices: ["equity", "index", "future", "crypto"] },
      market: { type: "choice", choices: ["CN", "GLOBAL"] },
      interval: { type: "choice", choices: ["1m", "1d"] },
      offset: { type: "integer", min: 0, default: 0 },
      limit: { type: "integer", min: 1, max: 100, default: 30 },
      ...requestDefinitions,
    });
    if (options.limit > 100) throw usage("Invalid value for '--limit': must be at most 100.");
    const response = await client(context, options).request(
      "GET",
      `/v1/local-data/instruments?${queryString({
        q: options.query,
        type: options.type,
        market: options.market,
        interval: options.interval,
        limit: options.limit,
        offset: options.offset,
      })}`,
    );
    process.stdout.write(`${dumps({
      items: response.data ?? [],
      page: response.page ?? { total: 0, limit: options.limit, offset: options.offset },
      storage: (response.meta || {}).storage ?? null,
    })}\n`);
    return;
  }
  if (key === "stock quotes" || key === "index quotes" || key === "futures quotes" || key === "crypto quotes") {
    const options = parseOptions(arguments_, {
      symbol: { type: "string" },
      ...(command === "crypto" ? { venue: { type: "choice", choices: ["BINANCE", "COINBASE"] } } : {}),
      ...requestDefinitions,
    }, command === "crypto" ? ["symbol", "venue"] : ["symbol"]);
    const instrumentType = command === "stock" ? "equity" : command === "index" ? "index" : command === "futures" ? "future" : "crypto";
    const http = client(context, options);
    const instrumentId = await http.resolve(options.symbol, instrumentType, "quote", options.venue);
    const response = await http.request(
      "GET",
      `/v1/instruments/${encodeURIComponent(instrumentId)}/quote`,
    );
    process.stdout.write(`${dumps(response.data ?? {})}\n`);
    return;
  }
  if (key === "stock bars" || key === "index bars" || key === "futures bars" || key === "crypto bars") {
    const options = parseOptions(arguments_, {
      symbol: { type: "string" },
      ...(command === "crypto" ? { venue: { type: "choice", choices: ["BINANCE", "COINBASE"] } } : {}),
      interval: { type: "choice", choices: INTERVALS, default: "1d" },
      start: { type: "string" },
      end: { type: "string" },
      ...(command === "crypto" ? {} : {
        adjustment: {
          type: "choice",
          choices: ["none", "forward", "backward"],
          default: command === "stock" ? "forward" : "none",
        },
        "as-of": { type: "string" },
      }),
      ...dataDefinitions,
    }, command === "crypto" ? ["symbol", "venue"] : ["symbol"]);
    const instrumentType = command === "stock" ? "equity" : command === "index" ? "index" : command === "futures" ? "future" : "crypto";
    const http = client(context, options);
    const instrumentId = await http.resolve(options.symbol, instrumentType, "bars", options.venue);
    const response = await http.request(
      "GET",
      `/v1/instruments/${encodeURIComponent(instrumentId)}/bars?${queryString({
        interval: options.interval,
        start: options.start,
        end: options.end,
        adjustment: options.adjustment || "none",
        as_of: options.asOf,
      })}`,
    );
    emit(response.data ?? [], options);
    return;
  }
  if (key === "index constituents") {
    const options = parseOptions(arguments_, {
      symbol: { type: "string" }, "as-of": { type: "string" }, ...dataDefinitions,
    }, ["symbol"]);
    const http = client(context, options);
    const instrumentId = await http.resolve(options.symbol, "index", "constituents");
    const suffix = options.asOf ? `?${queryString({ as_of: options.asOf })}` : "";
    const response = await http.request(
      "GET",
      `/v1/indices/${encodeURIComponent(instrumentId)}/constituents${suffix}`,
    );
    emit(response.data ?? [], options);
    return;
  }
  throw usage(`No such command '${subcommand || command}'.`);
}

function commandParts(remaining) {
  const command = remaining[0];
  if (!command) return {};
  if (!["config", "health", "version", "instrument", "local-data", "stock", "index", "futures", "crypto"].includes(command)) {
    throw usage(`No such command '${command}'.`);
  }
  if (["health", "version"].includes(command)) {
    return { command, arguments_: remaining.slice(1) };
  }
  const subcommand = remaining[1];
  if (!subcommand) return { command, groupMissing: true };
  if (subcommand === "--help") return { command, groupHelp: true };
  if (subcommand.startsWith("--")) throw usage(`No such option: ${subcommand}`);
  const valid = {
    config: ["set", "show"],
    instrument: ["list", "search", "resolve", "show"],
    "local-data": ["list"],
    stock: ["quotes", "bars"],
    index: ["quotes", "bars", "constituents"],
    futures: ["quotes", "bars"],
    crypto: ["quotes", "bars"],
  }[command];
  if (!valid.includes(subcommand)) throw usage(`No such command '${subcommand}'.`);
  return { command, subcommand, arguments_: remaining.slice(2) };
}

async function main(arguments_, environment = process.env) {
  const root = parseRoot(arguments_);
  if (root.help) {
    process.stdout.write(ROOT_HELP);
    return;
  }
  if (!root.remaining.length) throw usage(ROOT_HELP.trimEnd());
  const parts = commandParts(root.remaining);
  if (parts.groupHelp) {
    process.stdout.write(HELP[parts.command]);
    return;
  }
  if (parts.groupMissing) throw usage(HELP[parts.command].trimEnd());
  const context = contextFrom(root.options, environment);
  await dispatch(context, parts.command, parts.subcommand, parts.arguments_);
}

module.exports = { DEFAULT_SERVER_URL, main, parseOptions };
