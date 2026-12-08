# FloatTwin 4.0 — Digital Twin Architecture Specification

## 1. Executive Summary & Purpose

The **FloatTwin 4.0 Digital Twin** maintains a synchronized cyber-physical virtual representation of a 100 kWp floating solar photovoltaic farm. In accordance with Industry 4.0 principles, the digital twin operates concurrently with the physical simulation engine, maintaining up-to-the-millisecond fidelity across 200 solar modules, 4 floating pontoon platforms, central inverters, meteorological sensors, and electrical balance-of-system components.

The platform provides:
1. **Bidirectional State Synchronization**: Ingests multi-topic MQTT and WebSocket telemetry with out-of-order rejection and freshness watchdogs.
2. **Hierarchical Asset Modeling**: Tracks health, operating status, and measurements for 208 distinct assets.
3. **Continuous Asset Health Scoring**: Evaluates explainable health indices ($0-100$) based on physical and electrical operating boundaries.
4. **Deterministic Decision Engine**: Generates actionable, physics-informed predictive maintenance recommendations without black-box opacity.
5. **Loss Attribution & Performance Deviation**: Decomposes power deficits into shading, module failures, thermal derating, and inverter losses.
6. **Persistent Audit History**: Preserves chronological state transitions, fault logs, and maintenance actions in an embedded SQLite/InfluxDB store.

---

## 2. Cyber-Physical Digital Twin Architecture

```mermaid
flowchart TD
    subgraph Physical_Simulation ["Physical World: 100 kWp Floating PV Farm"]
        PV_ARRAY["200 PV Modules (500 Wp) &bull; 4 Floating Platforms"]
        HYDRO["Hydrodynamic & Microclimate Models"]
        FAULT_MGR["Cyber-Physical Fault Injection Manager"]
        SIM_ENGINE["Real-Time Simulation Engine (1 Hz)"]
        PV_ARRAY --> SIM_ENGINE
        HYDRO --> SIM_ENGINE
        FAULT_MGR --> SIM_ENGINE
    end

    subgraph Transport_Layer ["Industrial IoT & Streaming Tier"]
        MOSQUITTO[("Mosquitto MQTT Broker (1883 TCP / 9001 WS)<br/>Topics: floattwin/farm01/#")]
        SIM_ENGINE -->|Non-blocking Publish| MOSQUITTO
        SIM_ENGINE -->|WebSocket Broadcast| WS_SIM["/ws/simulation"]
    end

    subgraph Digital_Twin_Core ["Centralized Digital Twin Core"]
        SYNCHRONIZER["Digital Twin Synchronizer<br/>(digital_twin/synchronization.py)"]
        MOSQUITTO -->|Subscribe & Ingest| SYNCHRONIZER
        
        STATE_MGR["Central State Manager<br/>(digital_twin/state_manager.py)"]
        SYNCHRONIZER -->|High-Water Mark Guard| STATE_MGR

        ASSET_TREE[("Hierarchical Asset State Models<br/>Farm &rarr; Platforms (A-D) &rarr; Panels (1-200) &bull; Inv &bull; Env")]
        STATE_MGR <--> ASSET_TREE

        HEALTH_ENGINE["Asset Health Monitoring<br/>(0 - 100 Scoring Model)"]
        STATE_MGR --> HEALTH_ENGINE

        DECISION_ENGINE["Real-Time Decision Engine<br/>(digital_twin/decision_engine.py)"]
        STATE_MGR --> DECISION_ENGINE

        PERF_ANALYTICS["Performance Deviation Analytics<br/>(Expected vs Actual Physical Yield)"]
        STATE_MGR --> PERF_ANALYTICS
    end

    subgraph Persistence_Tier ["Time-Series & Event Storage"]
        INFLUX[("InfluxDB v2 Telemetry")]
        SQLITE[("SQLite Event & Decision Store<br/>twin_events &bull; twin_decisions")]
        STATE_MGR --> SQLITE
        SIM_ENGINE --> INFLUX
    end

    subgraph Presentation_Tier ["Frontend & Operator Interface"]
        API["FastAPI REST Endpoints<br/>/api/twin/state &bull; /api/twin/health &bull; /api/twin/decisions"]
        WS_TWIN["WebSocket Twin Feed<br/>/ws/twin"]
        UI["Interactive SCADA & Digital Twin UI<br/>(frontend/index.html)"]
        
        STATE_MGR --> API
        DECISION_ENGINE --> API
        STATE_MGR --> WS_TWIN
        DECISION_ENGINE --> WS_TWIN
        API --> UI
        WS_TWIN --> UI
        WS_SIM --> UI
    end
```

