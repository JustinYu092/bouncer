# Run the Firecrawl benchmark on Windows.
#
#   powershell -ExecutionPolicy Bypass -File scripts\run_benchmark.ps1 -Limit 20
#   powershell -ExecutionPolicy Bypass -File scripts\run_benchmark.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\run_benchmark.ps1 -Urls benchmarks\urls\crux-batch2.txt
#
# Sets up a virtual environment the first time, reads your Firecrawl API key from
# the clipboard (never printed or saved), scrapes the sampled URLs and writes the
# results to runs\<timestamp>\ (summary.txt is the part to share).

param(
    [int]$Limit = 0,
    [string]$Urls = "benchmarks\urls\crux-sample.txt"
)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (Get-Command py -ErrorAction SilentlyContinue) { $py = "py" }
elseif (Get-Command python -ErrorAction SilentlyContinue) { $py = "python" }
else {
    Write-Host "Python was not found. Install Python 3.10+ from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run this again."
    exit 1
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Setting up (first run only)..."
    & $py -m venv .venv
}
$venvPy = ".venv\Scripts\python.exe"
& $venvPy -m pip install -q --disable-pip-version-check -e .

if (-not $env:FIRECRAWL_API_KEY) {
    # Read the key from the clipboard: typing or pasting into a prompt can garble it
    # when a Korean/Japanese/Chinese input method is on.
    Read-Host "Copy your Firecrawl API key (fc-...) from the dashboard, then press Enter here" | Out-Null
    $env:FIRECRAWL_API_KEY = ((Get-Clipboard -Raw) -as [string]).Trim()
}
if ($env:FIRECRAWL_API_KEY -notmatch '^fc-[A-Za-z0-9_-]+$') {
    Write-Host "The clipboard doesn't hold a Firecrawl key (it should look like fc-abc123...). Copy it again and rerun."
    $env:FIRECRAWL_API_KEY = $null
    exit 1
}
Write-Host "Key found (fc-***). Starting..."

$runArgs = @("benchmarks\run_urls.py", $Urls)
if ($Limit -gt 0) { $runArgs += @("--limit", $Limit) }
else {
    # Full runs take about an hour on the free plan; rerunning picks up where it stopped.
    $name = [IO.Path]::GetFileNameWithoutExtension($Urls)
    $outDir = if ($name -eq "crux-sample") { "runs\full" } else { "runs\$name" }
    $runArgs += @("--out", $outDir, "--resume")
}
$env:PYTHONIOENCODING = "utf-8"
& $venvPy @runArgs
Write-Host ""
Write-Host "Done. Share the summary.txt from the newest folder under runs\ (not the raw\ folder)."
