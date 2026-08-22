"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { EvaError, usage } = require("./errors.js");

function serializationError(code, message) {
  return new EvaError(code, message);
}

function applyLimit(value, limit) {
  if (limit === undefined) return value;
  if (!Array.isArray(value)) {
    throw serializationError("LIMIT_NOT_APPLICABLE", "--limit requires a record sequence result");
  }
  return value.slice(0, limit);
}

function dumps(value, { limit, recordBudget = 200 } = {}) {
  const normalized = applyLimit(value, limit);
  if (recordBudget !== null && Array.isArray(normalized) && normalized.length > recordBudget) {
    throw serializationError(
      "RESULT_TOO_LARGE",
      `result has ${normalized.length} records; use --limit or --output`,
    );
  }
  return JSON.stringify(normalized);
}

function validateTarget(target, overwrite) {
  let parent;
  try { parent = fs.statSync(path.dirname(target)); } catch { parent = null; }
  if (!parent || !parent.isDirectory()) {
    throw serializationError("OUTPUT_PARENT_MISSING", "output parent directory does not exist");
  }
  let stats;
  try { stats = fs.lstatSync(target); } catch (error) {
    if (error.code === "ENOENT") return;
    throw error;
  }
  if (!stats.isFile()) {
    throw serializationError("OUTPUT_PATH_INVALID", "output path must be a regular file");
  }
  if (!overwrite) throw serializationError("OUTPUT_EXISTS", "output path already exists");
}

function atomicWrite(target, content, overwrite) {
  validateTarget(target, overwrite);
  const temporary = path.join(
    path.dirname(target),
    `.${path.basename(target)}.${process.pid}.${Date.now()}.tmp`,
  );
  let descriptor;
  try {
    descriptor = fs.openSync(temporary, "wx", 0o600);
    fs.writeFileSync(descriptor, content, "utf8");
    fs.fsyncSync(descriptor);
    fs.closeSync(descriptor);
    descriptor = undefined;
    if (overwrite) fs.renameSync(temporary, target);
    else {
      try { fs.linkSync(temporary, target); } catch (error) {
        if (error.code === "EEXIST") {
          throw serializationError("OUTPUT_EXISTS", "output path already exists");
        }
        throw error;
      }
      fs.unlinkSync(temporary);
    }
  } finally {
    if (descriptor !== undefined) fs.closeSync(descriptor);
    try { fs.unlinkSync(temporary); } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
  }
}

function csvCell(value) {
  let text;
  if (value === null || value === undefined) text = "";
  else if (typeof value === "boolean") text = value ? "True" : "False";
  else text = String(value);
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function recordsForFormat(value, format) {
  if (!Array.isArray(value) || !value.every((record) => record && !Array.isArray(record) && typeof record === "object")) {
    throw serializationError(
      "INCOMPATIBLE_OUTPUT_FORMAT",
      `${format} requires a sequence of record objects`,
    );
  }
  return value;
}

function csvContent(value) {
  const records = recordsForFormat(value, "csv");
  if (!records.length) return "";
  const fields = Object.keys(records[0]);
  const expected = new Set(fields);
  for (const record of records) {
    const keys = Object.keys(record);
    if (
      keys.length !== fields.length ||
      keys.some((key) => !expected.has(key)) ||
      Object.values(record).some((item) => item !== null && typeof item === "object")
    ) {
      throw serializationError(
        "INCOMPATIBLE_OUTPUT_FORMAT",
        "csv requires consistent flat record fields",
      );
    }
  }
  const lines = [fields.map(csvCell).join(",")];
  for (const record of records) lines.push(fields.map((field) => csvCell(record[field])).join(","));
  return `${lines.join("\n")}\n`;
}

function exportResult(value, { output, format, overwrite, limit }) {
  const target = path.resolve(output);
  const extension = path.extname(target).slice(1).toLowerCase();
  const known = new Set(["csv", "json", "jsonl", "parquet"]);
  if (format && known.has(extension) && extension !== format) {
    throw serializationError(
      "OUTPUT_FORMAT_MISMATCH",
      "explicit output format conflicts with the file extension",
    );
  }
  const selected = format || extension;
  if (!known.has(selected)) {
    throw serializationError("UNSUPPORTED_OUTPUT_FORMAT", "output format is not supported");
  }
  const normalized = applyLimit(value, limit);
  let content;
  if (selected === "parquet") {
    recordsForFormat(normalized, "parquet");
    throw serializationError(
      "PARQUET_UNAVAILABLE",
      "Parquet output requires the evatick[parquet] extra",
    );
  } else if (selected === "csv") content = csvContent(normalized);
  else if (selected === "jsonl") {
    content = recordsForFormat(normalized, "jsonl").map((record) => JSON.stringify(record)).join("\n");
    if (content) content += "\n";
  } else content = `${JSON.stringify(normalized)}\n`;
  atomicWrite(target, content, overwrite);
  return { path: target, records: Array.isArray(normalized) ? normalized.length : 1 };
}

function emit(value, options = {}) {
  if (!options.output) {
    if (options.format) throw usage("--format requires --output");
    process.stdout.write(`${dumps(value, { limit: options.limit })}\n`);
    return;
  }
  process.stdout.write(`${dumps(exportResult(value, options))}\n`);
}

module.exports = { dumps, emit, exportResult };
