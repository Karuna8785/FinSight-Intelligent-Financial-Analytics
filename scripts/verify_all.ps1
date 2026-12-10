<#
.SYNOPSIS
    Run full FinSight local verification suite (backend pytest, frontend tests, Vite build, LOC report).
#>
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Write-Host "=== Running FinSight Backend Tests ===" -ForegroundColor Cyan
Push-Location (Join-Path $repoRoot "backend")
python -m pytest -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Pop-Location

Write-Host "`n=== Running FinSight Frontend Tests & Build ===" -ForegroundColor Cyan
Push-Location (Join-Path $repoRoot "frontend")
npm.cmd test
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
npm.cmd run build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Pop-Location

Write-Host "`n=== Repository LOC Summary ===" -ForegroundColor Cyan
Push-Location $repoRoot
python scripts/loc_counter.py
Pop-Location
