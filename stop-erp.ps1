# ERP One-Click Stopper (PowerShell)
# Usage: Right-click -> Run with PowerShell, or run: .\stop-erp.ps1

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "   ERP One-Click Stopper" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

$ports = @(8848, 8849)
$stopped = 0

foreach ($port in $ports) {
    $connection = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($connection) {
        $pidValues = $connection | Select-Object -ExpandProperty OwningProcess -Unique
        foreach ($pidValue in $pidValues) {
            if ($pidValue -eq 0) {
                Write-Host "[WARN] Port $port owner PID is 0, skipped." -ForegroundColor DarkYellow
                continue
            }
            $process = Get-Process -Id $pidValue -ErrorAction SilentlyContinue
            if ($process) {
                Write-Host "[INFO] Port $port used by $($process.ProcessName) (PID: $($process.Id)), stopping..." -ForegroundColor Yellow
                Stop-Process -Id $process.Id -Force
                $stopped++
            }
        }
    }
}

Get-Process -Name python -ErrorAction SilentlyContinue | ForEach-Object {
    try {
        $cmdLine = (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine
        if ($cmdLine -match "crafter_erp\.api\.main|http\.server" -or $cmdLine -match "uvicorn") {
            Write-Host "[INFO] Stopping ERP related Python process (PID: $($_.Id))" -ForegroundColor Yellow
            Stop-Process -Id $_.Id -Force
            $stopped++
        }
    } catch {}
}

if ($stopped -eq 0) {
    Write-Host "[INFO] No running services found." -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "============================================" -ForegroundColor Green
    Write-Host "   Stopped $stopped service process(es)" -ForegroundColor Green
    Write-Host "============================================" -ForegroundColor Green
}

Write-Host ""
Read-Host "Press Enter to close this window"
