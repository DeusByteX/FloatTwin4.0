# FloatTwin 4.0 - End-to-End Demonstration Script for Windows PowerShell
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  FloatTwin 4.0: Autonomous End-to-End Live Demonstration " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

Write-Host "`n[Stage 1/3] Executing Regression Test Suite..." -ForegroundColor Yellow
.\.venv\Scripts\python.exe -m pytest tests/unit/ tests/end_to_end/ -q
if ($LASTEXITCODE -ne 0) {
    Write-Host "Tests failed! Aborting demo." -ForegroundColor Red
    exit 1
}
Write-Host "Test Suite: PASS." -ForegroundColor Green

Write-Host "`n[Stage 2/3] Running Normal Baseline Simulation (0.5 hour)..." -ForegroundColor Yellow
.\.venv\Scripts\python.exe main.py --scenario exp01_normal_sunny --duration 0.5 --no-mqtt

Write-Host "`n[Stage 3/3] Running Panel Degradation Fault Injection & Diagnostic Triage..." -ForegroundColor Yellow
.\.venv\Scripts\python.exe main.py --scenario exp06_panel_degradation --duration 0.5 --no-mqtt

Write-Host "`n==========================================================" -ForegroundColor Cyan
Write-Host "  Demo complete! Live data persisted in database.         " -ForegroundColor Green
Write-Host "  Launch Grafana dashboards at http://localhost:3000      " -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Cyan
