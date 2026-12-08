# FloatTwin 4.0 — Industrial MQTT Telemetry Architecture

## 1. Executive Summary & Purpose

In the **FloatTwin 4.0** cyber-physical digital twin architecture, the **Message Queuing Telemetry Transport (MQTT)** protocol serves as the high-throughput, low-latency industrial communication backbone. The simulation engine acts as the primary telemetry publisher, broadcasting physical model states, sensor measurements, platform mechanics, and injected cyber-physical faults to the Eclipse Mosquitto broker. Downstream consumers (Node-RED, WebSocket clients, and supervisory services) subscribe to this hierarchical namespace to ingest, validate, and persist data without imposing synchronous overhead or blocking the real-time simulation tick.

---

## 2. Broker Specifications & Deployment Configuration

The MQTT broker is deployed using **Eclipse Mosquitto 2.x** with dual transport listeners:

| Parameter | Specification | Purpose |
| :--- | :--- | :--- |
| **Broker Service** | Eclipse Mosquitto v2.0.18 | Industrial Open-Source MQTT Message Broker |
| **TCP Port** | `1883` | Primary non-blocking binary stream for Python publisher & Node-RED |
| **WebSocket Port** | `9001` | Browser-direct streaming and UI client integration |
| **Protocol Support** | MQTT v3.1.1 & v5.0 | High-efficiency pub/sub with QoS delivery guarantees |
| **Persistence** | Enabled (`/mosquitto/data/`) | Retains persistent session state across restarts |
| **Anonymous Access** | Allowed (`allow_anonymous true`) | Local development; credentials can be enforced via password file |
| **Connection Recovery**| Non-blocking daemon thread | Automatic reconnect loop with exponential backoff ($2\text{ s}$ to $30\text{ s}$) |

### Broker Configuration (`infrastructure/mosquitto/mosquitto.conf`)
```conf
# FloatTwin 4.0 Mosquitto Broker Configuration
listener 1883 0.0.0.0
protocol mqtt

listener 9001 0.0.0.0
protocol websockets

persistence true
persistence_location /mosquitto/data/
log_dest file /mosquitto/log/mosquitto.log
log_dest stdout
log_type error
log_type warning
log_type notice
log_type information

allow_anonymous true
max_queued_messages 5000
max_inflight_messages 50
```

---

## 3. Topic Namespace Hierarchy

The FloatTwin 4.0 topic structure adheres to the ISA-95 hierarchical data modeling standard:
```text
floattwin/
└── farm01/
    ├── environment         # Irradiance, ambient/water temp, humidity, wind
    ├── electrical          # DC power, AC power, voltage, current, losses, PR
    ├── panels              # Module statuses (working, shaded, failed), capacity ratio
    ├── platforms           # Per-platform mechanics, tilt/soiling, subarray power
    ├── inverters           # DC/AC conversion, MPPT status, clipping, inverter state
    ├── faults              # Cyber-physical fault events, alarms, severity levels
    ├── twin/state          # High-level digital twin synchronization & latency
    └── system/status       # Engine heartbeat, run status, module uptime
```

### Topic Specifications Matrix

| Topic Name | Publishing Frequency | MQTT QoS | Retain Flag | Description / Intended Consumer |
| :--- | :--- | :--- | :--- | :--- |
| `floattwin/farm01/environment` | 1 Hz (Every tick) | QoS 0 | False | High-frequency environmental telemetry (InfluxDB, Node-RED) |
| `floattwin/farm01/electrical` | 1 Hz (Every tick) | QoS 1 | False | Core electrical generation metrics (InfluxDB, Grafana) |
| `floattwin/farm01/panels` | 1 Hz (Every tick) | QoS 0 | False | Panel array aggregate metrics & working counts |
| `floattwin/farm01/platforms` | 1 Hz (Every tick) | QoS 0 | False | Subarray platform breakdown (Platforms A, B, C, D) |
| `floattwin/farm01/inverters` | 1 Hz (Every tick) | QoS 1 | False | Central inverter electrical metrics and efficiency |
| `floattwin/farm01/faults` | Event-driven + 1 Hz | QoS 1 | True | Active faults, cleared alerts, severity notifications |
| `floattwin/farm01/twin/state` | 1 Hz (Every tick) | QoS 1 | True | Digital twin synchronized state & replication latency |
| `floattwin/farm01/system/status`| 0.2 Hz (Every 5s) | QoS 1 | True | Simulation lifecycle status (START, STOP, RESET) |

