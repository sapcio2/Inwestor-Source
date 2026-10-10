# Windows 11 build bootstrap; run in PowerShell from extracted project.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:OS -ne 'Windows_NT') { throw 'Windows only' }
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location $root
if (-not (Test-Path 'deployment\windows\Inwestor.spec')) { throw 'Missing WIN1.5 spec' }
Write-Host 'WIN1.6: Preparing Windows build. Nothing will be installed system-wide automatically.'
# WIN1.6 FIX2: choose Python 3.13 x64, never silently select 3.15.
$cmd = $null
$candidates = @(
    @{ File = (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'); Args = @() },
    @{ File = 'C:\Program Files\Python313\python.exe'; Args = @() },
    @{ File = 'py'; Args = @('-3.13') },
    @{ File = 'python'; Args = @() }
)
foreach ($candidate in $candidates) {
    try {
        $check = 'import sys,struct; assert sys.version_info[:2] == (3,13) and struct.calcsize("P") == 8'
        & $candidate.File @($candidate.Args) -c $check 2>$null
        if ($LASTEXITCODE -eq 0) { $cmd = $candidate; break }
    } catch { }
}
# Official Windows Python downloads: https://www.python.org/downloads/windows
# No installation attempted: Python must already be installed by the user.
if ($null -eq $cmd) { throw 'Python 3.13 x64 not found. Install Python 3.13 64-bit and reopen PowerShell.' }
$venv = Join-Path $root '.venv'
if (Test-Path -LiteralPath $venv) {
    $exe = Join-Path $venv 'Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $exe)) { throw 'Existing .venv is not Windows-compatible; rename it manually, then rerun.' }
    & $exe -c 'import sys,struct; assert sys.version_info[:2] == (3,13) and struct.calcsize("P") == 8'
    if ($LASTEXITCODE -ne 0) { throw 'Existing .venv is not Python 3.13 x64; rename it manually before rebuilding.' }
} else {
    $createArgs = @()
    
    $createArgs += @('-m','venv', $venv)
    & $cmd.File @($cmd.Args) @createArgs
    if ($LASTEXITCODE -ne 0) { throw 'Failed to create venv' }
}
$exe = Join-Path $venv 'Scripts\python.exe'
& $exe -m pip --version
if ($LASTEXITCODE -ne 0) { throw 'pip unavailable' }
$mainRequirements = Join-Path $root 'requirements.txt'
$backendRequirements = Join-Path $root 'requirements-backend.txt'
foreach ($requirements in @($mainRequirements, $backendRequirements)) {
    if (-not (Test-Path -LiteralPath $requirements -PathType Leaf)) {
        throw "Missing required dependency list: $requirements"
    }
    Write-Host "Installing dependencies from $requirements"
    & $exe -m pip install -r $requirements
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed: $requirements" }
}
# NumPy 2.5.3 failed native DLL loading on tested Windows 10; 2.2.6 passed.
& $exe -m pip install --only-binary=:all: 'numpy==2.2.6'
if ($LASTEXITCODE -ne 0) { throw 'Windows NumPy wheel install failed' }
& $exe -c 'import numpy; assert numpy.__version__ == "2.2.6"'
if ($LASTEXITCODE -ne 0) { throw 'NumPy DLL load failed' }
& $exe -c 'import fastapi, uvicorn, httpx, pandas, yfinance; print("WIN1.6 FIX2 dependency imports OK")' 
if ($LASTEXITCODE -ne 0) { throw 'Required Windows dependencies cannot be imported' }
& $exe -m pip install 'pyinstaller>=6,<7'
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller install failed' }
& (Join-Path $PSScriptRoot 'build_windows.ps1')
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
Write-Host 'WIN1.6 build complete. Next: .\deployment\windows\smoke_win16.ps1'
