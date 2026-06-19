@echo off
chcp 65001 >nul
title ERP Starter

echo [INFO] Launching ERP, please wait...

"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -ExecutionPolicy Bypass -File "%~dp0start-erp.ps1"

if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Failed to start ERP. Error code: %ERRORLEVEL%
    echo [TIPS] 1. Make sure PowerShell is installed.
    echo        2. Right-click and run as administrator if needed.
    echo        3. Or run .\start-erp.ps1 directly in PowerShell.
    pause
    exit /b %ERRORLEVEL%
)
