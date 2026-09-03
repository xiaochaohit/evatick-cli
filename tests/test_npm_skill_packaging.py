from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from scripts.build_npm_skill_package import build_skill_package


def run_installer(package: Path, codex_home: Path, command: str) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["CODEX_HOME"] = str(codex_home)
    return subprocess.run(
        ["node", str(package / "bin" / "eva-skill.js"), command],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def test_skill_package_installs_and_updates_with_a_backup(tmp_path: Path) -> None:
    package = tmp_path / "package"
    build_skill_package(package)
    manifest = json.loads((package / "package.json").read_text())
    assert manifest["name"] == "@evatick/skill"
    assert manifest["version"] == "0.4.4"
    assert manifest["bin"] == {"eva": "bin/eva.js", "eva-skill": "bin/eva-skill.js"}
    assert manifest["dependencies"] == {"@evatick/cli": "0.4.4"}
    assert manifest["description"] == (
        "Codex Skill for querying A-share, Chinese index, domestic and global futures, "
        "exchange-scoped crypto, and server-local data through EVA Tick"
    )
    assert {"codex", "codex-skill", "agent-skill", "financial-data"} <= set(manifest["keywords"])

    codex_home = tmp_path / "codex"
    installed = run_installer(package, codex_home, "install")
    assert installed.returncode == 0, installed.stderr
    target = codex_home / "skills" / "eva"
    assert (target / "SKILL.md").is_file()
    (target / "user-note.txt").write_text("preserve in backup")

    duplicate = run_installer(package, codex_home, "install")
    assert duplicate.returncode == 1
    assert "eva-skill update" in duplicate.stderr

    updated = run_installer(package, codex_home, "update")
    assert updated.returncode == 0, updated.stderr
    backup = Path(json.loads(updated.stdout)["backup"])
    assert (backup / "user-note.txt").read_text() == "preserve in backup"
    assert not (target / "user-note.txt").exists()

    status = run_installer(package, codex_home, "status")
    assert json.loads(status.stdout) == {"installed": True, "path": str(target)}
