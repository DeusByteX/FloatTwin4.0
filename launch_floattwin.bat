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

"%PYTHON_EXE%" app_desktop.py
