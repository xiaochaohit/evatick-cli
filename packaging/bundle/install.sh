#!/bin/sh
set -eu

bundle_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python_command=${EVATICK_PYTHON:-python3}
install_root=${EVATICK_INSTALL_ROOT:-"$HOME/.local/share/evatick"}
bin_dir=${EVATICK_BIN_DIR:-"$HOME/.local/bin"}
wheel=$(find "$bundle_dir/packages" -maxdepth 1 -name 'evatick-*-py3-none-any.whl' -print | head -n 1)

if [ -z "$wheel" ]; then
    echo "EVA Tick CLI wheel is missing from the bundle." >&2
    exit 1
fi

"$python_command" -c 'import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] <= (3, 14) else 1)' || {
    echo "CPython 3.11 through 3.14 is required." >&2
    exit 1
}

mkdir -p "$install_root" "$bin_dir"
"$python_command" -m venv "$install_root/venv"
"$install_root/venv/bin/python" -m pip install --upgrade "$wheel"
ln -sfn "$install_root/venv/bin/evatick" "$bin_dir/evatick"

"$install_root/venv/bin/evatick" version
echo "EVA Tick CLI installed: $bin_dir/evatick"
