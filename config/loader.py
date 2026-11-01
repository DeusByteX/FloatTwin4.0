"""
FloatTwin 4.0 - Centralized Configuration Loader and Schema Validator.
Validates simulation, MQTT, and database configuration settings.
"""
from pathlib import Path
from typing import Dict, Any, Optional
import yaml
from pydantic import BaseModel, Field, field_validator


CONFIG_DIR = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# Simulation Configuration Schemas
# ---------------------------------------------------------------------------

class FarmConfig(BaseModel):
    farm_id: str = Field(..., description="Unique identifier for the PV farm asset")
    name: str
    location: str
    latitude: float
    longitude: float
    timezone: str = "UTC"


class PVConfig(BaseModel):
    installed_dc_capacity_kw: float = Field(100.0, gt=0, description="Installed DC capacity in kWp")
    number_of_modules: int = Field(200, gt=0)
    module_rating_wp: float = Field(500.0, gt=0)
    stc_irradiance_w_m2: float = Field(1000.0, gt=0)
    stc_cell_temp_c: float = Field(25.0)
    temp_coefficient_gamma: float = Field(-0.0038, lt=0, description="Power temp coefficient per deg C")
    noct_c: float = Field(45.0, gt=0, description="Nominal Operating Cell Temperature")
    v_mp_stc_v: float = Field(42.5, gt=0)
    i_mp_stc_a: float = Field(11.76, gt=0)
    modules_per_string: int = Field(20, gt=0)
    strings_in_parallel: int = Field(10, gt=0)


class ThermalConfig(BaseModel):
    cooling_mode: str = Field("floating", description="'floating' or 'ground_reference'")
    delta_t_water: float = Field(5.0, ge=0.0, description="Configurable thermal cooling offset in deg C")
    wind_cooling_coefficient: float = Field(0.05, ge=0.0)
    water_temp_default_c: float = Field(22.0)


class InverterConfig(BaseModel):
    inverter_id: str = "INV_001"
    rated_capacity_kw: float = Field(100.0, gt=0)
    nominal_efficiency: float = Field(0.96, gt=0.0, le=1.0)
    clipping_enabled: bool = True
    min_operational_dc_kw: float = Field(0.5, ge=0.0)


class EnvironmentalConfig(BaseModel):
    diurnal_cycle_hours: float = Field(24.0, gt=0)
    peak_irradiance_w_m2: float = Field(1000.0, ge=0)
    irradiance_noise_std: float = Field(15.0, ge=0)
    ambient_temp_min_c: float = Field(18.0)
    ambient_temp_max_c: float = Field(38.0)
    water_temp_min_c: float = Field(20.0)
    water_temp_max_c: float = Field(26.0)
    humidity_min_pct: float = Field(35.0, ge=0, le=100)
    humidity_max_pct: float = Field(85.0, ge=0, le=100)
    wind_speed_mean_m_s: float = Field(4.5, ge=0)
    wind_speed_std_m_s: float = Field(1.5, ge=0)


class SimulationSettings(BaseModel):
    time_step_seconds: int = Field(5, gt=0)
    time_series_interval_seconds: int = Field(5, gt=0)
    simulation_duration_hours: float = Field(24.0, gt=0)
    random_seed: int = Field(42)
    schema_version: str = "1.0.0"


class AnomalyThresholds(BaseModel):
    irradiance_min_w_m2: float = 0.0
    irradiance_max_w_m2: float = 1350.0
    cell_temp_min_c: float = -10.0
    cell_temp_max_c: float = 85.0
    cell_temp_warning_c: float = 65.0
    water_temp_min_c: float = 0.0
    water_temp_max_c: float = 45.0
    inverter_efficiency_min_expected: float = 0.88
    power_deficit_warning_pct: float = 15.0
    power_deficit_critical_pct: float = 25.0
    stale_data_timeout_seconds: float = 15.0


class SimulationConfig(BaseModel):
    farm: FarmConfig
    photovoltaic: PVConfig
    thermal_model: ThermalConfig
    inverter: InverterConfig
    environmental: EnvironmentalConfig
    simulation: SimulationSettings
    anomaly_thresholds: AnomalyThresholds


# ---------------------------------------------------------------------------
# MQTT Configuration Schemas
# ---------------------------------------------------------------------------

class MQTTAuthConfig(BaseModel):
    enabled: bool = False
    username: str = ""
    password: str = ""


class MQTTBrokerConfig(BaseModel):
    host: str = "localhost"
    port: int = Field(1883, gt=0, le=65535)
    websocket_port: int = Field(9001, gt=0, le=65535)
    keepalive: int = Field(60, gt=0)
    client_id_prefix: str = "floattwin"
    reconnect_min_delay_s: float = Field(1.0, gt=0)
    reconnect_max_delay_s: float = Field(120.0, gt=0)
    clean_session: bool = True
    auth: MQTTAuthConfig = Field(default_factory=MQTTAuthConfig)


