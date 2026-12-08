# FloatTwin 4.0 - Simulation API & WebSocket Interface Specification

**Document Version:** 1.1 (Step 2 Implementation)  
**Host:** `http://127.0.0.1:8000` (or `http://localhost:8000`)  
**Base Protocol:** HTTP/1.1 REST & WebSocket (RFC 6455)  
**Interactive Swagger UI:** `http://127.0.0.1:8000/docs`  

---

## 1. Overview

The FloatTwin 4.0 REST & WebSocket API provides complete programmatic control over the real-time simulation engine of the 100 kWp floating solar farm. It delivers continuous telemetry streaming to web frontends, accepts environmental microclimate overrides, and allows dynamic cyber-physical fault injections.

---

## 2. API Endpoint Matrix

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Returns server health, simulation running status, and capacity metadata |
| `GET` | `/api/simulation/current` | Returns the latest snapshot of all 10 physical and electrical parameters |
| `GET` | `/api/simulation/history` | Retrieves historical telemetry records from the rolling buffer |
| `POST` | `/api/simulation/start` | Resumes or starts the continuous simulation background ticking loop |
| `POST` | `/api/simulation/stop` | Pauses continuous simulation ticking |
| `POST` | `/api/simulation/reset` | Resets simulation time to 06:00, clears energy accumulation and faults |
| `POST` | `/api/simulation/weather` | Overrides or injects custom weather parameters into active simulation |
| `DELETE`| `/api/simulation/weather` | Clears manual weather overrides, reverting to natural diurnal curve |
| `POST` | `/api/simulation/faults` | Injects panel failure, partial shading, inverter trips, or clears faults |
| `WS` | `/ws/simulation` | WebSocket stream broadcasting continuous telemetry frames every second |
| `GET` | `/` or `/dashboard` | Serves the interactive Web Front-End application |
| `GET` | `/api/export/csv` | Downloads baseline 24-hour simulation telemetry dataset |

---

## 3. Endpoint Specifications

### 3.1 `GET /api/health`
**Description:** Health check and system capacity verification.  
**Response (200 OK):**
```json
{
  "status": "UP",
  "simulation_status": "RUNNING",
  "twin_status": "ONLINE",
  "farm_id": "FLOATTWIN_001",
  "installed_capacity_kw": 100.0,
  "total_modules": 200,
  "total_telemetry_points": 520,
  "server_time": "2026-11-02T00:15:00.000000+00:00"
}
```

---

### 3.2 `GET /api/simulation/current`
**Description:** Retrieves all 10 simulated environmental, electrical, and topological parameters.  
**Response (200 OK):**
```json
{
  "timestamp": "2026-06-21T08:00:00+00:00",
  "elapsed_seconds": 120.0,
  "time_of_day_hours": 8.03,
  "is_running": true,
  "source_type": "simulated",
  "solar_irradiance_w_m2": 724.5,
  "ambient_temperature_c": 28.4,
  "water_temperature_c": 22.1,
  "solar_panel_temperature_c": 46.2,
  "cooling_offset_c": 5.12,
  "wind_speed_m_s": 4.2,
  "relative_humidity_pct": 58.6,
  "dc_power_kw": 63.85,
  "dc_voltage_v": 788.2,
  "dc_current_a": 81.0,
  "ac_power_kw": 61.3,
  "inverter_efficiency_pct": 96.0,
  "is_clipping": false,
  "daily_energy_generation_kwh": 14.285,
  "system_efficiency_pct": 17.35,
  "installed_capacity_kw": 100.0,
  "total_panels": 200,
  "rated_panel_wp": 500.0,
  "active_faults": {
    "panel_failure": { "failed_count": 0, "failed_indices": [] },
    "partial_shading": { "shaded_count": 0, "shaded_indices": [], "shade_factor": 0.0 },
    "inverter_failure": { "is_tripped": false, "tripped_reason": "" }
  },
  "platform_sections": [
    { "platform_id": "PLATFORM_A", "total_modules": 50, "working_modules": 50, "failed_modules": 0, "shaded_modules": 0, "dc_power_kw": 15.96, "status": "nominal" },
    { "platform_id": "PLATFORM_B", "total_modules": 50, "working_modules": 50, "failed_modules": 0, "shaded_modules": 0, "dc_power_kw": 15.96, "status": "nominal" },
    { "platform_id": "PLATFORM_C", "total_modules": 50, "working_modules": 50, "failed_modules": 0, "shaded_modules": 0, "dc_power_kw": 15.96, "status": "nominal" },
    { "platform_id": "PLATFORM_D", "total_modules": 50, "working_modules": 50, "failed_modules": 0, "shaded_modules": 0, "dc_power_kw": 15.96, "status": "nominal" }
  ]
}
```

---

### 3.3 `POST /api/simulation/start`, `/stop`, `/reset`
**Start Simulation:**
```http
POST /api/simulation/start HTTP/1.1
```
Response: `{"status": "started", "is_running": true, "message": "Real-time floating solar simulation engine resumed."}`

**Stop Simulation:**
```http
POST /api/simulation/stop HTTP/1.1
```
Response: `{"status": "stopped", "is_running": false, "message": "Real-time floating solar simulation engine paused."}`

**Reset Simulation:**
```http
POST /api/simulation/reset HTTP/1.1
```
Response: `{"status": "reset", "is_running": true, "message": "Simulation time, daily energy accumulation, and faults reset to baseline STC conditions."}`

---

### 3.4 `POST /api/simulation/weather`
**Description:** Dynamically injects or modifies microclimatic weather variables.  
**Request Body:**
```json
{
  "solar_irradiance_w_m2": 1050.0,
  "ambient_temperature_c": 32.5,
  "wind_speed_m_s": 6.2,
  "relative_humidity_pct": 52.0,
  "cloud_factor": 0.0
}
```
**Response (200 OK):**
```json
{
  "status": "weather_updated",
  "override": {
    "solar_irradiance_w_m2": 1050.0,
    "ambient_temperature_c": 32.5,
    "wind_speed_m_s": 6.2,
    "relative_humidity_pct": 52.0
  },
  "current_irradiance_w_m2": 1050.0,
  "current_ambient_temp_c": 32.5,
  "current_wind_speed_m_s": 6.2
}
```

---

### 3.5 `POST /api/simulation/faults`
**Description:** Injects or clears cyber-physical faults across panels, platforms, and inverters.  

**Example 1: Fail 10 Panels in Platform A**
```json
{
  "action": "fail_panels",
  "count": 10,
  "start_idx": 0
}
```

**Example 2: 50% Partial Shading on Platform B**
```json
{
  "action": "partial_shading",
  "platform_id": 1,
  "shade_factor": 0.5
}
```

**Example 3: Trip Inverter**
```json
{
  "action": "trip_inverter",
  "reason": "Simulated IGBT Over-Temperature"
}
```

**Example 4: Clear All Faults**
```json
{
  "action": "clear_faults"
}
```

---

### 3.6 `WebSocket /ws/simulation` (and `/api/simulation/ws`)
**Protocol:** WebSocket (`ws://` or `wss://`)  
**Behavior:**
1. Upon handshake acceptance, the server immediately dispatches the current full telemetry JSON frame.
2. Every 1.0 second, while connected, the server pushes the newest computed simulation telemetry frame.
3. Supports bidirectional client heartbeats: client sends string `"ping"`, server replies `"pong"`.
4. Client can send string `"step"` to force immediate single-step computation.
