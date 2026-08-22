from __future__ import annotations

import argparse
import platform
import shutil
from pathlib import Path

import PyInstaller.__main__

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CURRENT_TARGETS = {
    ("Darwin", "arm64"): "darwin-arm64",
    ("Darwin", "x86_64"): "darwin-x64",
    ("Linux", "x86_64"): "linux-x64",
    ("Windows", "AMD64"): "win32-x64",
}


def current_target() -> str:
    key = (platform.system(), platform.machine())
    try:
        return CURRENT_TARGETS[key]
    except KeyError as error:
        raise SystemExit(f"unsupported build host: {key[0]} {key[1]}") from error


def main() -> None:
    parser = argparse.ArgumentParser(description="Build one native EVA executable.")
    parser.add_argument("--target", required=True)
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "dist" / "native")
    arguments = parser.parse_args()

    detected = current_target()
    if arguments.target != detected:
        raise SystemExit(
            f"target {arguments.target} does not match build host {detected}; "
            "native executables must be built on their target OS and architecture"
        )

    work_root = PROJECT_ROOT / "build" / "pyinstaller" / detected
    shutil.rmtree(work_root, ignore_errors=True)
    executable_name = "eva.exe" if detected == "win32-x64" else "eva"
    PyInstaller.__main__.run([
        str(PROJECT_ROOT / "evatick_cli" / "__main__.py"),
        "--name", "eva",
        "--onefile",
        "--clean",
        "--noconfirm",
        # Parquet remains a Python-only optional extra. Bundling PyArrow would add
        # tens of megabytes and platform-specific native libraries to every npm
        # executable even when users only need JSON, JSONL, or CSV.
        "--exclude-module", "pyarrow",
        "--distpath", str(work_root / "dist"),
        "--workpath", str(work_root / "work"),
        "--specpath", str(work_root),
    ])

    built = work_root / "dist" / executable_name
    if not built.is_file():
        raise SystemExit(f"PyInstaller did not create {built}")
    arguments.output_dir.mkdir(parents=True, exist_ok=True)
    suffix = ".exe" if detected == "win32-x64" else ""
    destination = arguments.output_dir / f"eva-{detected}{suffix}"
    shutil.copy2(built, destination)
    destination.chmod(0o755)
    print(destination)


if __name__ == "__main__":
    main()
