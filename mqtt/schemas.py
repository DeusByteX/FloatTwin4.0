"""
FloatTwin 4.0 - MQTT Message Schemas and Validation Models.
Enforces strict JSON schema validation across the MQTT topic namespace.
"""
from typing import Optional, Literal, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class BaseMQTTMessage(BaseModel):
    farm_id: str = Field("FLOATTWIN_001", description="Unique PV farm asset identifier")
    asset_id: str = Field("SYSTEM", description="Component asset identifier")
    timestamp: str = Field(..., description="ISO 8601 UTC timestamp")
    simulation_run_id: str = Field("RUN_LIVE", description="Identifier of the simulation run")
    schema_version: str = Field("1.0.0", description="Semantic schema version")
    source_type: Literal["simulated", "measured"] = Field(
        "simulated", description="Data provenance: simulated vs real measured"
    )

    @field_validator("timestamp")
    @classmethod
    def validate_iso_timestamp(cls, v: str) -> str:
        try:
            datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(f"Invalid ISO 8601 timestamp string: {v}")
        return v


class EnvironmentalTelemetryMessage(BaseMQTTMessage):
    solar_irradiance_w_m2: float = Field(..., ge=0.0, le=1500.0)
    ambient_temperature_c: float = Field(..., ge=-40.0, le=70.0)
    water_temperature_c: float = Field(..., ge=-5.0, le=55.0)
    relative_humidity_pct: float = Field(..., ge=0.0, le=100.0)
    wind_speed_m_s: float = Field(..., ge=0.0, le=50.0)


class ElectricalTelemetryMessage(BaseMQTTMessage):
    cell_temperature_c: float = Field(..., ge=-40.0, le=120.0)
    cooling_offset_c: float = Field(0.0, ge=0.0, le=25.0)
    cooling_mode: str = "floating"
    dc_power_kw: float = Field(..., ge=0.0, le=200.0)
    dc_voltage_v: float = Field(..., ge=0.0, le=1500.0)
    dc_current_a: float = Field(..., ge=0.0, le=300.0)
    ac_output_power_kw: float = Field(..., ge=0.0, le=150.0)
    inverter_efficiency: float = Field(..., ge=0.0, le=1.0)
    is_clipping: bool = False
    cumulative_energy_kwh: float = Field(0.0, ge=0.0)
    expected_dc_power_kw: float = Field(0.0, ge=0.0)
    power_deficit_kw: float = Field(0.0, ge=0.0)
    performance_ratio: float = Field(0.0, ge=0.0, le=1.0)
    system_efficiency_pct: float = Field(0.0, ge=0.0, le=100.0)


class PanelTelemetryMessage(BaseMQTTMessage):
    total_panels: int = Field(200, ge=1)
    rated_panel_wp: float = Field(500.0, gt=0.0)
    working_panels_count: int = Field(200, ge=0)
    failed_panels_count: int = Field(0, ge=0)
    shaded_panels_count: int = Field(0, ge=0)
    failed_indices: List[int] = Field(default_factory=list)
    shaded_indices: List[int] = Field(default_factory=list)
    effective_capacity_ratio: float = Field(1.0, ge=0.0, le=1.0)


class PlatformTelemetryMessage(BaseMQTTMessage):
    platform_id: str = Field(..., description="Platform identifier (PLATFORM_A, B, C, D)")
    platform_index: int = Field(0, ge=0, le=3)
    total_modules: int = Field(50, ge=1)
    working_modules: int = Field(50, ge=0)
    failed_modules: int = Field(0, ge=0)
    shaded_modules: int = Field(0, ge=0)
    dc_power_kw: float = Field(0.0, ge=0.0)
    status: str = Field("nominal", description="nominal, failed_panels, shaded")


class InverterTelemetryMessage(BaseMQTTMessage):
    inverter_id: str = Field("INV_001", description="Inverter identifier")
    rated_capacity_kw: float = Field(100.0, gt=0.0)
    dc_input_power_kw: float = Field(..., ge=0.0)
    ac_output_power_kw: float = Field(..., ge=0.0)
    efficiency: float = Field(..., ge=0.0, le=1.0)
    efficiency_pct: float = Field(..., ge=0.0, le=100.0)
    is_clipping: bool = False
    is_operating: bool = True
    is_tripped: bool = False
    tripped_reason: str = ""


class FaultEventMessage(BaseMQTTMessage):
    event_id: str = Field(..., description="Unique fault event identifier")
    event_type: str = Field(..., description="panel_failure, partial_shading, inverter_trip, sensor_malfunction, clear_faults")
    severity: Literal["INFO", "WARNING", "CRITICAL"] = "INFO"
    affected_component: str = Field("ARRAY", description="Component or platform affected")
    details: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class FarmStatusMessage(BaseMQTTMessage):
    operational_status: Literal["ONLINE", "OFFLINE", "DEGRADED", "FAULT", "STANDBY"]
    active_alerts_count: int = Field(0, ge=0)
    heartbeat_seq: int = Field(0, ge=0)
    uptime_seconds: float = Field(0.0, ge=0.0)


class SystemStatusMessage(BaseMQTTMessage):
    simulation_status: Literal["RUNNING", "STOPPED", "PAUSED", "RESET"] = "RUNNING"
    installed_capacity_kw: float = Field(100.0, gt=0.0)
    total_panels: int = Field(200, ge=1)
    elapsed_seconds: float = Field(0.0, ge=0.0)
    uptime_seconds: float = Field(0.0, ge=0.0)
    heartbeat_seq: int = Field(0, ge=0)
    active_faults_count: int = Field(0, ge=0)


class TwinStateMessage(BaseMQTTMessage):
    twin_status: Literal["ONLINE", "STALE_TELEMETRY", "SYNCING", "FAULT", "DISCONNECTED"]
    generation_kw: float = Field(..., ge=0.0)
    irradiance_w_m2: float = Field(..., ge=0.0)
    cell_temperature_c: float
    water_temperature_c: float
    active_alerts: int = Field(0, ge=0)
    stale_duration_seconds: float = Field(0.0, ge=0.0)
    sync_latency_ms: float = Field(0.0, ge=0.0)
    last_physical_timestamp: str


class AlertMessage(BaseMQTTMessage):
    alert_id: str
    category: Literal["ENVIRONMENTAL", "ELECTRICAL", "COMMUNICATION", "THERMAL", "EQUIPMENT"]
    severity: Literal["INFO", "WARNING", "CRITICAL"]
    condition: str
    expected_value: str
    observed_value: str
    message: str


class DecisionMessage(BaseMQTTMessage):
    decision_id: str
    event_category: str
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    observed_condition: str
    expected_condition: str
    reason: str
    recommended_action: str
