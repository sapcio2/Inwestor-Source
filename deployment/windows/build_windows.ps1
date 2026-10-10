# WIN1.5 — run on native Windows, from repository root.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location $root
if (-not (Test-Path 'app\windows_portable_launcher.py')) { throw 'Run from a checkout with WIN1.4.' }
if ($env:OS -ne 'Windows_NT') { throw 'This build must run on Windows.' }
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Create a Windows .venv and install application dependencies and pyinstaller first.' }
& $python -m PyInstaller --version
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller is not installed in Windows .venv.' }
& $python -m PyInstaller --noconfirm --clean 'deployment\windows\Inwestor.spec'
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }
$output = Join-Path $root 'dist\Inwestor'
$exe = Join-Path $output 'Inwestor.exe'
$frontend = Join-Path $output '_internal\app\frontend\index.html'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw "Missing executable: $exe" }
if (-not (Test-Path -LiteralPath $frontend -PathType Leaf)) { throw "Missing frozen frontend: $frontend" }
Write-Host "Build files verified: $exe and $frontend"
Write-Host 'Windows runtime smoke test still required before distribution.'
