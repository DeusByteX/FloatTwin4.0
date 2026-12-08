# FloatTwin 4.0 — Final System Architecture

## 1. Executive Summary

**FloatTwin 4.0** is an integrated Cyber-Physical Digital Twin software platform engineered for monitoring, performance analysis, predictive maintenance, and real-time decision support of floating solar photovoltaic (FPV) farms. The system models a commercial-scale **100 kWp floating solar farm** comprising **200 monocrystalline solar modules (500 Wp each)** distributed across **4 modular floating pontoon platforms** deployed on a freshwater reservoir.

```
       +--------------------------------------------------------------+
       |                  PHYSICAL / CYBER LAYER                      |
       |  Solar Farm Simulation Engine (Python 3.11 / Physics Model)  |
       |  - 200 Solar Modules (500 Wp)  - NOCT & Diurnal Curve        |
       |  - 4 Floating Platforms (A-D)  - Water Evaporative Cooling   |
       |  - 100 kW MPPT Central Inverter - Fault Injection Subsystem  |
       +--------------------------------------------------------------+
                                      |
                     [Industrial IoT Telemetry / MQTT]
                                      v
       +--------------------------------------------------------------+
       |                  DATA BROKER & INGESTION                     |
       |  - Eclipse Mosquitto MQTT Broker (1883 / 9001)               |
       |  - Node-RED Telemetry Flow & Routing Engine (1880)           |
       |  - InfluxDB v2 Time-Series TSDB (8086) / SQLite WAL Fallback |
       |  - Grafana 10 Operational SCADA Dashboards (3000)            |
       +--------------------------------------------------------------+
                                      |
                [Dual WebSockets & High-Water Mark Sync]
                                      v
       +--------------------------------------------------------------+
       |               DIGITAL TWIN VIRTUAL TWIN CORE                 |
       |  - Centralized Asset State Manager (207 Assets Tracked)      |
       |  - Real-Time Decision-Making Engine (Multi-Criteria Heuristic|
       |  - Machine Learning Service:                                 |
       |     * Isolation Forest Anomaly Detection                     |
       |     * Random Forest Fault Root-Cause Classification          |
       |     * 6-Hour Short-Term Power Forecaster (30-min horizon)    |
       +--------------------------------------------------------------+
                                      |
                     [FastAPI / WebGL 3D Presentation]
                                      v
       +--------------------------------------------------------------+
       |               INTERACTIVE 3D SCADA FRONTEND                  |
       |  - Three.js (r128) WebGL Lake, Pontoons & 200 Module Meshes  |
       |  - Raycasting Asset Inspector & Camera Perspective Presets   |
       |  - 9 Tab Industrial SCADA Cockpit & Real-Time Waveforms      |
       |  - Floating vs Ground Research Comparison & PDF/CSV Export   |
       +--------------------------------------------------------------+
```

---

## 2. Component Specifications

### 2.1 Physical / Cyber Simulation Engine
- **Rated DC Capacity**: 100 kWp ($P_{\text{STC}} = 100\text{ kWp}$ at $1000\text{ W/m}^2$, $25^\circ\text{C}$, $\text{AM}1.5$).
- **Module Count**: 200 panels ($500\text{ Wp}$ each), divided into 4 floating pontoon platforms (Platform A, B, C, D) with 50 panels each.
- **Electrical Configuration**: 20 parallel strings of 10 series-connected modules ($V_{\text{mp}} \approx 415\text{ V}$, $I_{\text{mp}} \approx 240\text{ A}$).
- **Thermodynamic Model**: Hydro-evaporative cooling offset:
  $$\Delta T_{\text{water}} = 4.0 + 0.3 \cdot u + 0.02 \cdot H$$
  Reducing panel operating temperatures by $4.0^\circ\text{C}$ to $6.0^\circ\text{C}$ below ground-mounted arrays, delivering an instantaneous power gain of $+12.8\%$ to $+15.2\%$.
- **Inverter**: 100 kW central inverter with Sandia-style polynomial efficiency curve peaking at $96.0\%$.

### 2.2 Industrial IoT Telemetry Stack
- **MQTT Broker**: Eclipse Mosquitto adhering to topic taxonomy:
  - `floattwin/farm01/environment` (Irradiance, ambient temp, water temp, wind speed, relative humidity).
  - `floattwin/farm01/electrical` (DC voltage, DC current, DC power, AC power, daily energy, efficiency).
  - `floattwin/farm01/platforms` (Individual platform sections A-D power and module health).
  - `floattwin/farm01/faults` (Real-time cyber-physical fault alarms and cleared events).
  - `floattwin/farm01/twin/state` (State manager synchronized snapshots).
- **Node-RED**: Ingestion pipeline validating JSON payloads, logging to console, and executing InfluxDB line-protocol writes.
- **InfluxDB & SQLite**: High-throughput time-series storage with dual-layer fallback ensuring zero telemetry loss during network partitions.
- **Grafana**: 5 pre-provisioned dashboards covering Plant Overview, Electrical Performance, Thermal & Cooling, Faults & Diagnostics, and Research Scenarios.

### 2.3 Central Digital Twin State Manager
- Tracks **207 physical and logical assets**:
  - `FLOAT_FARM_01` (Root farm)
  - `PLATFORM_A`, `PLATFORM_B`, `PLATFORM_C`, `PLATFORM_D` (4 Pontoon sections)
  - `PANEL_001` through `PANEL_200` (200 individual PV modules)
  - `INV_001` (Central Inverter)
  - `ENV_01` (Weather Station)
  - `ELEC_01` (Electrical Bus)
  - `COMM_01` (Telemetry Link)
- Implements state staleness watchdogs ($30\text{ s}$ timeout), event logging, and composite health scoring.

### 2.4 Machine Learning & Decision Engine
- **Anomaly Detection**: Unsupervised `IsolationForest` ($5\%$ contamination) extracting 8 telemetry features.
- **Fault Classification**: Supervised `RandomForestClassifier` (100 estimators) classifying operational regimes: `NORMAL`, `PANEL_FAILURE`, `PARTIAL_SHADING`, `INVERTER_TRIP`, and `THERMAL_OVERHEAT`.
- **Power Generation Forecaster**: Clear-sky diurnal projection model computing 12 time-step (6-hour ahead) rolling generation forecasts with $95\%$ confidence envelopes.
- **Decision Engine**: Rule-based explainable reasoning engine mapping anomalies and health deratings to actionable operator work orders.

### 2.5 Interactive 3D WebGL Frontend
- **Three.js (r128)** rendering realistic freshwater lake, floating platforms, and 200 PV modules.
- Dynamic color state updates (`NORMAL`=blue, `SHADED`=amber, `FAILED`=red).
- **Raycasting Click Detection**: Clicking any asset opens a modal with live physical telemetry.
- **9 SCADA Views**: Overview, 3D Digital Twin, Live Telemetry, Asset Management, Fault Injection, ML Analytics, Research & Physics, Benchmark Scenarios, and Executive Reports.