---

## 4. Message Payload Schemas (JSON)

Every MQTT message is formatted as a standardized, strictly validated JSON object conforming to Pydantic models defined in `mqtt/schemas.py`.

### 4.1 Environmental Telemetry (`floattwin/farm01/environment`)
```json
{
  "farm_id": "FLOATTWIN_001",
  "asset_id": "ENV_01",
  "timestamp": "2026-06-21T12:00:00+00:00",
  "solar_irradiance_w_m2": 950.45,
  "ambient_temperature_c": 32.10,
  "panel_surface_temperature_c": 44.85,
  "water_temperature_c": 24.20,
  "wind_speed_m_s": 4.15,
  "relative_humidity_pct": 52.30
}
```

### 4.2 Electrical Telemetry (`floattwin/farm01/electrical`)
```json
{
  "farm_id": "FLOATTWIN_001",
  "asset_id": "ELEC_01",
  "timestamp": "2026-06-21T12:00:00+00:00",
  "dc_power_kw": 87.42,
  "ac_output_power_kw": 83.92,
  "dc_voltage_v": 680.50,
  "dc_current_a": 128.46,
  "cell_temperature_c": 44.85,
  "cooling_offset_c": 7.35,
  "inverter_efficiency": 0.96,
  "cumulative_energy_kwh": 412.85,
  "instantaneous_power_deficit_kw": 0.00,
  "performance_ratio": 0.883
}
```

### 4.3 Floating Platform Status (`floattwin/farm01/platforms`)
```json
{
  "farm_id": "FLOATTWIN_001",
  "platform_id": "PLATFORM_B",
  "timestamp": "2026-06-21T12:00:00+00:00",
  "total_modules": 50,
  "working_modules": 50,
  "failed_modules": 0,
  "shaded_modules": 20,
  "shade_factor": 0.50,
  "water_temperature_c": 24.20,
  "tilt_angle_deg": 12.0,
  "dc_power_kw": 10.92,
  "status": "shaded"
}
```

### 4.4 Inverter Telemetry (`floattwin/farm01/inverters`)
```json
{
  "farm_id": "FLOATTWIN_001",
  "inverter_id": "INV_001",
  "timestamp": "2026-06-21T12:00:00+00:00",
  "rated_capacity_kw": 100.0,
  "dc_input_power_kw": 87.42,
  "ac_output_power_kw": 83.92,
  "efficiency": 0.96,
  "is_clipping": false,
  "is_tripped": false
}
```

### 4.5 Fault Event Payload (`floattwin/farm01/faults`)
```json
{
  "farm_id": "FLOATTWIN_001",
  "event_id": "FLT_607a",
  "timestamp": "2026-06-21T12:00:00+00:00",
  "event_type": "PANEL_FAILURE",
  "affected_component": "PANEL_005",
  "severity": "CRITICAL",
  "description": "Panel PANEL_005 has suffered open-circuit failure (0 W output)",
  "is_active": true
}
```

---

## 5. Non-Blocking Publisher Implementation

The Python MQTT publisher (`mqtt/publisher.py`) operates asynchronously to protect the simulation clock:
1. **Paho MQTT Threading**: Uses `client.loop_start()` which runs network I/O in an independent OS background thread.
2. **Graceful Degradation**: If Mosquitto stops or is unreachable, `publish()` calls log a rate-limited warning and fail silently without blocking simulation calculations.
3. **Queue Resilience**: Paho's internal queue buffers unacknowledged QoS 1 packets until the broker reconnects.
4. **Clean Disconnect**: The publisher provides `disconnect()` and a context manager interface to cleanly flush buffers upon shutdown.

---

## 6. Verification and Diagnostics

To verify the MQTT stream manually on Windows using Mosquitto CLI or Python:

```powershell
# Subscribe to all farm topics using Mosquitto sub CLI
mosquitto_sub -h 127.0.0.1 -p 1883 -t "floattwin/farm01/#" -v

# Run the automated MQTT integration test suite
.\.venv\Scripts\python.exe -m pytest tests/integration/test_mqtt_pipeline.py -v
```
