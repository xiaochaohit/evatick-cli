# 0064 Implement the npm CLI in Node.js

## Status

Proposed on `feat/node-cli`; supersedes ADR 0063 only if this branch is merged.

## Context

The first npm distribution used a JavaScript launcher plus four platform
packages containing PyInstaller one-file executables. On macOS, even local
commands such as `eva config show` took several seconds because every invocation
started the bootloader, unpacked CPython, and loaded temporary dynamic libraries.
The CLI is a thin HTTP client and does not otherwise need a native runtime.

## Decision

`@evatick/cli` contains a dependency-free Node.js implementation of the complete
published v1 command tree. It owns the same configuration schema, HTTP paths,
retry behavior, machine-readable errors, result limits, and JSON/JSONL/CSV file
exports as the Python implementation.

The npm release consists of `@evatick/cli` and `@evatick/skill`. It no longer
builds or publishes platform-specific packages. Parquet output remains exclusive
to the optional Python distribution because Node's standard library has no
Parquet writer.

The Python package remains available while the Node implementation is evaluated.
Contract tests cover both implementations so differences are explicit.

## Consequences

Local npm CLI commands start without PyInstaller extraction, npm installation is
platform-independent, and the release workflow has no native build matrix. The
public `version` result reports `node` for the npm implementation and `python`
for the Python implementation. Maintainers must keep both implementations aligned
until a separate decision retires the Python CLI.
