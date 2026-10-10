# WIN1.9c: Verify both release archives on Windows before publishing.
param([string]$ReleaseDirectory = '', [switch]$StandardOnly, [switch]$USBOnly)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:OS -ne 'Windows_NT') { throw 'WIN1.9c verifier runs on Windows only' }
if ($StandardOnly -and $USBOnly) { throw 'Choose at most one mode' }
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if (-not $ReleaseDirectory) { $ReleaseDirectory = Join-Path $root 'dist' }
$modes = @('Standard','USB')
if ($StandardOnly) { $modes = @('Standard') }
if ($USBOnly) { $modes = @('USB') }
foreach ($mode in $modes) {
    $archive = Join-Path $ReleaseDirectory ("Inwestor_5_Windows_{0}_WIN10_x64.zip" -f $mode)
    if (-not (Test-Path -LiteralPath $archive -PathType Leaf)) { throw "Missing archive: $archive" }
    $zip = [IO.Compression.ZipFile]::OpenRead($archive)
    try {
        $prefix = "Inwestor_5_Windows_$mode/"
        $entries = @($zip.Entries | Where-Object { -not $_.FullName.EndsWith('/') })
        if ($entries.Count -lt 4) { throw "Archive incomplete: $archive" }
        $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
        $byName = @{}
        foreach ($entry in $entries) {
            $name = $entry.FullName.Replace('\','/')
            if (-not $name.StartsWith($prefix, [StringComparison]::Ordinal)) { throw "Unexpected archive root: $name" }
            $relative = $name.Substring($prefix.Length)
            if (-not $relative -or $relative.StartsWith('/') -or $relative -match '(^|/)\.\.(/|$)' -or $relative -match '(^|/)\.(/|$)' -or $relative.Contains(':')) { throw "Unsafe path: $name" }
            if (-not $seen.Add($relative)) { throw "Duplicate archive path: $name" }
            $parts = @($relative -split '/')
            $leaf = $parts[-1].ToLowerInvariant()
            if (@($parts | Where-Object { $_ -in @('.venv','.git','__pycache__','xtb','user_data','Data') }).Count -gt 0) { throw "Private directory: $name" }
            if ($leaf -in @('.env','id_rsa','id_ed25519') -or $leaf -like '.env.*' -or $leaf -match '\.(db|sqlite|sqlite3|pfx|p12|key)$') { throw "Private file: $name" }
            $byName[$relative] = $entry
        }
        foreach ($required in @('Inwestor.exe','_internal/app/frontend/index.html','README_WINDOWS.txt','SHA256SUMS.txt')) {
            if (-not $byName.ContainsKey($required)) { throw "Missing required file: $required" }
        }
        $hasMarker = $byName.ContainsKey('portable.mode')
        if ($hasMarker -ne ($mode -eq 'USB')) { throw "Invalid portable.mode for $mode" }
        if ($hasMarker -and $byName['portable.mode'].Length -ne 0) { throw 'portable.mode must be empty' }
        $reader = New-Object IO.StreamReader($byName['SHA256SUMS.txt'].Open(), [Text.Encoding]::UTF8)
        try { $manifest = $reader.ReadToEnd() } finally { $reader.Dispose() }
        $expected = @{}
        foreach ($line in ($manifest -split "`r?`n")) {
            if (-not $line) { continue }
            if ($line -notmatch '^([0-9a-fA-F]{64})  (.+)$') { throw "Invalid manifest line: $line" }
            $hash = $Matches[1].ToLowerInvariant()
            $path = $Matches[2]
            if ($expected.ContainsKey($path)) { throw "Duplicate manifest entry: $path" }
            $expected[$path] = $hash
        }
        if ($expected.Count -ne ($entries.Count - 1)) { throw 'Manifest file count mismatch' }
        $sha256 = [Security.Cryptography.SHA256]::Create()
        try {
            foreach ($entry in $entries) {
                $relative = $entry.FullName.Replace('\','/').Substring($prefix.Length)
                if ($relative -eq 'SHA256SUMS.txt') { continue }
                if (-not $expected.ContainsKey($relative)) { throw "Missing manifest hash: $relative" }
                $stream = $entry.Open()
                try { $actual = ([BitConverter]::ToString($sha256.ComputeHash($stream))).Replace('-','').ToLowerInvariant() }
                finally { $stream.Dispose() }
                if ($actual -ne $expected[$relative]) { throw "SHA256 mismatch: $relative" }
            }
        } finally { $sha256.Dispose() }
        Write-Host "WIN1.9c $mode VERIFIED: $($entries.Count) files; SHA256 OK"
        Write-Host "ZIP SHA256: $((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash)"
    } finally { $zip.Dispose() }
}
Write-Host 'WIN1.9c RELEASE VERIFICATION OK'
