# Windows-only opt-in smoke test: starts built EXE, checks health and homepage, stops it.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:OS -ne 'Windows_NT') { throw 'Windows only' }
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$exe = Join-Path $root 'dist\Inwestor\Inwestor.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw "Missing: $exe" }
# Required on Windows PowerShell 5.1
Add-Type -AssemblyName System.Net.Http
$client = [System.Net.Http.HttpClient]::new()
$client.Timeout = [TimeSpan]::FromSeconds(2)
try {
    try {
        $r = $client.GetAsync('http://127.0.0.1:8000/api/v1/health').GetAwaiter().GetResult()
        if ($r.IsSuccessStatusCode) { throw 'Port 8000 already serves HTTP; close existing service first to avoid false positives.' }
    } catch {
        if ($_.Exception.Message -like '*Port 8000 already*') { throw }
    }
    Write-Host 'This test will launch Inwestor and may create data under LOCALAPPDATA\Inwestor.'
    $confirm = Read-Host 'Type TEST to continue'
    if ($confirm -cne 'TEST') { throw 'Cancelled by user' }
    $process = Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe) -PassThru
    try {
        $ready = $false
        for ($i = 0; $i -lt 60; $i++) {
            if ($process.HasExited) { throw "Inwestor exited early: $($process.ExitCode)" }
            try {
                $r = $client.GetAsync('http://127.0.0.1:8000/api/v1/health').GetAwaiter().GetResult()
                if ($r.IsSuccessStatusCode) {
                    $page = $client.GetAsync('http://127.0.0.1:8000/').GetAwaiter().GetResult()
                    if (-not $page.IsSuccessStatusCode) { throw 'Homepage failed' }
                    $html = $page.Content.ReadAsStringAsync().GetAwaiter().GetResult()
                    if ($html -notmatch '(?i)<html') { throw 'Homepage does not contain HTML' }
                    $ready = $true
                    break
                }
            } catch { }
            Start-Sleep -Seconds 1
        }
        if (-not $ready) { throw 'Health/homepage not ready within 60 seconds' }
        Write-Host 'WIN1.6 SMOKE OK: health 200 and HTML homepage'
    } finally {
        if (-not $process.HasExited) {
            Stop-Process -Id $process.Id -ErrorAction SilentlyContinue
            $process.WaitForExit(10000) | Out-Null
        }
    }
} finally {
    $client.Dispose()
}
