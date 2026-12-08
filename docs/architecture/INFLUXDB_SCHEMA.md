# FloatTwin 4.0 — InfluxDB v2 Time-Series Schema & Query Reference

## 1. Overview & Organization Architecture

FloatTwin 4.0 uses **InfluxDB v2.7** as its core industrial time-series database. InfluxDB stores all time-stamped operational metrics, environmental conditions, platform mechanical states, inverter diagnostics, and fault events emitted by the floating solar farm simulation.

### Core Configuration Parameters:
- **Organization**: `floattwin`
- **Telemetry Bucket**: `floattwin_telemetry`
- **Retention Policy**: `30d` (30 days default; configurable up to infinite)
- **Local Fallback Engine**: SQLite3 database (`floattwin_telemetry.db`) when InfluxDB daemon is offline.
- **Timestamp Precision**: Nanoseconds (`ns`)

---

## 2. InfluxDB Data Model: The 7 Measurements

Every point written to InfluxDB complies with the Line Protocol standard:
$$\text{measurement}[,\text{tag}=\text{val}\dots]\ \text{field}=\text{val}\dots\ [\text{timestamp}]$$

### 2.1 Measurement: `environmental_data`
Tracks high-frequency atmospheric and ambient water parameters.

| Element | Name | Type | Description / Units |
| :--- | :--- | :--- | :--- |
| **Tags** | `farm_id` | String | Farm identifier (e.g. `FLOATTWIN_001`) |
| | `asset_id` | String | Meteorological station ID (e.g. `ENV_01`) |
| **Fields** | `solar_irradiance` | Float | Surface global tilted irradiance ($G_{\text{POA}}$) in $\text{W/m}^2$ |
| | `ambient_temp` | Float | Dry-bulb ambient air temperature in $^\circ\text{C}$ |
| | `water_temp` | Float | Surface water reservoir temperature in $^\circ\text{C}$ |
| | `humidity` | Float | Relative humidity in $\%$ |
| | `wind_speed` | Float | Ambient wind speed at 10m elevation in $\text{m/s}$ |

### 2.2 Measurement: `electrical_data`
Captures plant-level DC generation, AC feed-in, and conversion performance.

| Element | Name | Type | Description / Units |
| :--- | :--- | :--- | :--- |
| **Tags** | `farm_id` | String | Farm identifier |
| | `asset_id` | String | Electrical power meter ID (e.g. `ELEC_01`) |
| **Fields** | `dc_power` | Float | Total array DC power generation in $\text{kW}$ |
| | `ac_power` | Float | Inverter output grid AC power in $\text{kW}$ |
| | `dc_voltage` | Float | DC bus operating voltage in $\text{V}$ |
| | `dc_current` | Float | Total DC string current in $\text{A}$ |
| | `cell_temp` | Float | Photovoltaic cell operating temperature in $^\circ\text{C}$ |
| | `cooling_offset`| Float | Water evaporative cooling temperature reduction in $^\circ\text{C}$ |
| | `efficiency` | Float | Inverter DC-to-AC conversion efficiency ($0.0 - 1.0$) |
| | `energy_kwh` | Float | Cumulative energy generated since midnight in $\text{kWh}$ |
| | `power_deficit`| Float | Instantaneous generation lost due to shading/outages in $\text{kW}$ |
| | `performance_ratio`| Float | Plant Performance Ratio ($\text{PR} = P_{\text{AC}} / (P_{\text{STC}} \cdot G/G_{\text{STC}})$) |

### 2.3 Measurement: `panel_data`
Summarizes array-wide module operational health.

| Element | Name | Type | Description / Units |
| :--- | :--- | :--- | :--- |
| **Tags** | `farm_id` | String | Farm identifier |
| **Fields** | `total_panels` | Integer | Total installed modules ($200\text{i}$) |
| | `working_panels`| Integer | Healthy, unfailed modules count |
| | `failed_panels` | Integer | Hard-faulted or disconnected modules count |
| | `shaded_panels` | Integer | Modules undergoing partial/heavy shading |
| | `capacity_ratio`| Float | Normalized active capacity ratio ($0.0 - 1.0$) |

### 2.4 Measurement: `platform_data`
Provides individual telemetry for each floating pontoon subsection (Platforms A, B, C, D).

