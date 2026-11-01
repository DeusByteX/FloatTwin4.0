# FloatTwin 4.0 - Environment Setup Script for Windows PowerShell
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  FloatTwin 4.0: Environment Installation & Initialization" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Virtual Environment
if (-not (Test-Path ".venv")) {
    Write-Host "[1/3] Creating Python virtual environment at .venv..." -ForegroundColor Yellow
    python -m venv .venv
} else {
    Write-Host "[1/3] Existing virtual environment found at .venv." -ForegroundColor Green
}

# 2. Package Installation
Write-Host "[2/3] Installing pinned requirements..." -ForegroundColor Yellow
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. Environment configuration verification
if (-not (Test-Path ".env")) {
    Write-Host "[3/3] Generating .env from .env.example..." -ForegroundColor Yellow
    Copy-Item .env.example .env
} else {
    Write-Host "[3/3] Configuration .env exists." -ForegroundColor Green
}

Write-Host "`nSetup successfully completed! Run .\scripts\test.ps1 to verify." -ForegroundColor Green
