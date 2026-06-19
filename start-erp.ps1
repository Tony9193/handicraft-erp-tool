# ERP One-Click Starter (PowerShell)
# Usage: Right-click -> Run with PowerShell, or run: .\start-erp.ps1
# Backend port can be overridden via env var PORT, default 8848

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $scriptDir "backend"
$frontendDir = Join-Path $scriptDir "crafter-erp-ui"

$apiPort = if ($env:PORT) { $env:PORT } else { "8848" }
$frontendPort = if ($env:FRONTEND_PORT) { $env:FRONTEND_PORT } else { "8849" }

& python --version | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Python not found. Please install Python and add it to PATH." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "   ERP One-Click Starter" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "[1/3] Starting backend service (FastAPI)..." -ForegroundColor Yellow
Write-Host "      URL: http://localhost:$apiPort" -ForegroundColor Gray
Start-Process cmd -ArgumentList "/k", "cd /d `"$backendDir`" && set PORT=$apiPort && python -m crafter_erp.api.main"

Write-Host ""
Write-Host "[2/3] Starting frontend page (HTTP Server)..." -ForegroundColor Yellow
Write-Host "      URL: http://localhost:$frontendPort/crafter-erp-ui.html" -ForegroundColor Gray
Start-Sleep -Seconds 3
Start-Process cmd -ArgumentList "/k", "cd /d `"$frontendDir`" && python -m http.server $frontendPort"

Write-Host ""
Write-Host "[3/3] Opening browser..." -ForegroundColor Yellow
$frontendUrl = "http://localhost:$frontendPort/crafter-erp-ui.html"
Start-Sleep -Seconds 2
Start-Process $frontendUrl

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "   Started successfully!" -ForegroundColor Green
Write-Host "   Backend API: http://localhost:$apiPort" -ForegroundColor Green
Write-Host "   Frontend:    $frontendUrl" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "Closing this window will NOT stop services." -ForegroundColor Gray
Write-Host "Please close the two command windows manually." -ForegroundColor Gray
Read-Host "Press Enter to close this window"
