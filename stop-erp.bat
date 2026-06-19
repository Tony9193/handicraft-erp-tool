@echo off
chcp 65001 >nul
title ERP Stopper

echo [INFO] Stopping ERP services...

"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -ExecutionPolicy Bypass -File "%~dp0stop-erp.ps1"

if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Failed to stop ERP. Error code: %ERRORLEVEL%
    pause
    exit /b %ERRORLEVEL%
)
