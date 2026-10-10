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
# Source verification: Git checkout OR approved WIN19D transfer archive.
# Never silently bypass provenance checks.
$gitDir = Join-Path $root '.git'
if (Test-Path -LiteralPath $gitDir) {
    $git = Get-Command git -ErrorAction SilentlyContinue
    if (-not $git) { throw 'Git repository detected but git.exe is unavailable; refusing archive fallback' }
    $head = (& git rev-parse --short=7 HEAD).Trim()
    if ($LASTEXITCODE -ne 0 -or $head -ne '904f037') { throw "Expected WIN1.9d commit 904f037, got: $head" }
    $branch = (& git branch --show-current).Trim()
    if ($LASTEXITCODE -ne 0 -or $branch -ne 'rc1-etap-1-dashboard') { throw "Unexpected branch: $branch" }
    & git diff --quiet --exit-code
    if ($LASTEXITCODE -ne 0) { throw 'Tracked working files modified; aborting release build' }
    & git diff --cached --quiet --exit-code
    if ($LASTEXITCODE -ne 0) { throw 'Staged changes present; aborting release build' }
    Write-Host 'WIN1.9d source: verified Git checkpoint 904f037'
} else {
    # Source archive mode is only valid for the WIN1.7a source tree updated
    # with the exact five tracked files from commit 904f037.
    $archive = Join-Path $env:USERPROFILE 'Downloads\WIN19D_WINDOWS_UPDATE.zip'
    if (-not (Test-Path -LiteralPath $archive -PathType Leaf)) { throw "Required approved source archive missing: $archive" }
    $expectedHash = 'e951cd01a711c1c08f8675a1ae0c7c7dea7c15772c1c61578cbbd143d92c1713'
    $actualHash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actualHash -ne $expectedHash) { throw 'WIN19D source archive SHA256 mismatch' }
    $expectedFiles = @(
        'app/config.py',
        'app/windows_portable_launcher.py',
        'deployment/windows/package_win19b.ps1',
        'deployment/windows/verify_win19c.ps1',
        'deployment/windows/release_win19d.ps1'
    )
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($archive)
    try {
        $archiveFiles = @($zip.Entries | Where-Object { -not $_.FullName.EndsWith('/') })
        $names = @($archiveFiles | ForEach-Object { $_.FullName.Replace('\','/') })
        if ($names.Count -ne $expectedFiles.Count) { throw 'Unexpected file count in WIN19D source archive' }
        foreach ($name in $names) {
            if ($name -notin $expectedFiles) { throw "Unexpected source archive entry: $name" }
        }
        foreach ($relative in $expectedFiles) {
            $entry = $zip.GetEntry($relative)
            if ($null -eq $entry) { throw "Missing approved archive entry: $relative" }
            $file = Join-Path $root ($relative.Replace('/','\'))
            if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing source file: $relative" }
            $stream = $entry.Open()
            $sha = [Security.Cryptography.SHA256]::Create()
            try { $approvedHash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') }
            finally { $sha.Dispose(); $stream.Dispose() }
            if ($relative -eq 'deployment/windows/release_win19d.ps1') {
                # FIX1 intentionally replaces the archived WIN1.9d release script.
                continue
            }
            $installedHash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
            if ($installedHash -ne $approvedHash) { throw "Source differs from approved archive: $relative" }
        }
    } finally { $zip.Dispose() }
    # This is not a full-tree check: base sources must remain the trusted WIN1.7a tree.
    Write-Host 'WIN1.9d source: four application/packaging files match approved SHA256 archive; FIX1 release script is independently verified at install'
    Write-Warning 'Archive mode verifies five changed files, not the entire original WIN1.7a source tree.'
}
$outStandard = Join-Path $root 'dist\Inwestor_5_Windows_Standard_WIN10_x64.zip'
$outUSB = Join-Path $root 'dist\Inwestor_5_Windows_USB_WIN10_x64.zip'
foreach ($out in @($outStandard,$outUSB)) {
    if (Test-Path -LiteralPath $out) { throw "Existing release will not be overwritten: $out" }
}
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Windows .venv missing. Run deployment\windows\setup_win16.ps1 first (it also builds).' }
& $python -c 'import sys,struct; assert sys.platform == chr(119)+chr(105)+chr(110)+chr(51)+chr(50) and sys.version_info[:2] == (3,13) and struct.calcsize(chr(80)) == 8'
if ($LASTEXITCODE -ne 0) { throw 'Windows Python 3.13 x64 required' }
& $python -c 'import yfinance as yf; assert hasattr(yf,chr(115)+chr(101)+chr(116)+chr(95)+chr(116)+chr(122)+chr(95)+chr(99)+chr(97)+chr(99)+chr(104)+chr(101)+chr(95)+chr(108)+chr(111)+chr(99)+chr(97)+chr(116)+chr(105)+chr(111)+chr(110)) and hasattr(yf.cache,chr(115)+chr(101)+chr(116)+chr(95)+chr(99)+chr(97)+chr(99)+chr(104)+chr(101)+chr(95)+chr(108)+chr(111)+chr(99)+chr(97)+chr(116)+chr(105)+chr(111)+chr(110))'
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
