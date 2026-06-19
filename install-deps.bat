@echo off
chcp 65001 >nul
title ERP Dependency Installer

cd /d "%~dp0"

if not exist "backend\requirements.txt" (
    echo [ERROR] backend\requirements.txt not found.
    echo [TIPS] Please make sure this script is in the project root directory.
    pause
    exit /b 1
)

echo ============================================
echo    ERP Dependency Installer
echo ============================================
echo.

echo [INFO] Installing backend dependencies...
pip install -r backend\requirements.txt

if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Dependency installation failed. Common cause: insufficient permission.
    echo [TIPS] 1. Run this script as administrator.
    echo        2. Or run: pip install --user -r backend\requirements.txt
    pause
    exit /b 1
)

echo.
echo [SUCCESS] Dependencies installed successfully!
echo [TIPS] Now you can run start-erp.bat to launch the system.
pause
