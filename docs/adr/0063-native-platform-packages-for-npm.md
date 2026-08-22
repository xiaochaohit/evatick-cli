# 0063 Ship native platform packages through npm

## Status

Superseded by ADR 0064.

## Decision

EVA publishes `@evatick/cli` as a small Node.js launcher with exact-version
optional dependencies on four native packages: macOS arm64, macOS x64, Linux
x64 glibc, and Windows x64. Each native package contains a PyInstaller-built
executable produced and smoke-tested on its target GitHub-hosted runner. The
platform packages are published before the launcher package.

EVA also publishes `@evatick/skill`, which contains the `eva` Codex Skill and
depends on the exact matching `@evatick/cli` version. It provides an explicit
`eva-skill install|update|status` command instead of a lifecycle script. An
update preserves the previous Skill directory as a recoverable backup.

The npm executables bundle CPython and Click so end users do not need Python.
They exclude the optional PyArrow dependency; npm installations support JSON,
JSONL, and CSV exports, while Parquet remains available from the Python
distribution.

## Consequences

The Python implementation remains the single command-contract implementation,
avoiding a second TypeScript CLI. Releases must build and publish six npm
packages with one version, retain third-party notices in native packages, and
follow `docs/npm-release.md`. The Skill source is maintained under `skills/eva`
and validated before packaging. A failed or partial publish is recovered with
a new patch version because npm versions are immutable.
