from __future__ import annotations

import json
import os
import stat
from pathlib import Path

from scripts.build_npm_packages import TARGETS, build_packages


def test_npm_packages_are_generated_from_the_python_project_version(tmp_path: Path) -> None:
    artifacts = tmp_path / "native"
    artifacts.mkdir()
    for target in TARGETS:
        suffix = ".exe" if target == "win32-x64" else ""
        executable = artifacts / f"eva-{target}{suffix}"
        executable.write_bytes(b"native executable")

    output = tmp_path / "npm"
    build_packages(artifacts, output)

    main = json.loads((output / "cli" / "package.json").read_text())
    assert main["name"] == "@evatick/cli"
    assert main["version"] == "0.3.2"
    assert main["bin"] == {"eva": "bin/eva.js"}
    assert main["optionalDependencies"] == {
        f"@evatick/cli-{target}": "0.3.2" for target in TARGETS
    }

    for target, metadata in TARGETS.items():
        package = output / f"cli-{target}"
        manifest = json.loads((package / "package.json").read_text())
        assert manifest["os"] == [metadata["os"]]
        assert manifest["cpu"] == [metadata["cpu"]]
        executable = package / "bin" / str(metadata["executable"])
        assert executable.is_file()
        if os.name != "nt":
            assert executable.stat().st_mode & stat.S_IXUSR
        assert (package / "licenses" / "CPYTHON.txt").is_file()
        assert (package / "licenses" / "CLICK.txt").is_file()
        assert (package / "licenses" / "PYINSTALLER.txt").is_file()


def test_npm_package_build_fails_when_a_native_executable_is_missing(tmp_path: Path) -> None:
    artifacts = tmp_path / "native"
    artifacts.mkdir()

    try:
        build_packages(artifacts, tmp_path / "npm")
    except SystemExit as error:
        assert "missing native executable" in str(error)
    else:
        raise AssertionError("package build unexpectedly succeeded")