---

## 3. Component Breakdown & Interaction Flow

### 3.1 State Manager (`digital_twin/state_manager.py`)
- **Role**: Maintains in-memory operational state and historical transitions for all 208 registered assets.
- **Timestamp Guard**: Compares timestamp of incoming messages against high-water mark `last_physical_timestamp`. If $t_{\text{msg}} < t_{\text{last}}$, the message is rejected and `rejected_stale_count` is incremented.
- **Freshness Watchdog**: Evaluates data freshness every 2.0s. If elapsed time exceeds `stale_timeout_s` ($10.0\text{ s}$), communication status is set to `STALE` and twin state transitions to `STALE_TELEMETRY`.

### 3.2 Real-Time Decision Engine (`digital_twin/decision_engine.py`)
- **Role**: Evaluates Digital Twin states against thermodynamic and electrical physical constraints.
- **Deterministic Rules**: Covers panel failures, localized cloud shading, inverter protective trips, thermal stresses ($T_{\text{cell}} \ge 65^\circ\text{C}$), unexplained generation deficits, communication dropouts, and platform power asymmetries.
- **Explainability**: Every decision record contains an affected asset ID, severity (`CRITICAL`, `WARNING`, `INFO`), detected condition, supporting measurements dictionary, recommended operator action, underlying physical reason, and certainty confidence ($1.0$).

### 3.3 Performance Deviation Engine
- **Role**: Calculates expected physical yield $P_{\text{DC,exp}}$ using Plane-of-Array irradiance $G_{\text{POA}}$, ambient temperature $T_{\text{amb}}$, wind speed, and water evaporative cooling offsets.
- **Root-Cause Attribution**: Decomposes total power deficit $\Delta P = P_{\text{exp}} - P_{\text{act}}$ into:
  - $\Delta P_{\text{shade}}$: Photon attenuation from floating debris or clouds.
  - $\Delta P_{\text{failure}}$: Loss from open-circuit / failed modules.
  - $\Delta P_{\text{thermal}}$: Temperature derating relative to STC ($25^\circ\text{C}$).
  - $\Delta P_{\text{inverter}}$: Power conversion losses across IGBT semiconductor bridges.
  - $\Delta P_{\text{residual}}$: Unexplained variance indicating electrical leakage or transducer drift.

---

## 4. REST & WebSocket API Contracts

| Method | Endpoint | Description | Sample Output / Payload |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/twin/state` | Entire farm synchronized state & asset summary | `{"farm_id": "FLOATTWIN_001", "farm_health_score": 100.0, "platforms": [...]}` |
| `GET` | `/api/twin/assets` | Query all assets or filter by `asset_type` | `[{"asset_id": "PANEL_005", "health_score": 100.0, ...}]` |
| `GET` | `/api/twin/assets/{id}`| Individual asset status and measurements | `{"asset_id": "PLATFORM_B", "status": "NORMAL", ...}` |
| `GET` | `/api/twin/health` | Overall farm health, classification, reasons | `{"overall_health_score": 96.5, "classification": "Excellent"}` |
| `GET` | `/api/twin/faults` | Active cyber-physical faults across array | `{"active_faults_count": 1, "faults": {...}}` |
| `GET` | `/api/twin/performance`| Expected vs actual power & loss breakdown | `{"expected_dc_power_kw": 87.4, "actual_dc_power_kw": 87.0}` |
| `GET` | `/api/twin/decisions` | Predictive maintenance recommendations | `[{"decision_id": "DEC_FAIL_001", "recommended_action": "..."}]` |
| `GET` | `/api/twin/events` | Chronological event & state change log | `[{"event_id": "EVT_A1B2", "event_type": "STATE_CHANGE"}]` |
| `POST`| `/api/twin/reset` | Resets twin state and decisions to baseline | `{"status": "twin_reset"}` |
| `WS` | `/ws/twin` | Continuous 1 Hz WebSocket state broadcast | Push JSON frame with state, health, performance, decisions |
