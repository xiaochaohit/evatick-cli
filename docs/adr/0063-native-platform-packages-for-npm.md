# 0063 Ship native platform packages through npm

## Status

Accepted.

## Decision

EVA publishes `@evatick/cli` as a small Node.js launcher with exact-version
optional dependencies on four native packages: macOS arm64, macOS x64, Linux
x64 glibc, and Windows x64. Each native package contains a PyInstaller-built
executable produced and smoke-tested on its target GitHub-hosted runner. The
platform packages are published before the launcher package.

The npm executables bundle CPython and Click so end users do not need Python.
They exclude the optional PyArrow dependency; npm installations support JSON,
JSONL, and CSV exports, while Parquet remains available from the Python
distribution.

## Consequences

The Python implementation remains the single command-contract implementation,
avoiding a second TypeScript CLI. Releases must build and publish five npm
packages with one version, retain third-party notices in native packages, and
follow `docs/npm-release.md`. A failed or partial publish is recovered with a
new patch version because npm versions are immutable.
