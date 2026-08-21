# EVA Tick CLI bundle installation

This bundle installs the included EVA Tick CLI release.

## Requirements

- CPython 3.11–3.14, 64-bit
- Internet access during installation for the lightweight CLI dependencies

## macOS or Linux

Extract the ZIP, open a terminal in the extracted directory, and run:

```shell
sh install.sh
```

The installer creates an isolated environment under `~/.local/share/evatick`
and links the command at `~/.local/bin/evatick`.

Ensure `~/.local/bin` is in `PATH`, then verify:

```shell
evatick version
evatick --help
```

## Windows PowerShell

Extract the ZIP, open PowerShell in the extracted directory, and run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\install.ps1
```

The installer creates an isolated environment under `%LOCALAPPDATA%\evatick`
and creates `%LOCALAPPDATA%\evatick\bin\evatick.cmd`.

Add `%LOCALAPPDATA%\evatick\bin` to `PATH`, then run `evatick version`.

## Custom locations

macOS/Linux environment variables:

- `EVATICK_INSTALL_ROOT`: isolated CLI location
- `EVATICK_BIN_DIR`: command-link directory
- `EVATICK_PYTHON`: Python executable

Windows installer parameters:

```powershell
.\install.ps1 -InstallRoot D:\Apps\evatick -BinDir D:\Apps\bin
```

## Integrity

`SHA256SUMS` contains a checksum for every bundled payload file. Verify it before installation when the ZIP was transferred through an untrusted channel.
