# WIN1.7a: package an existing PyInstaller onedir build on Windows 10/11.
# Never packages project sources, virtual environments or LOCALAPPDATA user data.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:OS -ne 'Windows_NT') { throw 'Windows only' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$build = Join-Path $root 'dist\Inwestor'
$exe = Join-Path $build 'Inwestor.exe'
$frontend = Join-Path $build '_internal\app\frontend\index.html'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw "Missing EXE: $exe. Run build_windows.ps1 on Windows first." }
if (-not (Test-Path -LiteralPath $frontend -PathType Leaf)) { throw "Missing bundled frontend: $frontend" }
$files = @(Get-ChildItem -LiteralPath $build -File -Recurse -Force)
if ($files.Count -eq 0) { throw 'Empty Windows build' }
# Reject reparse points (including symlinks) rather than following external paths.
$links = @(Get-ChildItem -LiteralPath $build -Recurse -Force | Where-Object { ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 })
if ($links.Count -gt 0) { throw "Reparse point in build; review before packaging: $($links[0].FullName)" }
foreach ($file in $files) {
    $relative = $file.FullName.Substring($build.Length).TrimStart('\')
    $parts = $relative -split '[\\/]'
    $name = $file.Name.ToLowerInvariant()
    if ($parts | Where-Object { $_ -in @('.venv','.git','__pycache__','xtb','user_data') }) {
        throw "Private/development directory in build: $relative"
    }
    if ($name -in @('.env','id_rsa','id_ed25519') -or $name -like '.env.*' -or $name -match '\.(db|sqlite|sqlite3|pfx|p12|key)$') {
        throw "Potential private file in build: $relative"
    }
}
$out = Join-Path $root 'dist\Inwestor_5_Portable_WIN10_x64.zip'
if (Test-Path -LiteralPath $out) { throw "Output exists: $out. Move or rename it before repackaging; no overwrite." }
$stageRoot = Join-Path ([IO.Path]::GetTempPath()) ('inwestor_win17a_' + [guid]::NewGuid().ToString('N'))
$stage = Join-Path $stageRoot 'Inwestor_5_Portable'
try {
    New-Item -ItemType Directory -Path $stage -Force | Out-Null
    foreach ($child in @(Get-ChildItem -LiteralPath $build -Force)) {
        Copy-Item -LiteralPath $child.FullName -Destination $stage -Recurse -Force -ErrorAction Stop
    }
    $readme = @'
INWESTOR 5.0 PORTABLE - WINDOWS 10/11 x64

1. Extract the ENTIRE Inwestor_5_Portable folder from the ZIP.
2. Double-click Inwestor.exe. Do not run the EXE directly from inside the ZIP.
3. The application opens http://127.0.0.1:8000 in your browser.
4. Keep the application running while using the dashboard; close it when finished.
5. User accounts and SQLite data are stored separately under LOCALAPPDATA\Inwestor.
6. Python installation and project source folder are not required to launch the packaged EXE.
7. If port 8000 is already in use, close the other application before starting Inwestor.
8. First start may create a fresh database and ask to configure an administrator.

This ZIP does NOT contain your Debian portfolio, XTB data or Windows user database.
For migration, use a separate, deliberate data migration workflow.
'@
    [IO.File]::WriteAllText((Join-Path $stage 'README_PORTABLE.txt'), $readme, (New-Object System.Text.UTF8Encoding($false)))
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
        # Normalize ZIP entry separators for Windows PowerShell 5.1 before validation.
        $names = @($zip.Entries | ForEach-Object { $_.FullName.Replace('\','/') })
        if ('Inwestor_5_Portable/Inwestor.exe' -notin $names) { throw 'Archive missing EXE' }
        if ('Inwestor_5_Portable/_internal/app/frontend/index.html' -notin $names) { throw 'Archive missing frontend' }
        if ('Inwestor_5_Portable/SHA256SUMS.txt' -notin $names) { throw 'Archive missing SHA256 manifest' }
        Write-Host "WIN1.7a PACKAGE OK: $out"
        Write-Host "Entries: $($zip.Entries.Count)"
        Write-Host "SHA256 ZIP: $((Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash)"
        Write-Host 'NEXT: extract to a NEW directory on Windows and run verify_win17a.ps1 there.'
    } finally { $zip.Dispose() }
} catch {
    if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Force }
    throw
} finally {
    if (Test-Path -LiteralPath $stageRoot) { Remove-Item -LiteralPath $stageRoot -Recurse -Force }
}
