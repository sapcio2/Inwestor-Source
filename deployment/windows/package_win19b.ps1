# WIN1.9b: package two independent releases from one verified Windows onedir build.
param([switch]$StandardOnly, [switch]$USBOnly)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:OS -ne 'Windows_NT') { throw 'Windows only' }
if ($StandardOnly -and $USBOnly) { throw 'Select at most one mode' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$build = Join-Path $root 'dist\Inwestor'
$exe = Join-Path $build 'Inwestor.exe'
$frontend = Join-Path $build '_internal\app\frontend\index.html'
foreach ($f in @($exe,$frontend)) {
    if (-not (Test-Path -LiteralPath $f -PathType Leaf)) { throw "Missing build file: $f" }
}
$all = @(Get-ChildItem -LiteralPath $build -Recurse -Force)
$links = @($all | Where-Object { ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 })
if ($links.Count -gt 0) { throw "Reparse point in build: $($links[0].FullName)" }
$files = @($all | Where-Object { -not $_.PSIsContainer })
if ($files.Count -lt 3) { throw 'Incomplete onedir build' }
foreach ($f in $files) {
    $rel = $f.FullName.Substring($build.Length).TrimStart('\')
    $parts = $rel -split '[\\/]'
    $name = $f.Name.ToLowerInvariant()
    if ($parts | Where-Object { $_ -in @('.venv','.git','__pycache__','xtb','user_data','Data') }) { throw "Private folder: $rel" }
    if ($name -in @('.env','id_rsa','id_ed25519','portable.mode') -or $name -like '.env.*' -or $name -match '\.(db|sqlite|sqlite3|pfx|p12|key)$') { throw "Private or unexpected file: $rel" }
}
$modes = @('Standard','USB')
if ($StandardOnly) { $modes = @('Standard') }
if ($USBOnly) { $modes = @('USB') }
# Preflight every output before writing anything; never overwrite previous releases.
foreach ($mode in $modes) {
    $out = Join-Path $root ("dist\Inwestor_5_Windows_{0}_WIN10_x64.zip" -f $mode)
    if (Test-Path -LiteralPath $out) { throw "Output already exists: $out" }
}
foreach ($mode in $modes) {
    $out = Join-Path $root ("dist\Inwestor_5_Windows_{0}_WIN10_x64.zip" -f $mode)
    $stageRoot = Join-Path ([IO.Path]::GetTempPath()) ('inwestor_win19b_' + [guid]::NewGuid().ToString('N'))
    $stage = Join-Path $stageRoot ("Inwestor_5_Windows_{0}" -f $mode)
    try {
        New-Item -ItemType Directory -Path $stage -Force | Out-Null
        foreach ($child in @(Get-ChildItem -LiteralPath $build -Force)) {
            Copy-Item -LiteralPath $child.FullName -Destination $stage -Recurse -Force -ErrorAction Stop
        }
        if ($mode -eq 'USB') {
            # Only the USB archive gets the mode marker. Data is created by the app on first run.
            [IO.File]::WriteAllBytes((Join-Path $stage 'portable.mode'), [byte[]]@())
        }
        $readme = if ($mode -eq 'USB') { @'
INWESTOR 5.0 - WINDOWS USB PORTABLE (Windows 10/11 x64)
1. Extract the ENTIRE folder onto a writable USB drive or other location.
2. Double-click Inwestor.exe INSIDE the extracted folder; do not run from ZIP.
3. Keep portable.mode next to Inwestor.exe; deleting it changes data location.
4. Your new data is saved inside Data/ beside the EXE, on the same drive.
5. Close Inwestor before unplugging the USB drive (SQLite WAL may be in use).
6. First launch may ask you to create an administrator account.
7. Opens http://127.0.0.1:8000 ; ensure the port is free.
8. No Python installation is required.
This release contains NO private portfolio, XTB reports, credentials or existing DB.
'@ } else { @'
INWESTOR 5.0 - WINDOWS STANDARD (Windows 10/11 x64)
1. Extract the ENTIRE folder to a writable location.
2. Double-click Inwestor.exe INSIDE the extracted folder; do not run from ZIP.
3. Your data is saved under %LOCALAPPDATA%\Inwestor, NOT in this folder.
4. Do NOT add portable.mode unless intentionally switching data mode.
5. First launch may ask you to create an administrator account.
6. Opens http://127.0.0.1:8000 ; ensure the port is free.
7. No Python installation is required.
This release contains NO private portfolio, XTB reports, credentials or existing DB.
'@ }
        [IO.File]::WriteAllText((Join-Path $stage 'README_WINDOWS.txt'), $readme, (New-Object System.Text.UTF8Encoding($false)))
        $lines = New-Object 'System.Collections.Generic.List[string]'
        foreach ($f in @(Get-ChildItem -LiteralPath $stage -Recurse -File | Sort-Object FullName)) {
            $rel = $f.FullName.Substring($stage.Length).TrimStart('\').Replace('\','/')
            $sha = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
            $lines.Add("$sha  $rel")
        }
        [IO.File]::WriteAllLines((Join-Path $stage 'SHA256SUMS.txt'), [string[]]$lines.ToArray(), (New-Object System.Text.UTF8Encoding($false)))
        [IO.Compression.ZipFile]::CreateFromDirectory($stageRoot, $out, [IO.Compression.CompressionLevel]::Optimal, $false)
        $zip = [IO.Compression.ZipFile]::OpenRead($out)
        try {
            $names = @($zip.Entries | ForEach-Object { $_.FullName.Replace('\','/') })
            $prefix = "Inwestor_5_Windows_$mode/"
            foreach ($required in @('Inwestor.exe','_internal/app/frontend/index.html','SHA256SUMS.txt','README_WINDOWS.txt')) {
                if (($prefix + $required) -notin $names) { throw "Archive missing: $required" }
            }
            $hasMarker = (($prefix + 'portable.mode') -in $names)
            if ($hasMarker -ne ($mode -eq 'USB')) { throw "Incorrect portable.mode state: $mode" }
            if (@($names | Where-Object { $_ -match '/Data/' -or $_ -match '\.(db|sqlite|sqlite3)$' }).Count -gt 0) { throw 'Archive contains user data' }
            Write-Host "WIN1.9b $mode OK: $out"
            Write-Host "Entries: $($zip.Entries.Count)"
            Write-Host "SHA256 ZIP: $((Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash)"
        } finally { $zip.Dispose() }
    } catch {
        if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Force }
        throw
    } finally {
        if (Test-Path -LiteralPath $stageRoot) { Remove-Item -LiteralPath $stageRoot -Recurse -Force }
    }
}
Write-Host 'WIN1.9b packages created. Verify extracted archives before publishing.'