class MQTTTopicsConfig(BaseModel):
    prefix: str = "floattwin/farm01"
    environment: str = "floattwin/farm01/environment"
    electrical: str = "floattwin/farm01/electrical"
    panels: str = "floattwin/farm01/panels"
    platforms: str = "floattwin/farm01/platforms"
    inverters: str = "floattwin/farm01/inverters"
    faults: str = "floattwin/farm01/faults"
    twin_state: str = "floattwin/farm01/twin/state"
    system_status: str = "floattwin/farm01/system/status"
    status: str = "floattwin/farm01/status"
    alerts: str = "floattwin/farm01/alerts"
    decision: str = "floattwin/farm01/decision"
    control: str = "floattwin/farm01/control"


class MQTTQoSConfig(BaseModel):
    model_config = {"extra": "ignore"}
    telemetry: int = Field(0, ge=0, le=2)
    environment: int = Field(0, ge=0, le=2)
    electrical: int = Field(0, ge=0, le=2)
    panels: int = Field(1, ge=0, le=2)
    platforms: int = Field(1, ge=0, le=2)
    inverters: int = Field(1, ge=0, le=2)
    faults: int = Field(1, ge=0, le=2)
    status: int = Field(1, ge=0, le=2)
    alerts: int = Field(1, ge=0, le=2)
    twin_state: int = Field(1, ge=0, le=2)
    system_status: int = Field(1, ge=0, le=2)
    decision: int = Field(1, ge=0, le=2)


class MQTTRetainedConfig(BaseModel):
    model_config = {"extra": "ignore"}
    status: bool = True
    twin_state: bool = True
    system_status: bool = True
    panels: bool = True
    platforms: bool = True
    inverters: bool = True
    faults: bool = False
    alerts: bool = False
    telemetry: bool = False
    environment: bool = False
    electrical: bool = False


class MQTTHealthConfig(BaseModel):
    heartbeat_interval_seconds: int = Field(10, gt=0)


class MQTTConfig(BaseModel):
    broker: MQTTBrokerConfig
    topics: MQTTTopicsConfig
    qos: MQTTQoSConfig
    retained: MQTTRetainedConfig
    health: MQTTHealthConfig


# ---------------------------------------------------------------------------
# Database Configuration Schemas
# ---------------------------------------------------------------------------

class InfluxDBSettings(BaseModel):
    url: str = "http://localhost:8086"
    token: str
    org: str
    bucket: str
    retention_days: int = Field(30, gt=0)
    timeout_ms: int = Field(10000, gt=0)
    batch_size: int = Field(100, gt=0)
    flush_interval_ms: int = Field(1000, gt=0)


class MeasurementsConfig(BaseModel):
    model_config = {"extra": "ignore"}
    environmental: str = "environmental_data"
    electrical: str = "electrical_data"
    panel_data: str = "panel_data"
    platform_data: str = "platform_data"
    inverter_data: str = "inverter_data"
    fault_events: str = "fault_events"
    system_health: str = "system_health"
    farm_status: str = "farm_status"
    twin_state: str = "twin_state"
    anomaly_events: str = "anomaly_events"
    decision_events: str = "decision_events"
    experiment_results: str = "experiment_results"


class LocalFallbackConfig(BaseModel):
    enabled: bool = True
    sqlite_path: str = "database/floattwin_local.db"
    csv_export_dir: str = "experiments/exports"


class DatabaseConfig(BaseModel):
    influxdb: InfluxDBSettings
    measurements: MeasurementsConfig
    local_fallback: LocalFallbackConfig


# ---------------------------------------------------------------------------
# Loader Functions
# ---------------------------------------------------------------------------

def load_yaml(file_path: Path) -> Dict[str, Any]:
    """Safely loads a YAML file and returns dictionary."""
    if not file_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML structure in {file_path}")
    return data


def load_simulation_config(path: Optional[Path] = None) -> SimulationConfig:
    p = path or (CONFIG_DIR / "simulation.yaml")
    data = load_yaml(p)
    return SimulationConfig(**data)


def load_mqtt_config(path: Optional[Path] = None) -> MQTTConfig:
    p = path or (CONFIG_DIR / "mqtt.yaml")
    data = load_yaml(p)
    return MQTTConfig(**data)


def load_database_config(path: Optional[Path] = None) -> DatabaseConfig:
    p = path or (CONFIG_DIR / "database.yaml")
    data = load_yaml(p)
    return DatabaseConfig(**data)
