# FloatTwin 4.0 — Digital Twin State Model Specification

## 1. Overview & Data Modeling Philosophy

The FloatTwin 4.0 Digital Twin State Model represents the entire physical asset topology of the 100 kWp floating solar plant as a structured hierarchical tree. Built on Pydantic v2 schemas (`digital_twin/twin_model.py`), the model enforces strict type checking, telemetry validation, and predictable data serialization.

### Asset Hierarchy Tree
```text
FLOATTWIN_001 (Farm Root Asset)
├── PLATFORM_A (Floating Pontoon Subarray 1: 25 kWp)
│   ├── PANEL_001 ... PANEL_050 (50 Modules @ 500 Wp)
├── PLATFORM_B (Floating Pontoon Subarray 2: 25 kWp)
│   ├── PANEL_051 ... PANEL_100 (50 Modules @ 500 Wp)
├── PLATFORM_C (Floating Pontoon Subarray 3: 25 kWp)
│   ├── PANEL_101 ... PANEL_150 (50 Modules @ 500 Wp)
├── PLATFORM_D (Floating Pontoon Subarray 4: 25 kWp)
│   ├── PANEL_151 ... PANEL_200 (50 Modules @ 500 Wp)
├── INV_001 (Central Inverter & Grid Power Converter: 100 kW)
├── ENV_01 (Meteorological & Hydrodynamic Sensors)
├── ELEC_01 (DC Bus & Array Power Instrumentation)
└── COMM_01 (IIoT Telemetry Gateway & Connectivity)
```

Total Registered Assets: **208 assets**.

---

## 2. Core Pydantic Schemas

### 2.1 Universal Asset State (`AssetState`)
Every asset implements the universal state contract:
```python
class AssetState(BaseModel):
    asset_id: str                          # e.g., "PANEL_005", "PLATFORM_B", "INV_001"
    asset_type: AssetType                  # FARM, PLATFORM, PANEL, INVERTER, SENSOR, ELECTRICAL, COMM
    parent_id: Optional[str] = None        # Hierarchical link (e.g. PANEL_005 parent is PLATFORM_A)
    status: AssetStatus                    # NORMAL, WARNING, CRITICAL, OFFLINE, STALE_DATA
    health_score: float = Field(100.0, ge=0.0, le=100.0) # Numerical health (0 - 100)
    health_reasons: List[str]              # Diagnostic reasoning for health score
    measurements: Dict[str, Any]           # Latest sensor readings and electrical metrics
    active_faults: List[str]               # Active fault types affecting this component
    comm_status: str = "CONNECTED"         # CONNECTED, STALE, OFFLINE
    last_updated: str                      # ISO-8601 UTC timestamp
```

### 2.2 Decision Record Schema (`DecisionRecord`)
```python
class DecisionRecord(BaseModel):
    decision_id: str                       # e.g., "DEC_FAIL_PANEL_005_0001"
    timestamp: str                         # ISO-8601 timestamp
    affected_asset: str                    # Target asset ID
    severity: DecisionSeverity             # INFO, WARNING, CRITICAL
    detected_condition: str                # Observable condition (e.g. 0 W output detected)
    supporting_measurements: Dict[str, Any]# Context measurements (kW, irradiance, cell temp)
    recommended_action: str                # Actionable maintenance advice for field technician
    reason: str                            # Underlying physical or electrical justification
    confidence: float = 1.0                # Rule-based certainty score
    status: DecisionStatus = ACTIVE        # ACTIVE, ACKNOWLEDGED, RESOLVED
```

### 2.3 Performance Deviation Schema (`PerformanceDeviation`)
```python
class PerformanceDeviation(BaseModel):
    expected_dc_power_kw: float
    actual_dc_power_kw: float
    expected_ac_power_kw: float
    actual_ac_power_kw: float
    power_deficit_kw: float
    power_deficit_pct: float
    performance_ratio: float
    platform_deviations: Dict[str, Dict[str, float]]
    shading_loss_kw: float
    panel_failure_loss_kw: float
    thermal_derate_kw: float
    inverter_loss_kw: float
    unexplained_residual_kw: float
```

---

## 3. Asset Specifications & Measurements Inventory

| Asset ID | Type | Key Measurements Stored |
| :--- | :--- | :--- |
| `FLOATTWIN_001` | `farm` | `installed_capacity_kw` (100.0), `total_panels` (200), `ac_power_kw`, `dc_power_kw`, `energy_kwh`, `performance_ratio` |
| `PLATFORM_A`..`D`| `platform`| `working_modules` (0-50), `failed_modules`, `shaded_modules`, `dc_power_kw`, `water_temperature_c`, `tilt_angle_deg` |
| `PANEL_001`..`200`| `panel` | `rated_wp` (500.0), `operating_dc_power_w`, `is_failed` (bool), `shade_factor` (0.0 - 1.0) |
| `INV_001` | `inverter` | `rated_capacity_kw` (100.0), `dc_input_power_kw`, `ac_output_power_kw`, `efficiency`, `is_clipping`, `is_tripped` |
| `ENV_01` | `sensor` | `solar_irradiance_w_m2`, `ambient_temperature_c`, `water_temperature_c`, `relative_humidity_pct`, `wind_speed_m_s` |
| `ELEC_01` | `electrical`| `dc_voltage_v`, `dc_current_a`, `dc_power_kw`, `ac_power_kw`, `cell_temperature_c`, `cooling_offset_c` |
| `COMM_01` | `comm` | `mqtt_connected`, `stale_duration_seconds`, `total_telemetry_points` |

---

## 4. State Transitions & Lifecycle

Assets undergo state transitions based on operational telemetry:
- **`NORMAL`**: Health score $\ge 75.0$ and telemetry communication fresh.
- **`WARNING`**: Health score $50.0 \le H < 75.0$ (e.g., partial shading on platform, elevated cell temp).
- **`CRITICAL`**: Health score $< 50.0$ (e.g., open-circuit panel failure, inverter trip).
- **`STALE_DATA`**: No telemetry received within watchdog timeout ($10.0\text{ s}$).
- **`OFFLINE`**: Asset disconnected or simulation paused.
