# FloatTwin 4.0: System Architecture & Cyber-Physical Design

## 1. Architectural Philosophy
FloatTwin 4.0 implements an Industry 4.0 Cyber-Physical System (CPS) architecture adhering to ISO 23247 (Digital Twin Manufacturing Framework) principles. The architecture distinctly isolates:
1. **The Physical System Simulation**: A continuous physical simulation of a 100 kWp floating solar photovoltaic array on an open water reservoir.
2. **Communication & Transport Infrastructure**: Asynchronous, decoupled, topic-based publish/subscribe MQTT telemetry bus orchestrated by Eclipse Mosquitto.
3. **Data Ingestion & Flow Automation**: Low-code Node-RED orchestration engine validating payloads, rejecting corrupted packets, and routing to consumers.
4. **The Synchronized Virtual Entity (Digital Twin)**: A real-time stateful daemon maintaining asset status, computing derived thermodynamic and electrical metrics, detecting stale data, and tracking time synchronization.
5. **Persistent Historical Telemetry**: InfluxDB time-series database optimized for high-write-throughput sensor telemetry with retention policies.
6. **Intelligent Diagnostics & Anomaly Detection**: Rule-based physics validation coupled with Scikit-learn unsupervised machine learning (Isolation Forest) for early fault identification.
7. **Industrial Supervisory Interface**: Multi-dashboard Grafana environment designed for operational monitoring, performance auditing, and predictive maintenance triage.

---

## 2. End-to-End Cyber-Physical Data Flow

```
+-------------------------------------------------------------------------------+
|                      PHYSICAL ASSET SIMULATOR (PYTHON)                        |
|                                                                               |
|   Diurnal Solar Model       FPV Array Physics          Inverter Model         |
|   - Irradiance (G)          - STC Power: 100 kWp       - P_AC calculation     |
|   - Ambient Temp (T_amb)    - Water cooling (Delta T)  - Inverter clipping    |
|   - Water Temp (T_water)    - Cell Temp (T_cell)       - Efficiency curves    |
|   - Wind Speed (v_wind)     - DC Voltage & Current     - Min cut-in power     |
+---------------------------------------+---------------------------------------+
                                        |
                         JSON Telemetry | (floattwin/farm01/*)
                                        v
+-------------------------------------------------------------------------------+
|                       ECLIPSE MOSQUITTO MQTT BROKER                           |
|                                                                               |
|   Topics:                                                                     |
|     floattwin/farm01/environment  (G, T_ambient, T_water, humidity, wind)    |
|     floattwin/farm01/electrical   (P_DC, P_AC, V_DC, I_DC, efficiency, PR)   |
|     floattwin/farm01/status       (Asset health, simulation run state)        |
|     floattwin/farm01/twin/state   (Digital Twin synchronized state)           |
|     floattwin/farm01/alerts       (Fault and anomaly notifications)           |
|     floattwin/farm01/decision     (Predictive maintenance recommendations)    |
+-------------------+-----------------------------------+-----------------------+
                    |                                   |
                    v                                   v
+---------------------------------------+   +-----------------------------------+
|         NODE-RED TELEMETRY            |   |       DIGITAL TWIN ENGINE         |
|            ORCHESTRATOR               |   |                                   |
|   - Topic Routing                     |   |   - Real-time State Mirror        |
|   - JSON Schema Validation            |   |   - Telemetry Freshness Watchdog  |
|   - Stale / Corrupt Packet Filter     |   |   - Derived Physics Diagnostics   |
|   - Alert Dispatcher                  |   |   - REST API for Diagnostics      |
+-------------------+-------------------+   +-----------------+-----------------+
                    |                                         |
                    v                                         v
+---------------------------------------+   +-----------------------------------+
|               INFLUXDB                |   |    ANALYTICS & DECISION ENGINE    |
|         TIME-SERIES STORAGE           |   |                                   |
|   Measurements:                       |   |   - Physics-based Deviation Rules |
|   - environmental_telemetry           |   |   - Isolation Forest Anomaly ML   |
|   - electrical_telemetry              |   |   - Explainable Maintenance Recs  |
|   - twin_state                        |   |   - Fault Severity Classification |
|   - anomaly_events / decisions        |   |                                   |
+-------------------+-------------------+   +-----------------+-----------------+
                    |                                         |
                    +--------------------+--------------------+
                                         |
                                         v
+-------------------------------------------------------------------------------+
|                      GRAFANA INDUSTRIAL MONITORING SUITE                      |
|                                                                               |
|   Dashboard 1: Farm Overview & Key Performance Indicators                     |
|   Dashboard 2: Environmental Telemetry & Reservoir Meteorological Tracking   |
|   Dashboard 3: Electrical Generation, Array Curves & Inverter Clipping       |
|   Dashboard 4: Digital Twin Synchronization, Latency & State Diagnostics     |
|   Dashboard 5: Intelligent Decision-Making & Predictive Maintenance Alerts   |
+-------------------------------------------------------------------------------+
```

---

## 3. Component Boundaries and Guarantees
- **Simulation**: Uses deterministic PRNG seeds to guarantee reproducible experimental runs. Never fabricates real sensor readings; all schemas explicitly label `source_type="simulated"`.
- **Decoupling**: The simulation operates independently of whether Node-RED, the Twin, or Grafana are online. Telemetry publishes asynchronously over MQTT.
- **Twin State Integrity**: The Digital Twin rejects packets older than its internal high-water mark timestamp, preventing out-of-order replay artifacts. Telemetry aging beyond `stale_data_timeout_seconds` triggers a `STALE_TELEMETRY` asset warning.
