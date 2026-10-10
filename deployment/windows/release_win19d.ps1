# WIN1.9d: native Windows release build -> dual packaging -> archive verification.
# Requires a Windows checkout at WIN1.9c and an existing Windows .venv.
param([switch]$SkipBuild)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:OS -ne 'Windows_NT') { throw 'WIN1.9d must run on native Windows' }
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location -LiteralPath $root
$required = @('deployment\windows\build_windows.ps1', 'deployment\windows\package_win19b.ps1', 'deployment\windows\verify_win19c.ps1', 'deployment\windows\Inwestor.spec')
foreach ($relative in $required) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $relative) -PathType Leaf)) { throw "Missing prerequisite: $relative" }
}
# Protect the existing release archives and refuse to publish from a different checkpoint.
$git = Get-Command git -ErrorAction Stop
$head = (& git rev-parse --short=7 HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $head -ne '3d0b8eb') { throw "Expected WIN1.9c commit 3d0b8eb, got: $head" }
$branch = (& git branch --show-current).Trim()
if ($LASTEXITCODE -ne 0 -or $branch -ne 'rc1-etap-1-dashboard') { throw "Unexpected branch: $branch" }
& git diff --quiet --exit-code
if ($LASTEXITCODE -ne 0) { throw 'Tracked working files modified; aborting release build' }
& git diff --cached --quiet --exit-code
if ($LASTEXITCODE -ne 0) { throw 'Staged changes present; aborting release build' }
$outStandard = Join-Path $root 'dist\Inwestor_5_Windows_Standard_WIN10_x64.zip'
$outUSB = Join-Path $root 'dist\Inwestor_5_Windows_USB_WIN10_x64.zip'
foreach ($out in @($outStandard,$outUSB)) {
    if (Test-Path -LiteralPath $out) { throw "Existing release will not be overwritten: $out" }
}
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Windows .venv missing. Run deployment\windows\setup_win16.ps1 first (it also builds).' }
& $python -c 'import sys,struct; assert sys.platform == "win32" and sys.version_info[:2] == (3,13) and struct.calcsize("P") == 8'
if ($LASTEXITCODE -ne 0) { throw 'Windows Python 3.13 x64 required' }
& $python -c 'import yfinance as yf; assert hasattr(yf,"set_tz_cache_location") and hasattr(yf.cache,"set_cache_location")'
if ($LASTEXITCODE -ne 0) { throw 'Incompatible yfinance cache API' }
if (-not $SkipBuild) {
    Write-Host 'WIN1.9d [1/3] Building fresh EXE...'
    & (Join-Path $root 'deployment\windows\build_windows.ps1')
} else {
    Write-Warning 'SkipBuild requested: existing dist\Inwestor is NOT proven fresh. Do not publish without fresh build.'
}
$exe = Join-Path $root 'dist\Inwestor\Inwestor.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Missing built Inwestor.exe' }
Write-Host 'WIN1.9d [2/3] Packaging Standard + USB...'
& (Join-Path $root 'deployment\windows\package_win19b.ps1')
Write-Host 'WIN1.9d [3/3] Verifying archive contents and SHA256...'
& (Join-Path $root 'deployment\windows\verify_win19c.ps1')
foreach ($out in @($outStandard,$outUSB)) {
    if (-not (Test-Path -LiteralPath $out -PathType Leaf)) { throw "Missing output: $out" }
    $item = Get-Item -LiteralPath $out
    Write-Host ("RELEASE: {0} ({1:N1} MB)" -f $item.FullName, ($item.Length / 1MB))
    Write-Host "SHA256: $((Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash)"
}
Write-Host 'WIN1.9d BUILD + PACKAGE + VERIFY OK'
Write-Warning 'Before GitHub publication: run one native Windows EXE smoke test for both data modes.'
