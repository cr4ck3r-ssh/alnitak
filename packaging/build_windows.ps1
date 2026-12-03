# Build the Windows installer: dist\Alnitak-Setup-<version>.exe and its .sha256 file.
#
#   powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
#
# Needs: a Python with the project installed with the voice extras and PyInstaller
# (python -m pip install -e ".[voice]" pyinstaller) and Inno Setup 6 (winget install
# JRSoftware.InnoSetup). Pass -Python to choose the interpreter.
param(
    [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Version = & $Python -c "import alnitak; print(alnitak.__version__)"
if ($LASTEXITCODE -ne 0) { throw "could not read the version (is the project installed?)" }
Write-Host "Building Alnitak $Version"

& $Python -m PyInstaller --clean --noconfirm --distpath dist --workpath build\pyinstaller packaging\alnitak.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$Iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) { throw "Inno Setup 6 not found (winget install JRSoftware.InnoSetup)" }

& $Iscc /Qp "/DAppVersion=$Version" packaging\alnitak.iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }

$Setup = Join-Path $Root "dist\Alnitak-Setup-$Version.exe"
$Hash = (Get-FileHash -Algorithm SHA256 $Setup).Hash.ToLower()
Set-Content -Encoding ascii -NoNewline -Path "$Setup.sha256" -Value "$Hash  Alnitak-Setup-$Version.exe`n"
Write-Host "Done: $Setup"
Write-Host "SHA-256: $Hash"
