# FloatTwin 4.0 - MQTT Testing and Verification Manual

This document provides instructions for manually testing and verifying MQTT telemetry publication and subscriptions using MQTT Box, Mosquitto CLI, or the integrated Python diagnostic suite.

---

## 1. Topic Namespace Reference

| Topic | Payload Schema | QoS | Description |
|---|---|---|---|
| `floattwin/farm01/environment` | `EnvironmentalTelemetryMessage` | 0 | Ambient, water temp, irradiance, wind, humidity |
| `floattwin/farm01/electrical` | `ElectricalTelemetryMessage` | 0 | DC/AC power, voltage, current, PR, clipping |
| `floattwin/farm01/status` | `FarmStatusMessage` | 1 (Retained) | Asset operational status, heartbeat |
| `floattwin/farm01/twin/state` | `TwinStateMessage` | 1 (Retained) | Synchronized Digital Twin virtual state |
| `floattwin/farm01/alerts` | `AlertMessage` | 1 | Real-time threshold violations & anomalies |
| `floattwin/farm01/decision` | `DecisionMessage` | 1 | Predictive maintenance advisory actions |

---

## 2. Testing with MQTT Box (or MQTT Explorer)

### Broker Connection Settings
- **Protocol**: `mqtt / tcp`
- **Host**: `localhost` (or `127.0.0.1`)
- **Port**: `1883`
- **Client ID**: `mqttbox_tester`
- **Username / Password**: Leave blank (development anonymous mode)

### Subscribing to Telemetry
1. Click **Add Subscriber**.
2. **Topic**: `floattwin/farm01/#` (Wildcard subscription captures all telemetry).
3. **QoS**: `1`.
4. Click **Subscribe**.

### Publishing a Test Payload
- **Topic**: `floattwin/farm01/environment`
- **QoS**: `0`
- **Payload**:
```json
{
  "farm_id": "FLOATTWIN_001",
  "asset_id": "ENV_SENSOR_01",
  "timestamp": "2026-06-21T12:00:00+00:00",
  "simulation_run_id": "TEST_001",
  "schema_version": "1.0.0",
  "source_type": "simulated",
  "solar_irradiance_w_m2": 950.4,
  "ambient_temperature_c": 32.5,
  "water_temperature_c": 24.1,
  "relative_humidity_pct": 52.0,
  "wind_speed_m_s": 4.2
}
```

---

## 3. Testing with Mosquitto CLI

### Subscribe in one terminal:
```bash
mosquitto_sub -h localhost -p 1883 -t "floattwin/farm01/#" -v
```

### Publish in another terminal:
```bash
mosquitto_pub -h localhost -p 1883 -t "floattwin/farm01/status" -m '{"farm_id":"FLOATTWIN_001","asset_id":"FARM","timestamp":"2026-06-21T12:00:00+00:00","simulation_run_id":"TEST_001","schema_version":"1.0.0","source_type":"simulated","operational_status":"ONLINE","active_alerts_count":0,"heartbeat_seq":1,"uptime_seconds":10.0}'
```

---

## 4. Automated Python Validation
Run the unit and integration tests:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_mqtt.py -v
```
