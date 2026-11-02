@echo off
setlocal
title FloatTwin 4.0 - Floating Solar Digital Twin
cd /d "%~dp0"

echo ===============================================================================
echo            FLOATTWIN 4.0 - 3D CYBER-PHYSICAL DIGITAL TWIN
echo       100 kWp Floating Solar PV Farm Monitoring & AI Diagnostic Platform
echo ===============================================================================
echo.

rem Check if server is already running on port 8000
netstat -ano | findstr /R /C:":8000 .*LISTENING" >nul
if %ERRORLEVEL% equ 0 (
    echo [INFO] FloatTwin 4.0 server is already running on port 8000.
    echo [INFO] Opening web dashboard in default browser...
    start "" "http://127.0.0.1:8000"
    timeout /t 2 >nul
    exit /b 0
)

echo [INFO] Starting FloatTwin 4.0 server...
echo [INFO] Python Virtual Environment: .venv
echo.

rem Schedule browser launch 3 seconds after server starts
start /b "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8000"

rem Launch Uvicorn Server
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m uvicorn digital_twin.api:app --host 127.0.0.1 --port 8000
) else (
    python -m uvicorn digital_twin.api:app --host 127.0.0.1 --port 8000
)

pause
