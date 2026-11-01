# FloatTwin 4.0 - Installation and Setup Guide

## 1. Prerequisites
- **Operating System**: Windows 10/11, macOS, or Linux.
- **Python**: Version 3.11+
- **Git**: Version 2.40+
- **Optional**: Docker & Docker Compose (for Mosquitto, InfluxDB, Grafana, Node-RED).

---

## 2. Windows Installation Steps

### Step 1: Clone or Navigate to the Repository
```powershell
cd "c:\Users\adity\Desktop\New folder (2)"
```

### Step 2: Automated Environment Setup
Run the setup script:
```powershell
.\scripts\setup.ps1
```
Or execute manual commands:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### Step 3: Run Automated Test Verification
```powershell
.\scripts\test.ps1
```

---

## 3. Running with Docker Compose (Optional)
If Docker Desktop is installed:
```powershell
docker-compose up -d
```
Service Endpoints:
- **Eclipse Mosquitto**: `localhost:1883`
- **Node-RED**: `http://localhost:1880`
- **InfluxDB UI**: `http://localhost:8086` (Username: `admin`, Password: `floattwin_password_2026`)
- **Grafana**: `http://localhost:3000` (Username: `admin`, Password: `admin`)
