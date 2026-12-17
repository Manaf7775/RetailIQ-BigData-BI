# Copy the two raw Bronze files into data\bronze (they are not duplicated in the archives).
# Usage: .\restore_bronze.ps1 -From "C:\path\to\RetailIQ_Codex_Handoff_Claude\RetailIQ\data\bronze"
param([Parameter(Mandatory = $true)][string]$From)
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$files = @(
  @{ rel = "retail\online_retail_II.zip"; sha = "572E36277C2390FBFDE10664750731E0A86F55E33470D91919085F0408E67BFB" },
  @{ rel = "ecb\gbp_eur_daily.csv";       sha = "0ECA73EC0904292B53B71561208ED0DD1039B37EAB45D4CD517BAA3A91767FC1" }
)
foreach ($f in $files) {
  $src = Join-Path $From $f.rel
  $dst = Join-Path ".\data\bronze" $f.rel
  if (-not (Test-Path $src)) { throw "Not found: $src" }
  New-Item -ItemType Directory -Force -Path (Split-Path $dst) | Out-Null
  Copy-Item $src $dst -Force
  $h = (Get-FileHash $dst -Algorithm SHA256).Hash
  if ($h -ne $f.sha) { throw "Hash mismatch for $($f.rel): $h" }
  Write-Host "OK  $($f.rel)  $h"
}
