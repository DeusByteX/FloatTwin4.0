# FloatTwin 4.0 — Digital Twin Asset Synchronization Pipeline

## 1. Overview & Objectives

In **FloatTwin 4.0**, the Digital Twin must maintain an accurate, low-latency, and consistent virtual representation of the cyber-physical solar farm. Telemetry originating from simulated environmental sensors, inverter telemetry, and platform section status messages must be validated, ingested, synchronized, and reflected in the virtual state within tight temporal tolerances ($< 50\text{ ms}$).

---

## 2. Asset Hierarchy & State Model

The Digital Twin manages **207 physical and logical assets** organized in a strict parent-child relationship:

```
                            FLOAT_FARM_01 (Root)
                                      |
         +----------------+-----------+-----------+----------------+
         |                |                       |                |
    PLATFORM_A       PLATFORM_B              PLATFORM_C       PLATFORM_D
         |                |                       |                |
   PANEL_001..050   PANEL_051..100          PANEL_101..150   PANEL_151..200
         |
         +--> INV_001  (Central Inverter)
         +--> ENV_01   (Weather Station Sensors)
         +--> ELEC_01  (DC Bus / AC Grid Interconnection)
         +--> COMM_01  (Telemetry & MQTT Bridge Link)
```

Each asset maintains:
- `asset_id`: Globally unique identifier.
- `asset_type`: `FARM`, `PLATFORM`, `PANEL`, `INVERTER`, `SENSOR`, `ELECTRICAL`, `COMM`.
- `status`: `NORMAL`, `WARNING`, `CRITICAL`, `OFFLINE`, `STALE_DATA`.
- `health_score`: Continuous value between $0.0\%$ and $100.0\%$.
- `health_reasons`: Human-readable list of explainable diagnostic factors.
- `measurements`: Key physical parameters (power, voltage, current, temperature).
- `active_faults`: Active cyber-physical alarms.

---

## 3. Synchronization Pipeline & High-Water Mark Validation

```
[Simulation / Sensors]
         |
         v
[MQTT Broker / Mosquitto]
         |
         v
[Node-RED / Python Subscriber]
         |
         +---> [Timestamp Monotonicity Check (High-Water Mark)]
         |     * Rejects out-of-order or duplicate telemetry frames
         |
         +---> [Pydantic Schema Validation & Range Bounds]
         |     * Irradiance: [0, 1500] W/m²
         |     * Voltage:    [0, 1000] V
         |     * Health:     [0, 100] %
         |
         +---> [Asset State Update & Health Recomputation]
         |     * Updates 200 panels, 4 platforms, inverter, environment
         |     * Derives weighted composite farm health
         |
         +---> [Real-Time Decision Engine Evaluation]
         |     * Detects deviations: expected vs actual power
         |     * Emits maintenance recommendations
         |
         +---> [Dual WebSocket Broadcast (/ws/twin & /ws/simulation)]
               * Delivers 1 Hz JSON payloads to 3D frontend
```

---

## 4. Staleness Watchdog & Network Interruption Handling

1. **High-Water Mark Tracking**: Every asset stores its `last_physical_timestamp` and `last_twin_update`. Incoming packets older than the latest recorded timestamp are discarded to prevent out-of-order state corruption.
2. **Staleness Watchdog**: If no incoming telemetry is received for $> 30.0\text{ seconds}$ (`stale_timeout_s`), the state manager automatically:
   - Sets `COMM_01` status to `STALE`.
   - Derates communication health score to $20.0\%$.
   - Transitions root farm twin status to `STALE_TELEMETRY`.
   - Logs an audit event to the chronological history.
3. **Resynchronization**: Upon telemetry resumption, the twin receives fresh payloads, resets the watchdog timer, and transitions back to `ONLINE` within 1 second.
