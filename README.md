<div align="center">

# FloatTwin 4.0

**Cyber-Physical Digital Twin & IIoT SCADA Platform for Floating Solar PV Farms**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Three.js](https://img.shields.io/badge/3D%20Twin-Three.js%20WebGL-000000?logo=threedotjs&logoColor=white)](https://threejs.org/)
[![MQTT](https://img.shields.io/badge/IIoT-MQTT%20%7C%20Node--RED-8F0000?logo=nodered&logoColor=white)](https://nodered.org/)
[![RAMI 4.0](https://img.shields.io/badge/Architecture-RAMI%204.0-0284C7)](#-system-architecture)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B.svg)](LICENSE)

*An end-to-end Industry 4.0 Digital Twin integrating multi-physics FPV modeling, real-time 3D WebGL visualization, MQTT/Node-RED SCADA orchestration, autonomous drone thermography, and ML-driven predictive maintenance.*

</div>

---

## Visual Showcase

| Solar Noon Peak Generation | Dawn Golden-Hour Diurnal Cycle |
| :---: | :---: |
| ![FloatTwin 3D Digital Twin - Solar Noon](docs/assets/screenshots/rendered_clean_sun_noon.png) | ![FloatTwin 3D Digital Twin - Dawn](docs/assets/screenshots/rendered_clean_sun_dawn.png) |

---

## Key Capabilities

| Domain | Implemented Engineering Features |
| :--- | :--- |
| **Multi-Physics FPV Simulation** | 100 kWp floating array (`200 × 500 Wp` monocrystalline modules across 4 pontoon platforms), single-diode PV electrical model, NOCT evaporative water-cooling offset ($\Delta T \approx -5.2\,^\circ\text{C}$, $+13.4\%$ aggregate plant gain), and hydrodynamic wave heave/pitch/roll motion. |
| **Real-Time 3D Digital Twin** | Interactive Three.js WebGL scene featuring dynamic diurnal Sun & Moon celestial cycles, animated Gerstner-style reservoir water, instanced 200-panel thermal/fault status colors, 33 kV onshore substation, and an autonomous FLIR thermal inspection drone. |
| **IIoT & SCADA Middleware** | Local Mosquitto-compatible MQTT broker (`:1883`) streaming `floattwin/farm01/#` topics into Node-RED (`:1880/ui/`) for schema validation, InfluxDB line-protocol formatting, and bidirectional SCADA operator controls. |
| **Predictive Maintenance & AI** | Unsupervised `IsolationForest` anomaly detection, explainable rule-based decision engine, dust/soiling & hotspot fault injection scenarios, and automated maintenance dispatch recommendations. |
| **RAMI 4.0 Alignment** | Full vertical & lifecycle mapping across Asset, Integration, Communication, Information, Functional, and Business layers. See [`FloatTwin_Industry4.0_Project_Documentation.docx`](FloatTwin_Industry4.0_Project_Documentation.docx). |

---

## System Architecture

```mermaid
flowchart LR
    subgraph Physical["Physical Asset Simulation (Python)"]
        ENV["Environment & Diurnal Cycle"]
        PV["Single-Diode PV + NOCT Cooling"]
        INV["Inverter & MPPT Clipping"]
        ENV --> PV --> INV
    end

    subgraph Comm["IIoT Communication"]
        MQTT["MQTT Broker (:1883)<br/>floattwin/farm01/#"]
    end

    subgraph Edge["SCADA & Edge Orchestration"]
        NR["Node-RED (:1880)<br/>Validation & Line Protocol"]
        NRUI["Node-RED SCADA HMI<br/>(:1880/ui)"]
    end

    subgraph Core["Digital Twin & Analytics (:8000)"]
        API["FastAPI Backend & WebSockets"]
        TWIN["Stateful Twin Synchronizer"]
        ML["Decision Engine & IsolationForest"]
        DB["SQLite / InfluxDB Historian"]
        API <--> TWIN --> ML
        TWIN --> DB
    end

    subgraph UI["Presentation"]
        WEB["3D WebGL Digital Twin<br/>(Three.js + Telemetry HUD)"]
        GRAF["Grafana Dashboards"]
    end

    INV -->|JSON Telemetry| MQTT
    MQTT --> NR
    NR --> NRUI
    NRUI -->|REST Control| API
    MQTT --> API
    API -->|WS / REST| WEB
    DB --> GRAF
```

---

## Quick Start (Windows)

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** (for embedded MQTT broker & Node-RED SCADA)

### Option 1: One-Click Desktop Launcher (Recommended)
Run [`launch_floattwin.bat`](launch_floattwin.bat) or start via Python:
```powershell
.\.venv\Scripts\python.exe app_desktop.py
```
This automatically starts the **MQTT Broker (`:1883`)**, **Node-RED SCADA (`:1880`)**, and **FastAPI + 3D Digital Twin (`:8000`)**, and opens the live web interface.

### Option 2: Manual Setup & Verification
```powershell
# 1. Create virtual environment & install dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Run the automated unit test suite
.\.venv\Scripts\pytest tests/unit/ -v

# 3. Start the simulation & FastAPI backend
.\.venv\Scripts\python.exe main.py
```

### Live Service Endpoints

| Service | URL | Purpose |
| :--- | :--- | :--- |
| **3D Digital Twin & Telemetry UI** | `http://127.0.0.1:8000/` | Interactive WebGL plant, weather scenarios & KPIs |
| **FastAPI Interactive API Docs** | `http://127.0.0.1:8000/docs` | Swagger / OpenAPI endpoints for simulation & faults |
| **Node-RED SCADA Dashboard** | `http://127.0.0.1:1880/ui/` | Operator gauges, inverter trip & weather overrides |
| **Node-RED Flow Editor** | `http://127.0.0.1:1880/` | Visual IIoT ingestion, validation & routing flows |
| **MQTT Telemetry Broker** | `127.0.0.1:1883` | Pub/Sub telemetry stream (`floattwin/farm01/#`) |

---

## Repository Structure

```text
FloatTwin4.0/
├── app_desktop.py               # Unified desktop & multi-service launcher
├── main.py                      # FastAPI + simulation entry point
├── launch_floattwin.bat         # One-click Windows startup script
├── docker-compose.yml           # Containerized Mosquitto, InfluxDB, Node-RED & Grafana
├── config/                      # YAML configurations (simulation, mqtt, database)
├── simulation/                  # Physics models (environment, solar PV, inverter, scenarios)
├── digital_twin/                # Stateful twin engine, synchronization & FastAPI routes
├── frontend/                    # Three.js 3D Digital Twin & responsive web dashboard
├── mqtt/                        # Embedded broker, Pydantic schemas, publisher & subscriber
├── node_red/                    # Production Node-RED SCADA flows (flows.json)
├── analytics/                   # Rule-based decision engine & IsolationForest ML detector
├── database/                    # InfluxDB v2 client & SQLite local fallback historian
├── grafana/                     # Pre-provisioned Grafana monitoring dashboards
├── experiments/                 # Automated scientific experiment runner & CSV exports
├── research/                    # IEEE manuscript, bibliography & methodology notes
├── tests/                       # Unit, integration & end-to-end pytest suites
└── docs/
    ├── architecture/            # System, 3D twin, MQTT, database & state model specs
    ├── guides/                  # API, Docker, Node-RED, Grafana & user manuals
    ├── reports/                 # Test reports, benchmarks & development logs
    └── assets/screenshots/      # Rendered 3D Digital Twin visual previews
```

---

## Documentation

* **Industry 4.0 Showcase Report (Word)**: [`FloatTwin_Industry4.0_Project_Documentation.docx`](FloatTwin_Industry4.0_Project_Documentation.docx)
* **Architecture Specs**: [`docs/architecture/`](docs/architecture/) (`FINAL_SYSTEM_ARCHITECTURE.md`, `3D_DIGITAL_TWIN_DESIGN.md`, `SIMULATION_MODEL.md`, `MQTT_ARCHITECTURE.md`)
* **Setup & Operations Guides**: [`docs/guides/`](docs/guides/) (`API_DOCUMENTATION.md`, `NODERED_SETUP.md`, `DOCKER_SETUP.md`, `PROJECT_USER_MANUAL.md`)
* **Verification & Test Reports**: [`docs/reports/`](docs/reports/) (`FINAL_TEST_REPORT.md`, `PERFORMANCE_ANALYSIS.md`)
* **Release History**: [`CHANGELOG.md`](CHANGELOG.md)

---

## Scientific Disclaimer

This platform is an Industry 4.0 cyber-physical simulation and digital twin framework. Telemetry values are generated from validated photovoltaic, thermodynamic, and stochastic environmental models and are explicitly tagged as simulated (`source_type: "simulated"`).

## License

Released under the [MIT License](LICENSE).
