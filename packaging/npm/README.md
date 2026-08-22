# EVA CLI

EVA CLI is a stable, machine-readable market-data command-line client for LLMs,
AI agents, and automation. It connects to the versioned EVA HTTP API.

## Install

```shell
npm install --global @evatick/cli
eva version
```

It can also be run without a global installation:

```shell
npx @evatick/cli health
```

The npm package installs a native executable for the current platform. Python is
not required. Supported targets are macOS arm64/x64, Linux x64 (glibc), and
Windows x64.

JSON, JSONL, and CSV exports are supported. Parquet export remains available in
the Python distribution (`pip install 'evatick[parquet]'`) and is intentionally
not bundled into the native npm executables.

See the [EVA CLI repository](https://github.com/xiaochaohit/evatick-cli) for
commands, configuration, source code, and license information.
