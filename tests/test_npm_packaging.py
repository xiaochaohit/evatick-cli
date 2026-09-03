from __future__ import annotations

import json
import os
import stat
import subprocess
from pathlib import Path

from scripts.build_npm_packages import build_package


def test_npm_package_is_dependency_free_node_cli(tmp_path: Path) -> None:
    output = tmp_path / "cli"
    build_package(output)

    manifest = json.loads((output / "package.json").read_text())
    assert manifest["name"] == "@evatick/cli"
    assert manifest["version"] == "0.4.4"
    assert manifest["bin"] == {"eva": "bin/eva.js"}
    assert manifest["engines"] == {"node": ">=18"}
    assert manifest["description"] == (
        "EVA Tick CLI for deterministic A-share, Chinese index, domestic and global "
        "futures, exchange-scoped crypto, and server-local data"
    )
    assert {"financial-data", "market-data", "ai-agent", "codex"} <= set(manifest["keywords"])
    assert "dependencies" not in manifest
    assert "optionalDependencies" not in manifest
    assert (output / "lib" / "cli.js").is_file()
    executable = output / "bin" / "eva.js"
    if os.name != "nt":
        assert executable.stat().st_mode & stat.S_IXUSR

    result = subprocess.run(
        ["node", str(executable), "version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    version = json.loads(result.stdout)
    assert version["eva_cli"] == "0.4.4"
    assert version["eva_server_api"] == "v1"
    assert version["node"]


def test_npm_package_contains_only_portable_files(tmp_path: Path) -> None:
    output = tmp_path / "cli"
    build_package(output)

    relative_files = {
        item.relative_to(output).as_posix()
        for item in output.rglob("*")
        if item.is_file()
    }
    assert relative_files == {
        "LICENSE",
        "README.md",
        "bin/eva.js",
        "lib/cli.js",
        "lib/config.js",
        "lib/errors.js",
        "lib/http-client.js",
        "lib/output.js",
        "package.json",
    }
