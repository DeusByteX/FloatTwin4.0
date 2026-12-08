# FloatTwin 4.0 — Grafana Industrial Dashboards Specification

## 1. Overview & Architecture

FloatTwin 4.0 includes five production-ready, auto-provisioned Grafana dashboards located in `grafana/dashboards/`. These dashboards query time-series data directly from InfluxDB v2 using Flux, providing real-time visibility, historical performance analysis, and predictive maintenance diagnostics for the 100 kWp floating solar plant.

### Automatic Provisioning
Dashboards and the InfluxDB datasource are provisioned automatically upon container startup using Grafana's YAML provisioning engine:
- Datasource Config: `grafana/provisioning/datasources/datasource.yaml`
- Dashboard Providers: `grafana/provisioning/dashboards/dashboards.yaml`
- Dashboard JSON Definitions: `grafana/dashboards/*.json`

Default Grafana Access:
- **URL**: `http://localhost:3000`
- **Username**: `admin`
- **Password**: `admin` (or configured via `GF_SECURITY_ADMIN_PASSWORD`)

---

## 2. Dashboard Inventory & Layout Specifications

```text
Grafana Industrial Dashboards
├── 1. Farm Overview Dashboard            (grafana/dashboards/farm_overview.json)
├── 2. Electrical Performance Dashboard    (grafana/dashboards/electrical_performance.json)
├── 3. Environmental Monitoring Dashboard  (grafana/dashboards/environmental_monitoring.json)
├── 4. Platform & Panel Monitoring         (grafana/dashboards/platform_monitoring.json)
└── 5. Fault & Alarm Monitoring Dashboard  (grafana/dashboards/fault_monitoring.json)
```

---

### Dashboard 1: Floating Solar Farm Master Overview
**File**: `grafana/dashboards/farm_overview.json`  
**Refresh Interval**: `1s`  
**Purpose**: Plant-level single-pane-of-glass executive view displaying instant generation, daily cumulative yield, health KPIs, and active alarms.

#### Panel Breakdown:
1. **Instantaneous AC Power Output** (Stat Panel, Grid: x=0, y=0, w=6, h=4):
   - Measurement: `electrical_data._field("ac_power")`
   - Visual: Metric value with sparkline, unit: $\text{kW}$. Green ($>75\text{ kW}$), Yellow ($30-75\text{ kW}$), Red ($<30\text{ kW}$).
2. **Daily Cumulative Energy Generation** (Stat Panel, Grid: x=6, y=0, w=6, h=4):
   - Measurement: `electrical_data._field("energy_kwh")`
   - Visual: Metric value, unit: $\text{kWh}$.
3. **Performance Ratio (PR)** (Gauge Panel, Grid: x=12, y=0, w=6, h=4):
   - Measurement: `electrical_data._field("performance_ratio")`
   - Visual: Circular gauge ($0.0 - 1.0$), threshold markers at $0.75$ and $0.85$.
4. **Active Cyber-Physical Faults** (Stat Panel, Grid: x=18, y=0, w=6, h=4):
   - Measurement: `fault_events._field("is_active")` (Count where value == 1)
   - Visual: Red alert badge when $>0$.
5. **Real-Time AC Power Generation Profile** (Time Series Panel, Grid: x=0, y=4, w=16, h=8):
   - Measurements: `electrical_data.ac_power` vs `dc_power`
   - Visual: Dual filled area chart depicting inverter efficiency clipping and string losses.
6. **Floating Array Health Status** (Bar Gauge, Grid: x=16, y=4, w=8, h=8):
   - Measurement: `panel_data` (working vs failed panels count).

---

### Dashboard 2: Electrical Performance Analytics
**File**: `grafana/dashboards/electrical_performance.json`  
**Refresh Interval**: `1s`  
**Purpose**: Detailed electrical engineering diagnostics including DC string voltages, currents, MPPT tracking, inverter efficiency, and generation deficit analysis.

#### Panel Breakdown:
1. **DC Bus Voltage & String Current** (Time Series, 2 y-axes):
   - Measurement: `dc_voltage` (V, left axis) and `dc_current` (A, right axis).
   - Demonstrates stable $V_{\text{MPPT}}$ regulation across variable irradiance.
