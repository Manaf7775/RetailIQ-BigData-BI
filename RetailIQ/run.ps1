# RetailIQ: one-command build for Windows PowerShell (run from the RetailIQ folder).
#   .\run.ps1              build offline from the supplied Bronze files, then run the tests
#   .\run.ps1 -Clean       delete derived outputs first (Bronze is never touched)
#   .\run.ps1 -SkipTests   build only
# If scripts are blocked:  powershell -ExecutionPolicy Bypass -File .\run.ps1
param([switch]$Clean, [switch]$SkipTests)
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "Creating project-local environment .venv ..."
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) { py -3.12 -m venv .venv; if ($LASTEXITCODE -ne 0) { py -3 -m venv .venv } }
    else { python -m venv .venv }
    if (-not (Test-Path $py)) { throw "Could not create .venv. Install Python 3.12 or 3.13 from python.org and retry." }
    & $py -m pip install --upgrade pip
    & $py -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed (see messages above)." }
}

$pipeArgs = @()
if ($Clean) { $pipeArgs += "--clean" }
& $py run_pipeline.py @pipeArgs
if ($LASTEXITCODE -ne 0) { throw "Pipeline failed with exit code $LASTEXITCODE. Previous outputs were kept." }

if (-not $SkipTests) {
    & $py -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Tests failed." }
}
Write-Host ""
Write-Host "Done. Open the dashboard with:  Start-Process .\dashboard\RetailIQ_Dashboard.html"
