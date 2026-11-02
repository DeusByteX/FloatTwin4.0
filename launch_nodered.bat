@echo off
setlocal
title FloatTwin 4.0 - Node-RED Industrial IoT Gateway
cd /d "%~dp0"

echo ===============================================================================
echo            FLOATTWIN 4.0 - NODE-RED INDUSTRIAL IOT SERVER
echo       MQTT Telemetry Ingestion, Dynamic Routing & Time-Series Pipeline
echo ===============================================================================
echo.

rem 1. Check if MQTT Broker is already running on port 1883
netstat -ano | findstr /R /C:":1883 .*LISTENING" >nul
if %ERRORLEVEL% neq 0 (
    echo [INFO] Starting FloatTwin Industrial MQTT Broker on port 1883...
    start "FloatTwin MQTT Broker (Port 1883)" /min node mqtt\broker.js
    timeout /t 2 /nobreak >nul
) else (
    echo [INFO] MQTT Broker is already active on port 1883.
)

rem 2. Check if Node-RED is already running on port 1880
netstat -ano | findstr /R /C:":1880 .*LISTENING" >nul
if %ERRORLEVEL% equ 0 (
    echo [INFO] Node-RED is already active on port 1880.
    echo [INFO] Opening Node-RED Dashboard in browser: http://127.0.0.1:1880
    start http://127.0.0.1:1880
    exit /b 0
)

echo [INFO] Starting Node-RED Server with FloatTwin 4.0 Project Flows...
echo [INFO] User Directory: %~dp0node_red
echo [INFO] Flows File:     %~dp0node_red\flows.json
echo [INFO] Web URL:        http://127.0.0.1:1880
echo.

rem Open browser after short delay
start /b "" cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:1880"

rem Launch Node-RED server
node "C:\Users\adity\AppData\Roaming\npm\node_modules\node-red\red.js" --userDir "%~dp0node_red" --port 1880
