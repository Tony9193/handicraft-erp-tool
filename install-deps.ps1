# ERP Dependency Installer (PowerShell)
# Usage: Right-click -> Run with PowerShell, or run: .\install-deps.ps1

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$requirements = Join-Path $scriptDir "backend\requirements.txt"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "   ERP Dependency Installer" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path $requirements)) {
    Write-Host "[ERROR] backend\requirements.txt not found. Please make sure this script is in the project root directory." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "[INFO] Installing backend dependencies..." -ForegroundColor Yellow
try {
    & pip install -r "$requirements"
    if ($LASTEXITCODE -ne 0) { throw "pip install failed with exit code $LASTEXITCODE" }
} catch {
    Write-Host ""
    Write-Host "[ERROR] Dependency installation failed. Common cause: insufficient permission." -ForegroundColor Red
    Write-Host "[TIPS] 1. Run this script as administrator." -ForegroundColor Yellow
    Write-Host "       2. Or run: pip install --user -r backend\requirements.txt" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "[SUCCESS] Dependencies installed successfully!" -ForegroundColor Green
Write-Host "[TIPS] Now you can run .\start-erp.ps1 to launch the system." -ForegroundColor Green
Read-Host "Press Enter to close this window"
