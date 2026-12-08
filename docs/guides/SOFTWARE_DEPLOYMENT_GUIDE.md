# FloatTwin 4.0 — Software Deployment & Operations Guide

## 1. System Requirements

### 1.1 Host Operating System
- **Windows 10/11** (Tested and verified natively).
- **Linux (Ubuntu 20.04+)** or **macOS (Monterey+)** supported via standard POSIX shells.

### 1.2 Runtime Prerequisites
- **Python**: Version 3.10 or 3.11 (Python 3.11 recommended).
- **Docker & Docker Compose**: Optional for the full industrial IoT stack (Mosquitto, Node-RED, InfluxDB, Grafana). The core application runs standalone using local fallback SQLite database and WebSocket streaming.
- **Web Browser**: Google Chrome, Mozilla Firefox, or Microsoft Edge with WebGL 2.0 support.

---

## 2. Quickstart Installation (Standalone Mode)

### Step 1: Clone and Enter the Project Directory
```powershell
cd "c:\Users\adity\Desktop\New folder (2)"
```

### Step 2: Create and Activate Python Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Required Dependencies
```powershell
pip install -r requirements.txt
```

### Step 4: Launch the FloatTwin 4.0 Server
```powershell
python -m uvicorn digital_twin.api:app --host 127.0.0.1 --port 8000 --reload
```

### Step 5: Access the Web Application
Open your browser and navigate to:
- **Interactive 3D Digital Twin**: `http://127.0.0.1:8000/` or `http://127.0.0.1:8000/dashboard`
- **Interactive OpenAPI / Swagger Documentation**: `http://127.0.0.1:8000/docs`

---

## 3. Industrial Docker Compose Deployment (Full IoT Stack)

To run the complete industrial architecture including Eclipse Mosquitto, Node-RED, InfluxDB, and Grafana:

```powershell
# 1. Start all infrastructure containers in the background
docker-compose -f docker/docker-compose.yml up -d

# 2. Verify container operational statuses
docker-compose -f docker/docker-compose.yml ps

# 3. Access industrial endpoints
#   Mosquitto MQTT:  localhost:1883 (TCP) / localhost:9001 (WebSockets)
#   Node-RED Flow:   http://localhost:1880
#   InfluxDB v2:     http://localhost:8086
#   Grafana SCADA:   http://localhost:3000 (admin / floattwin2026)
```

---

## 4. Verification & Health Check

Run the automated diagnostic endpoint to confirm that all subsystems are operational:

```powershell
curl http://127.0.0.1:8000/api/health
```

Expected JSON response:
```json
{
  "status": "UP",
  "simulation_status": "RUNNING",
  "twin_status": "ONLINE",
  "farm_id": "FLOAT_FARM_01",
  "installed_capacity_kw": 100.0,
  "total_modules": 200,
  "total_telemetry_points": 142
}
```

---

## 5. Running the Complete Automated Test Suite

Execute the full suite of **116 unit, integration, and cyber-physical end-to-end tests**:

```powershell
.\.venv\Scripts\pytest tests/ -v
```
