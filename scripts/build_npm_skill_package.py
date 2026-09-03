from __future__ import annotations

import argparse
import json
import shutil
import tomllib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def project_version() -> str:
    project = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return project["project"]["version"]


def build_skill_package(output: Path) -> None:
    shutil.rmtree(output, ignore_errors=True)
    (output / "bin").mkdir(parents=True)
    shutil.copy2(PROJECT_ROOT / "packaging" / "npm" / "skill" / "launcher.js", output / "bin" / "eva-skill.js")
    (output / "bin" / "eva-skill.js").chmod(0o755)
    shutil.copy2(PROJECT_ROOT / "packaging" / "npm" / "skill" / "eva.js", output / "bin" / "eva.js")
    (output / "bin" / "eva.js").chmod(0o755)
    shutil.copytree(PROJECT_ROOT / "skills" / "eva", output / "skill" / "eva")
    shutil.copy2(PROJECT_ROOT / "packaging" / "npm" / "skill" / "README.md", output / "README.md")
    shutil.copy2(PROJECT_ROOT / "LICENSE", output / "LICENSE")
    manifest = {
        "name": "@evatick/skill",
        "version": project_version(),
        "description": "Codex Skill for querying A-share, Chinese index, domestic and global futures, exchange-scoped crypto, and server-local data through EVA Tick",
        "license": "MIT",
        "repository": {
            "type": "git",
            "url": "git+https://github.com/xiaochaohit/evatick-cli.git",
        },
        "homepage": "https://github.com/xiaochaohit/evatick-cli#readme",
        "bugs": "https://github.com/xiaochaohit/evatick-cli/issues",
        "bin": {"eva": "bin/eva.js", "eva-skill": "bin/eva-skill.js"},
        "files": ["bin", "skill", "README.md", "LICENSE"],
        "engines": {"node": ">=18"},
        "keywords": [
            "eva-tick",
            "codex",
            "codex-skill",
            "agent-skill",
            "ai-agent",
            "financial-data",
            "market-data",
            "automation",
        ],
        "dependencies": {"@evatick/cli": project_version()},
        "publishConfig": {"access": "public"},
    }
    (output / "package.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble the EVA Codex Skill npm package.")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "dist" / "npm" / "skill")
    arguments = parser.parse_args()
    build_skill_package(arguments.output.resolve())
    print(arguments.output.resolve())


if __name__ == "__main__":
    main()
