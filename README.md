# FloatTwin 4.0: Intelligent Cyber-Physical Digital Twin for Floating Solar PV Farms

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Industry 4.0](https://img.shields.io/badge/Domain-Industry%204.0-orange.svg)]()
[![Digital Twin](https://img.shields.io/badge/Twin-Cyber--Physical%20Synchronized-green.svg)]()

FloatTwin 4.0 is an end-to-end, reproducible, simulation-driven Industry 4.0 Digital Twin framework designed for real-time monitoring, thermodynamic and electrical performance modeling, anomaly detection, and predictive maintenance recommendations for Floating Photovoltaic (FPV) solar farms.

---

## 1. System Architecture

```text
+-----------------------------------------------------------------------------------+
|                            PHYSICAL ASSET SIMULATION                              |
|   - 100 kWp Floating PV Array (200 x 500 Wp Monocrystalline modules)              |
|   - Synthetic Environmental Generator (G, T_ambient, T_water, Wind, Humidity)     |
|   - PV Mathematical Model + Water Evaporative / Heat-sink Thermal Correction      |
|   - Inverter DC/AC Model & Clipping Behavior                                      |
+-----------------------------------------+-----------------------------------------+
                                          |
                                          v (JSON Telemetry)
+-----------------------------------------------------------------------------------+
|                         COMMUNICATION & ROUTING (MQTT)                            |
|   - Eclipse Mosquitto Message Broker                                              |
|   - Standardized Topic Namespace: floattwin/farm01/{environment,electrical,...}   |
+-----------------------------------------+-----------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                      TELEMETRY ORCHESTRATION (NODE-RED)                           |
|   - Ingestion, Validation, Schema Enforcement, Payload Sanitization               |
|   - Multi-path Routing to Persistent Storage & State Engine                       |
+--------------------+------------------------------------+-------------------------+
                     |                                    |
                     v                                    v
+-----------------------------------+    +------------------------------------------+
|     TIME-SERIES PERSISTENCE       |    |         DIGITAL TWIN ENGINE              |
|  - InfluxDB Telemetry Storage     |    |  - Real-time Virtual Asset Synchronizer  |
|  - Downsampled historical metrics |    |  - Telemetry Freshness & Stale Detector  |
|  - SQLite & CSV local fallback    |    |  - Derived KPIs (PR, Delta T, Delta P)   |
|                                   |    |  - REST Diagnostics API (FastAPI)        |
+--------------------+--------------+    +--------------------+---------------------+
                     |                                        |
                     |                                        v
                     |                   +------------------------------------------+
                     |                   |     DECISION & ANOMALY ENGINE            |
                     |                   |  - Explainable Rule-Based Diagnostics    |
                     |                   |  - Scikit-learn Isolation Forest ML      |
                     |                   |  - Contextual Maintenance Recommender    |
                     |                   +--------------------+---------------------+
                     |                                        |
                     +-------------------+--------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                    INDUSTRIAL MONITORING INTERFACE (GRAFANA)                      |
|   - Dashboard 1: Farm Overview & Key Performance Indicators                       |
|   - Dashboard 2: Environmental Telemetry & Reservoir Meteorological Tracking     |
|   - Dashboard 3: Electrical Generation, Array Curves & Inverter Clipping         |
|   - Dashboard 4: Digital Twin Synchronization, Latency & State Diagnostics       |
|   - Dashboard 5: Intelligent Decision-Making & Predictive Maintenance Alerts     |
+-----------------------------------------------------------------------------------+
```

---

## 2. Directory Structure

```text
FloatTwin-4.0/
├── config/                  # Declarative YAML configurations
│   ├── simulation.yaml      # Farm, PV, inverter, thermal & anomaly thresholds
│   ├── mqtt.yaml            # Broker addresses, topic namespace & QoS levels
│   └── database.yaml        # InfluxDB buckets & retention policies
├── simulation/              # Physics and environmental generation engine
│   ├── environment.py       # Diurnal irradiance, ambient & water temperature model
│   ├── solar_model.py       # PV DC power, cell temperature, water thermal cooling
│   ├── inverter.py          # Inverter efficiency curves, MPPT clipping
│   ├── scenarios.py         # 10 reproducible fault & degradation scenario injectors
│   └── simulator.py         # Core simulation coordinator
├── mqtt/                    # Asynchronous messaging layer
│   ├── schemas.py           # Pydantic JSON telemetry validation schemas
│   ├── publisher.py         # Resilient MQTT telemetry publisher
│   └── subscriber.py        # MQTT telemetry subscriber
├── digital_twin/            # Stateful Cyber-Physical Twin Engine
│   ├── twin_model.py        # In-memory virtual asset state representation
│   ├── state_manager.py     # Freshness, stale detector & synchronization logic
│   ├── synchronization.py   # Synchronizer daemon
│   └── api.py               # FastAPI diagnostic & health endpoints
├── node_red/                # Node-RED orchestration
│   ├── flows.json           # Importable production flows for Node-RED
│   └── README.md            # Import and setup instructions
├── analytics/               # Analytics & machine learning layer
│   ├── decision_engine.py   # Rule-based explainable decision-making engine
│   ├── anomaly_detection.py # Isolation Forest unsupervised anomaly detector
│   └── metrics.py           # PR, capacity factor, RMSE, F1-score evaluation
├── database/                # Time-series persistence
│   ├── influx_client.py     # InfluxDB writer/reader with batching
│   ├── local_store.py       # SQLite & CSV fallback persistence
│   ├── init/                # Database initialization scripts
│   └── queries/             # Sample Flux / InfluxQL analytical queries
├── grafana/                 # Industrial visualization suite
│   ├── dashboards/          # 5 JSON dashboard definitions
│   └── provisioning/        # Automatic data source & dashboard provisioning
├── experiments/             # Research experiment runner & data exports
│   ├── runner.py            # Automated runner for 10 scientific experiments
│   ├── results/             # Raw experiment data
│   └── exports/             # CSV and statistical artifacts
├── research/                # IEEE research publication materials
│   ├── manuscript.tex       # IEEE conference template manuscript
│   ├── references.bib       # Peer-reviewed bibliography
│   ├── literature_review.md # Comprehensive FPV literature review
│   ├── research_gap.md      # Identified research gap
│   ├── methodology.md       # Twin framework methodology
│   ├── results_analysis.md  # Detailed experimental discussion
│   └── figures/             # High-resolution publication graphs
├── tests/                   # Automated pytest verification suite
│   ├── unit/                # Unit tests for models, math, and schemas
│   ├── integration/         # MQTT, Twin, and persistence integration
│   └── end_to_end/          # Full-system lifecycle tests
├── docs/                    # Complete technical documentation
│   ├── architecture.md      # Detailed component architecture
│   ├── installation.md      # Step-by-step setup guide for Windows
│   ├── user_manual.md       # Operational user guide
│   ├── troubleshooting.md   # Diagnostic & resolution matrix
│   ├── testing.md           # Test suite execution guide
│   └── API.md               # REST & MQTT topic API specifications
├── scripts/                 # Windows PowerShell execution scripts
│   ├── setup.ps1            # Environment initial setup
│   ├── start.ps1            # Application startup launcher
│   ├── stop.ps1             # Graceful shutdown script
│   ├── test.ps1             # Pytest automated test runner
│   └── demo.ps1             # Full autonomous demo execution
├── docker-compose.yml       # Production container orchestration
├── requirements.txt         # Pinned Python package dependencies
├── .env.example             # Sample environment variables
├── DEVELOPMENT_LOG.md       # Chronological development log
├── VERSION_STATUS.md        # Milestone verification status
└── CHANGELOG.md             # Formal release changelog
```

---

## 3. Quick Start (Windows)

### Prerequisites
- Python 3.11+
- Git

### 1. Setup Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Run Automated Test Suite
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 3. Run FloatTwin Simulator & Digital Twin
```powershell
.\.venv\Scripts\python.exe -m simulation.simulator --scenario normal --duration 60
```

---

## 4. Scientific Disclaimer
This software platform is an Industry 4.0 simulation and digital twin framework. Simulated measurements are generated through validated physical models and stochastic environmental models. They are distinctly identified in all schemas (`source_type: "simulated"`).
