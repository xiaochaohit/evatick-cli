from __future__ import annotations

import argparse
import json
import shutil
import tomllib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
NPM_SOURCE = PROJECT_ROOT / "packaging" / "npm"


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


def build_package(output: Path) -> None:
    version = project_version()
    shutil.rmtree(output, ignore_errors=True)
    output.mkdir(parents=True)
    shutil.copytree(NPM_SOURCE / "bin", output / "bin")
    shutil.copytree(NPM_SOURCE / "lib", output / "lib")
    (output / "bin" / "eva.js").chmod(0o755)
    shutil.copy2(NPM_SOURCE / "README.md", output / "README.md")
    shutil.copy2(PROJECT_ROOT / "LICENSE", output / "LICENSE")
    manifest = common_manifest(
        "@evatick/cli",
        version,
        "EVA Tick CLI for deterministic A-share, Chinese index, domestic and global futures, exchange-scoped crypto, and server-local data",
    )
    manifest.update({
        "bin": {"eva": "bin/eva.js"},
        "files": ["bin", "lib", "README.md", "LICENSE"],
        "engines": {"node": ">=18"},
        "keywords": [
            "eva-tick",
            "financial-data",
            "market-data",
            "ai-agent",
            "llm",
            "codex",
            "automation",
            "quantitative-finance",
            "openapi",
            "akshare",
            "a-share",
            "china-stock-market",
        ],
    })
    write_manifest(output / "package.json", manifest)


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble the publishable EVA npm package.")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "dist" / "npm" / "cli")
    arguments = parser.parse_args()
    build_package(arguments.output.resolve())
    print(arguments.output.resolve())


if __name__ == "__main__":
    main()
