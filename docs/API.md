# FloatTwin 4.0 - Interface Specifications (REST & MQTT)

## 1. REST Diagnostics API
Base URL: `http://127.0.0.1:8000`

### `GET /health`
Returns service operational health.
```json
{
  "status": "UP",
  "twin_status": "ONLINE",
  "farm_id": "FLOATTWIN_001",
  "total_telemetry_points": 1440,
  "rejected_stale_count": 0,
  "server_time": "2026-11-01T23:30:00+00:00"
}
```

### `GET /state`
Returns the complete synchronized virtual state.
```json
{
  "farm_id": "FLOATTWIN_001",
  "twin_status": "ONLINE",
  "generation_kw": 84.48,
  "dc_power_kw": 88.0,
  "irradiance_w_m2": 950.0,
  "cell_temperature_c": 44.5,
  "water_temperature_c": 24.2,
  "cooling_offset_c": 5.2,
  "performance_ratio": 0.84,
  "cumulative_energy_kwh": 350.2,
  "active_alerts": 0,
  "sync_latency_ms": 12.5,
  "last_physical_timestamp": "2026-06-21T12:00:00+00:00",
  "last_update": "2026-11-01T23:30:00+00:00"
}
```

### `GET /metrics`
Returns derived analytical KPIs.

### `GET /diagnostics`
Returns state transitions, stale message drops, and sync latencies.

---

## 2. MQTT Topic Namespace

| Topic | Payload | Description |
|---|---|---|
| `floattwin/farm01/environment` | `EnvironmentalTelemetryMessage` | Solar irradiance, temperatures, wind, humidity |
| `floattwin/farm01/electrical` | `ElectricalTelemetryMessage` | Power, voltage, current, PR, energy |
| `floattwin/farm01/status` | `FarmStatusMessage` | Plant operational state and heartbeat |
| `floattwin/farm01/twin/state` | `TwinStateMessage` | Digital Twin synchronized state |
| `floattwin/farm01/alerts` | `AlertMessage` | Active threshold alerts |
| `floattwin/farm01/decision` | `DecisionMessage` | Predictive maintenance recommendations |