| Element | Name | Type | Description / Units |
| :--- | :--- | :--- | :--- |
| **Tags** | `farm_id` | String | Farm identifier |
| | `platform_id`| String | Subarray identifier: `PLATFORM_A`, `PLATFORM_B`, `PLATFORM_C`, `PLATFORM_D` |
| | `status` | String | Operating state: `nominal`, `shaded`, `faulted` |
| **Fields** | `total_modules` | Integer | Modules per platform ($50\text{i}$) |
| | `working_modules`| Integer | Active generating modules count |
| | `failed_modules` | Integer | Failed modules on this specific platform |
| | `shaded_modules` | Integer | Shaded modules on this platform |
| | `dc_power_kw` | Float | Subarray DC power in $\text{kW}$ |

### 2.5 Measurement: `inverter_data`
Central power conversion unit diagnostics.

| Element | Name | Type | Description / Units |
| :--- | :--- | :--- | :--- |
| **Tags** | `farm_id` | String | Farm identifier |
| | `inverter_id`| String | Inverter asset ID (`INV_001`) |
| **Fields** | `rated_capacity_kw` | Float | Inverter nominal rating ($100.0\text{ kW}$) |
| | `dc_input_kw` | Float | Input DC power in $\text{kW}$ |
| | `ac_output_kw` | Float | Output AC power in $\text{kW}$ |
| | `efficiency` | Float | Operating conversion efficiency ($0.0 - 1.0$) |
| | `is_clipping` | Integer | Binary indicator: $1\text{i}$ if clipping, $0\text{i}$ otherwise |
| | `is_tripped` | Integer | Binary indicator: $1\text{i}$ if protective trip active, $0\text{i}$ otherwise |

### 2.6 Measurement: `fault_events`
Asynchronous log of cyber-physical anomalies, failures, and alarms.

| Element | Name | Type | Description / Units |
| :--- | :--- | :--- | :--- |
| **Tags** | `farm_id` | String | Farm identifier |
| | `event_id` | String | Unique fault tracking identifier (e.g. `FLT_904b`) |
| | `status` | String | Alarm status: `ACTIVE`, `CLEARED` |
| **Fields** | `event_type` | String | `PANEL_FAILURE`, `PARTIAL_SHADING`, `INVERTER_TRIP`, `SENSOR_DRIFT` |
| | `severity` | String | `INFO`, `WARNING`, `CRITICAL` |
| | `affected_component` | String | `PANEL_005`, `PLATFORM_B`, `INV_001`, etc. |
| | `is_active` | Integer | $1\text{i}$ if unresolved, $0\text{i}$ if cleared |

### 2.7 Measurement: `system_health`
Simulation engine lifecycle and synchronization heartbeat.

| Element | Name | Type | Description / Units |
| :--- | :--- | :--- | :--- |
| **Tags** | `farm_id` | String | Farm identifier |
| | `status` | String | `RUNNING`, `STOPPED`, `DEGRADED`, `FAULTED` |
| **Fields** | `installed_capacity_kw` | Float | Farm baseline capacity ($100.0\text{ kWp}$) |
| | `total_panels` | Integer | Total panel count ($200\text{i}$) |
| | `uptime_seconds` | Float | Continuous running time since simulation start |
| | `active_faults_count` | Integer | Total unresolved alarms |

---

## 3. Production Flux Query Templates

Below are standard Flux queries executed by Grafana and the FloatTwin backend to power dashboards and analytics.

### Query 1: Real-Time AC & DC Power Comparison
```flux
from(bucket: "floattwin_telemetry")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "electrical_data")
  |> filter(fn: (r) => r._field == "ac_power" or r._field == "dc_power")
  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
  |> yield(name: "power_curves")
```

### Query 2: Platform Subarray Generation Breakdown
```flux
from(bucket: "floattwin_telemetry")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "platform_data")
  |> filter(fn: (r) => r._field == "dc_power_kw")
  |> group(columns: ["platform_id"])
  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
  |> yield(name: "platform_power")
```

### Query 3: Cumulative Daily Energy Yield
```flux
from(bucket: "floattwin_telemetry")
  |> range(start: -24h)
  |> filter(fn: (r) => r._measurement == "electrical_data")
  |> filter(fn: (r) => r._field == "energy_kwh")
  |> last()
  |> yield(name: "latest_energy")
```

### Query 4: Active Cyber-Physical Faults
```flux
from(bucket: "floattwin_telemetry")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "fault_events")
  |> filter(fn: (r) => r._field == "is_active")
  |> filter(fn: (r) => r._value == 1)
  |> group(columns: ["event_id", "severity"])
  |> last()
  |> yield(name: "active_alarms")
```
