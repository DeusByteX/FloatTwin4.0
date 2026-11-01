# FloatTwin 4.0 - Application Launcher Script for Windows PowerShell
param (
    [string]$Scenario = "exp01_normal_sunny",
    [double]$Duration = 1.0,
    [switch]$Docker
)

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  FloatTwin 4.0: Starting Platform Subsystems            " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

if ($Docker) {
    if (Get-Command docker -ErrorAction SilentlyContinue) {
        Write-Host "Starting Docker Compose services (Mosquitto, InfluxDB, Grafana, Node-RED)..." -ForegroundColor Yellow
        docker-compose up -d
    } else {
        Write-Host "Docker is not detected on PATH. Launching in standalone native Python mode." -ForegroundColor Yellow
    }
}

Write-Host "Launching FloatTwin 4.0 Core Engine (Scenario: $Scenario, Duration: ${Duration}h)..." -ForegroundColor Green
.\.venv\Scripts\python.exe main.py --scenario $Scenario --duration $Duration
