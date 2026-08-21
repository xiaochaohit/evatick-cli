param(
    [string]$InstallRoot = "$env:LOCALAPPDATA\evatick",
    [string]$BinDir = "$env:LOCALAPPDATA\evatick\bin",
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$BundleDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Wheel = Get-ChildItem "$BundleDir\packages\evatick-*-py3-none-any.whl" | Select-Object -First 1
if (-not $Wheel) {
    throw "EVA Tick CLI wheel is missing from the bundle."
}

& $Python -c "import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] <= (3, 14) else 1)"
if ($LASTEXITCODE -ne 0) {
    throw "CPython 3.11 through 3.14 is required."
}

New-Item -ItemType Directory -Force -Path $InstallRoot, $BinDir | Out-Null
& $Python -m venv "$InstallRoot\venv"
& "$InstallRoot\venv\Scripts\python.exe" -m pip install --upgrade $Wheel.FullName

$Launcher = "@echo off`r`n`"$InstallRoot\venv\Scripts\evatick.exe`" %*`r`n"
Set-Content -Path "$BinDir\evatick.cmd" -Value $Launcher -Encoding Ascii

& "$InstallRoot\venv\Scripts\evatick.exe" version
Write-Host "EVA Tick CLI installed: $BinDir\evatick.cmd"
