# FloatTwin 4.0 - Service Teardown Script for Windows PowerShell
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  FloatTwin 4.0: Stopping Platform Services              " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

if (Get-Command docker -ErrorAction SilentlyContinue) {
    Write-Host "Shutting down Docker Compose containers..." -ForegroundColor Yellow
    docker-compose down
}

# Stop any lingering background Python simulator or uvicorn processes if desired
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*main.py*" } | Stop-Process -Force -ErrorAction SilentlyContinue

Write-Host "All FloatTwin services stopped successfully." -ForegroundColor Green
