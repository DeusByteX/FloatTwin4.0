# FloatTwin 4.0 — Docker Compose Deployment & Infrastructure Guide

## 1. Architecture Overview

FloatTwin 4.0 provides a single, unified multi-container stack orchestrated via **Docker Compose**. This stack bundles the entire Industry 4.0 cyber-physical digital twin runtime:

| Service Name | Container Image | Host Port | Internal Port | Primary Role |
| :--- | :--- | :--- | :--- | :--- |
| **`mosquitto`** | `eclipse-mosquitto:2.0` | `1883`, `9001` | `1883`, `9001` | High-throughput MQTT TCP & WebSocket broker |
| **`nodered`** | `nodered/node-red:latest` | `1880` | `1880` | Edge telemetry ingestion, validation & InfluxDB routing |
| **`influxdb`** | `influxdb:2.7-alpine` | `8086` | `8086` | High-performance industrial time-series database |
| **`grafana`** | `grafana/grafana:latest` | `3000` | `3000` | Real-time monitoring & analytical visualization dashboards |
| **`floattwin-engine`** | Local (`python:3.11-slim`)| `8000` | `8000` | FastAPI simulation engine, WebSocket feed & MQTT publisher |

---

## 2. Directory Structure & Persistent Volumes

Persistent Docker volumes and bind mounts ensure that simulation history, Grafana configurations, and database buckets survive container restarts.

```text
infrastructure/
├── mosquitto/
│   ├── mosquitto.conf           # Mosquitto broker configuration
│   ├── data/                    # Mosquitto persistence store
│   └── log/                     # Broker connection logs
├── influxdb/
│   ├── data/                    # InfluxDB engine data directory
│   └── config/                  # Engine configuration & auth tokens
└── grafana/
    ├── provisioning/            # Auto-provisioned YAML datasources & dashboards
    └── dashboards/              # 5 pre-built production JSON dashboards
```

### Docker Named Volumes
```yaml
volumes:
  mosquitto_data:
  mosquitto_log:
  nodered_data:
  influxdb_data:
  influxdb_config:
  grafana_data:
```

---

## 3. Environment Variable Configuration (`.env`)

Configure the environment variables using `.env` (derived from `.env.example`):

```bash
# ==============================================================================
# FloatTwin 4.0 Deployment Environment Variables
# ==============================================================================

# MQTT Broker (Eclipse Mosquitto)
MQTT_HOST=127.0.0.1
MQTT_PORT=1883
MQTT_WS_PORT=9001
MQTT_CLIENT_ID=floattwin_simulation_engine
MQTT_KEEPALIVE=60

# InfluxDB v2
INFLUXDB_HOST=127.0.0.1
INFLUXDB_PORT=8086
INFLUXDB_ORG=floattwin
INFLUXDB_BUCKET=floattwin_telemetry
INFLUXDB_TOKEN=floattwin-super-secret-admin-token-2026
INFLUXDB_RETENTION=30d

# Node-RED
NODERED_PORT=1880

# Grafana
GRAFANA_PORT=3000
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=admin

# Simulation API
SIMULATION_PORT=8000
SIMULATION_TICK_RATE_HZ=1.0
```

---

## 4. Multi-Container Orchestration (`docker-compose.yml`)

The production `docker-compose.yml` includes health checks and startup dependency ordering:

```yaml
version: '3.8'

services:
  mosquitto:
    image: eclipse-mosquitto:2.0
    container_name: floattwin_mosquitto
    restart: unless-stopped
    ports:
      - "${MQTT_PORT:-1883}:1883"
      - "${MQTT_WS_PORT:-9001}:9001"
    volumes:
      - ./infrastructure/mosquitto/mosquitto.conf:/mosquitto/config/mosquitto.conf:ro
      - mosquitto_data:/mosquitto/data
      - mosquitto_log:/mosquitto/log
    healthcheck:
      test: ["CMD", "mosquitto_sub", "-t", "$$SYS/#", "-C", "1", "-i", "healthcheck", "-W", "3"]
      interval: 10s
      timeout: 5s
      retries: 5

  influxdb:
    image: influxdb:2.7-alpine
    container_name: floattwin_influxdb
    restart: unless-stopped
    ports:
      - "${INFLUXDB_PORT:-8086}:8086"
    environment:
      - DOCKER_INFLUXDB_INIT_MODE=setup
      - DOCKER_INFLUXDB_INIT_USERNAME=${INFLUXDB_USER:-admin}
      - DOCKER_INFLUXDB_INIT_PASSWORD=${INFLUXDB_PASSWORD:-FloatTwinAdmin2026!}
      - DOCKER_INFLUXDB_INIT_ORG=${INFLUXDB_ORG:-floattwin}
      - DOCKER_INFLUXDB_INIT_BUCKET=${INFLUXDB_BUCKET:-floattwin_telemetry}
      - DOCKER_INFLUXDB_INIT_ADMIN_TOKEN=${INFLUXDB_TOKEN:-floattwin-super-secret-admin-token-2026}
      - DOCKER_INFLUXDB_INIT_RETENTION=${INFLUXDB_RETENTION:-30d}
    volumes:
      - influxdb_data:/var/lib/influxdb2
      - influxdb_config:/etc/influxdb2
    healthcheck:
      test: ["CMD", "influx", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  nodered:
    image: nodered/node-red:latest
    container_name: floattwin_nodered
    restart: unless-stopped
    ports:
      - "${NODERED_PORT:-1880}:1880"
    depends_on:
      mosquitto:
        condition: service_healthy
      influxdb:
        condition: service_healthy
    volumes:
      - nodered_data:/data
      - ./node_red/flows.json:/data/flows.json:ro
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:1880"]
      interval: 15s
      timeout: 5s
      retries: 3

  grafana:
    image: grafana/grafana:latest
    container_name: floattwin_grafana
    restart: unless-stopped
    ports:
      - "${GRAFANA_PORT:-3000}:3000"
    depends_on:
      influxdb:
        condition: service_healthy
    environment:
      - GF_SECURITY_ADMIN_USER=${GRAFANA_ADMIN_USER:-admin}
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_ADMIN_PASSWORD:-admin}
      - GF_USERS_ALLOW_SIGN_UP=false
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/provisioning:/etc/grafana/provisioning:ro
      - ./grafana/dashboards:/var/lib/grafana/dashboards:ro

  floattwin-backend:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: floattwin_backend
    restart: unless-stopped
    ports:
      - "${SIMULATION_PORT:-8000}:8000"
    depends_on:
      mosquitto:
        condition: service_healthy
      influxdb:
        condition: service_healthy
    environment:
      - MQTT_HOST=mosquitto
      - MQTT_PORT=1883
      - INFLUXDB_HOST=influxdb
      - INFLUXDB_PORT=8086
      - INFLUXDB_TOKEN=${INFLUXDB_TOKEN:-floattwin-super-secret-admin-token-2026}
```

---

## 5. Operations & CLI Commands

### 5.1 Starting the Complete Stack
```powershell
# Copy environment template if not present
if (-not (Test-Path .env)) { Copy-Item .env.example .env }

# Pull and launch containers in background
docker compose up -d

# Check live health status of containers
docker compose ps
```

### 5.2 Stopping and Cleaning Up
```powershell
# Gracefully stop containers without destroying volumes
docker compose stop

# Stop and remove containers (preserves database volumes)
docker compose down

# Stop and wipe volumes (full clean slate)
docker compose down -v
```

### 5.3 Viewing Real-Time Logs
```powershell
# Tail logs across all services
docker compose logs -f

# Tail specific container logs
docker compose logs -f mosquitto
docker compose logs -f nodered
docker compose logs -f floattwin-backend
```