2. **Inverter Conversion Efficiency Curve** (Time Series):
   - Measurement: `electrical_data.efficiency` ($95.0\% - 97.5\%$).
   - Flags inverter overheating or curtailment drops.
3. **Instantaneous Power Deficit** (Time Series / Bar Chart):
   - Measurement: `electrical_data.power_deficit` ($\text{kW}$).
   - Highlights capacity lost during panel failures or partial cloud cover.
4. **Inverter Operational State** (State Timeline):
   - Measurement: `inverter_data.is_clipping`, `inverter_data.is_tripped`.

---

### Dashboard 3: Environmental & Hydrodynamic Telemetry
**File**: `grafana/dashboards/environmental_monitoring.json`  
**Refresh Interval**: `1s`  
**Purpose**: Atmospheric and water reservoir conditions analysis, isolating the floating PV evaporative cooling benefit.

#### Panel Breakdown:
1. **Plane-of-Array (POA) Solar Irradiance** (Time Series):
   - Measurement: `environmental_data.solar_irradiance` ($\text{W/m}^2$).
   - Threshold line at $1000\text{ W/m}^2$ (STC).
2. **Thermal Dynamics: Cell vs Ambient vs Water** (Time Series):
   - Measurements: `cell_temp` ($^\circ\text{C}$), `ambient_temp` ($^\circ\text{C}$), `water_temp` ($^\circ\text{C}$).
   - Illustrates thermal inertia of the water body preventing high module overheating.
3. **Evaporative Water Cooling Offset** (Stat & Time Series):
   - Measurement: `electrical_data.cooling_offset` ($^\circ\text{C}$).
   - Typical values: $4^\circ\text{C} - 9^\circ\text{C}$ cooler than overland reference installations.
4. **Wind Speed & Ambient Relative Humidity** (Dual Gauge):
   - Measurements: `wind_speed` ($\text{m/s}$) and `humidity` ($\%$).

---

### Dashboard 4: Platform & Panel Subarray Monitoring
**File**: `grafana/dashboards/platform_monitoring.json`  
**Refresh Interval**: `1s`  
**Purpose**: Spatial monitoring of the four 25 kWp floating pontoon subsections (Platforms A, B, C, D) and individual module availability.

#### Panel Breakdown:
1. **Subarray Generation by Platform** (Multi-series Area Graph):
   - Measurement: `platform_data.dc_power_kw` grouped by `platform_id`.
   - Allows instant detection of platform-specific shading (e.g. Platform B cloud passage).
2. **Platform Module Health Breakdown** (Stacked Bar Chart):
   - Measurements: `working_modules`, `shaded_modules`, `failed_modules` per platform.
3. **Active Capacity Ratio** (Gauge Panel):
   - Measurement: `panel_data.capacity_ratio` ($0.0 - 1.0$).
4. **Platform Mechanical State Table** (Table Panel):
   - Columns: `Platform ID`, `Status`, `Working Modules`, `DC Power (kW)`, `Water Temp (°C)`.

---

### Dashboard 5: Fault & Alarm Monitoring
**File**: `grafana/dashboards/fault_monitoring.json`  
**Refresh Interval**: `1s`  
**Purpose**: Cyber-physical fault detection, event chronology, and predictive maintenance triage.

#### Panel Breakdown:
1. **Active Faults Summary Banner** (Stat Panel):
   - Real-time indicator of active critical/warning events.
2. **Alarm Event Log Table** (Table Panel):
   - Measurement: `fault_events`
   - Fields: `Timestamp`, `Event ID`, `Event Type`, `Affected Component`, `Severity`, `Status`.
   - Colorized severity badges: Red (CRITICAL), Yellow (WARNING), Blue (INFO).
3. **Historical Fault Distribution** (Pie / Donut Chart):
   - Breakdown of incident types: Panel Open-Circuit, Inverter Trip, Partial Shading, Sensor Drift.
4. **System Heartbeat & Simulation Uptime** (Stat Panel):
   - Measurement: `system_health.uptime_seconds` and `simulation_status`.
