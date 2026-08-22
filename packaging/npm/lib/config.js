"use strict";

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { EvaError } = require("./errors.js");

function defaultConfigurationPath(environment = process.env) {
  if (environment.EVA_CONFIG) return path.resolve(expandHome(environment.EVA_CONFIG));
  const root = process.platform === "win32"
    ? environment.APPDATA || path.join(os.homedir(), "AppData", "Roaming")
    : environment.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
  return path.join(root, "eva", "config.json");
}

function expandHome(value) {
  if (value === "~") return os.homedir();
  if (value.startsWith(`~${path.sep}`) || value.startsWith("~/")) {
    return path.join(os.homedir(), value.slice(2));
  }
  return value;
}

function configurationError(message) {
  return new EvaError("INVALID_CONFIGURATION", message);
}

function loadConfiguration(configurationPath) {
  let stats;
  try {
    stats = fs.statSync(configurationPath);
  } catch (error) {
    if (error.code === "ENOENT") return {};
    throw configurationError(`cannot read configuration file: ${configurationPath}`);
  }
  if (!stats.isFile()) {
    throw configurationError(`cannot read configuration file: ${configurationPath}`);
  }
  if (process.platform !== "win32" && (stats.mode & 0o077) !== 0) {
    throw configurationError(
      `configuration file must be owner-only (use chmod 600): ${configurationPath}`,
    );
  }
  let value;
  try {
    value = JSON.parse(fs.readFileSync(configurationPath, "utf8"));
  } catch {
    throw configurationError(`cannot read configuration file: ${configurationPath}`);
  }
  if (!value || Array.isArray(value) || typeof value !== "object" || value.schema !== "eva.cli-config.v1") {
    throw configurationError("configuration schema must be eva.cli-config.v1");
  }
  const allowed = new Set(["schema", "base_url", "api_key"]);
  const unknown = Object.keys(value).filter((key) => !allowed.has(key)).sort();
  if (unknown.length) {
    throw configurationError(`configuration contains unknown field: ${unknown[0]}`);
  }
  if (value.base_url !== undefined && (
    typeof value.base_url !== "string" ||
    !(value.base_url.startsWith("http://") || value.base_url.startsWith("https://"))
  )) {
    throw configurationError("configuration.base_url must be an HTTP(S) URL");
  }
  if (value.api_key !== undefined && (
    typeof value.api_key !== "string" || !value.api_key.trim()
  )) {
    throw configurationError("configuration.api_key must be a non-empty string");
  }
  return { baseUrl: value.base_url, apiKey: value.api_key };
}

function saveConfiguration(configurationPath, configuration) {
  fs.mkdirSync(path.dirname(configurationPath), { recursive: true });
  const value = { schema: "eva.cli-config.v1" };
  if (configuration.baseUrl) value.base_url = configuration.baseUrl;
  if (configuration.apiKey) value.api_key = configuration.apiKey;
  const temporary = path.join(
    path.dirname(configurationPath),
    `.${path.basename(configurationPath)}.${process.pid}.${Date.now()}.tmp`,
  );
  try {
    fs.writeFileSync(temporary, `${JSON.stringify(value, null, 2)}\n`, {
      encoding: "utf8",
      flag: "wx",
      mode: 0o600,
    });
    fs.chmodSync(temporary, 0o600);
    fs.renameSync(temporary, configurationPath);
  } finally {
    try { fs.unlinkSync(temporary); } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
  }
}

module.exports = {
  defaultConfigurationPath,
  expandHome,
  loadConfiguration,
  saveConfiguration,
};
