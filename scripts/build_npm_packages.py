from __future__ import annotations

import argparse
import json
import shutil
import tomllib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
NPM_SOURCE = PROJECT_ROOT / "packaging" / "npm"
TARGETS = {
    "darwin-arm64": {"os": "darwin", "cpu": "arm64", "executable": "eva"},
    "darwin-x64": {"os": "darwin", "cpu": "x64", "executable": "eva"},
    "linux-x64": {"os": "linux", "cpu": "x64", "executable": "eva"},
    "win32-x64": {"os": "win32", "cpu": "x64", "executable": "eva.exe"},
}


def project_version() -> str:
    project = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return project["project"]["version"]


def common_manifest(name: str, version: str, description: str) -> dict[str, object]:
    return {
        "name": name,
        "version": version,
        "description": description,
        "license": "MIT",
        "repository": {
            "type": "git",
            "url": "git+https://github.com/xiaochaohit/evatick-cli.git",
        },
        "homepage": "https://github.com/xiaochaohit/evatick-cli#readme",
        "bugs": "https://github.com/xiaochaohit/evatick-cli/issues",
        "publishConfig": {"access": "public"},
    }


def write_manifest(path: Path, manifest: dict[str, object]) -> None:
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def build_packages(artifacts: Path, output: Path) -> None:
    version = project_version()
    shutil.rmtree(output, ignore_errors=True)
    output.mkdir(parents=True)

    for target, metadata in TARGETS.items():
        suffix = ".exe" if target == "win32-x64" else ""
        source = artifacts / f"eva-{target}{suffix}"
        if not source.is_file():
            raise SystemExit(f"missing native executable: {source}")
        package = output / f"cli-{target}"
        (package / "bin").mkdir(parents=True)
        destination = package / "bin" / str(metadata["executable"])
        shutil.copy2(source, destination)
        destination.chmod(0o755)
        shutil.copy2(PROJECT_ROOT / "LICENSE", package / "LICENSE")
        shutil.copy2(PROJECT_ROOT / "THIRD_PARTY_NOTICES.md", package / "THIRD_PARTY_NOTICES.md")
        shutil.copytree(NPM_SOURCE / "licenses", package / "licenses")
        manifest = common_manifest(
            f"@evatick/cli-{target}",
            version,
            f"Native {target} executable for EVA CLI",
        )
        manifest.update({
            "os": [metadata["os"]],
            "cpu": [metadata["cpu"]],
            "files": ["bin", "licenses", "LICENSE", "THIRD_PARTY_NOTICES.md"],
        })
        write_manifest(package / "package.json", manifest)

    main_package = output / "cli"
    (main_package / "bin").mkdir(parents=True)
    shutil.copy2(NPM_SOURCE / "launcher.js", main_package / "bin" / "eva.js")
    (main_package / "bin" / "eva.js").chmod(0o755)
    shutil.copy2(NPM_SOURCE / "README.md", main_package / "README.md")
    shutil.copy2(PROJECT_ROOT / "LICENSE", main_package / "LICENSE")
    manifest = common_manifest(
        "@evatick/cli",
        version,
        "EVA market data command-line client for LLMs, agents, and automation",
    )
    manifest.update({
        "bin": {"eva": "bin/eva.js"},
        "files": ["bin", "README.md", "LICENSE"],
        "engines": {"node": ">=18"},
        "optionalDependencies": {
            f"@evatick/cli-{target}": version for target in TARGETS
        },
    })
    write_manifest(main_package / "package.json", manifest)


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble publishable EVA npm packages.")
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "dist" / "npm")
    arguments = parser.parse_args()
    build_packages(arguments.artifacts.resolve(), arguments.output.resolve())
    print(arguments.output.resolve())


if __name__ == "__main__":
    main()
