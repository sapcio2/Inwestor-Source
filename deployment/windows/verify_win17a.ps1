# Run after extraction; pass -PortableDir to verify a separate folder.
param([Parameter(Mandatory=$true)][string]$PortableDir)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:OS -ne 'Windows_NT') { throw 'Windows only' }
$root = (Resolve-Path -LiteralPath $PortableDir).Path
$exe = Join-Path $root 'Inwestor.exe'
$frontend = Join-Path $root '_internal\app\frontend\index.html'
$manifest = Join-Path $root 'SHA256SUMS.txt'
foreach ($required in @($exe,$frontend,$manifest)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "Missing: $required" }
}
$lines = @(Get-Content -LiteralPath $manifest -Encoding UTF8)
if ($lines.Count -lt 3) { throw 'SHA256 manifest is incomplete' }
$seen = @{}
foreach ($line in $lines) {
    if ($line -cnotmatch '^([0-9a-f]{64})  (.+)$') { throw "Invalid SHA256 manifest entry: $line" }
    $expected = $Matches[1]
    $relative = $Matches[2]
    if ($relative.StartsWith('/') -or $relative -match '(^|/)\.\.(/|$)' -or $relative -match '^[a-zA-Z]:') { throw "Unsafe path: $relative" }
    if ($seen.ContainsKey($relative)) { throw "Duplicate manifest entry: $relative" }
    $seen[$relative] = $true
    $path = Join-Path $root ($relative.Replace('/','\'))
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing file: $relative" }
    $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -cne $expected) { throw "Checksum mismatch: $relative" }
}
$actualFiles = @(Get-ChildItem -LiteralPath $root -Recurse -File | Where-Object { $_.FullName -ne $manifest })
if ($actualFiles.Count -ne $seen.Count) { throw "Unexpected or missing files: manifest $($seen.Count), directory $($actualFiles.Count)" }
Write-Host "WIN1.7a VERIFY OK: $($seen.Count) files, SHA256 validated"
Write-Host 'This checks package integrity only. Next launch Inwestor.exe and verify dashboard/health.'
