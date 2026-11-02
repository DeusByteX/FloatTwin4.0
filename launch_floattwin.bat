@echo off
setlocal
title FloatTwin 4.0 - Floating Solar Digital Twin Desktop Software
cd /d "%~dp0"

echo ===============================================================================
echo            FLOATTWIN 4.0 - 3D CYBER-PHYSICAL DIGITAL TWIN SOFTWARE
echo       100 kWp Floating Solar PV Farm Monitoring & AI Diagnostic Platform
echo ===============================================================================
echo.

rem Check if python environment exists
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=.venv\Scripts\python.exe"
) else (
    set "PYTHON_EXE=python"
)

rem Check if server is already running on port 8000
netstat -ano | findstr /R /C:":8000 .*LISTENING" >nul
if %ERRORLEVEL% equ 0 (
    echo [INFO] FloatTwin 4.0 backend is already running on port 8000.
    echo [INFO] Launching Desktop Software Application Window...
    "%PYTHON_EXE%" -c "import webview; webview.create_window('FloatTwin 4.0 - 3D Cyber-Physical Digital Twin', 'http://127.0.0.1:8000', width=1440, height=900, min_size=(1024,680)); webview.start()"
    exit /b 0
)

echo [INFO] Starting FloatTwin 4.0 Standalone Desktop Application...
echo [INFO] Web URL: http://127.0.0.1:8000
echo.

"%PYTHON_EXE%" app_desktop.py

