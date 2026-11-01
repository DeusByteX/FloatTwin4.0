"""
FloatTwin 4.0 - MQTT Message Schemas and Validation Models.
Enforces strict JSON schema validation across the MQTT topic namespace.
"""
from typing import Optional, Literal
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class BaseMQTTMessage(BaseModel):
    farm_id: str = Field(..., description="Unique PV farm asset identifier")
    asset_id: str = Field(..., description="Component asset identifier")
    timestamp: str = Field(..., description="ISO 8601 UTC timestamp")
    simulation_run_id: str = Field(..., description="Identifier of the simulation run")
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
    cooling_offset_c: float = Field(..., ge=0.0, le=25.0)
    cooling_mode: str = "floating"
    dc_power_kw: float = Field(..., ge=0.0, le=200.0)
    dc_voltage_v: float = Field(..., ge=0.0, le=1500.0)
    dc_current_a: float = Field(..., ge=0.0, le=300.0)
    ac_output_power_kw: float = Field(..., ge=0.0, le=150.0)
    inverter_efficiency: float = Field(..., ge=0.0, le=1.0)
    is_clipping: bool = False
    cumulative_energy_kwh: float = Field(..., ge=0.0)
    expected_dc_power_kw: float = Field(..., ge=0.0)
    power_deficit_kw: float = Field(..., ge=0.0)
    performance_ratio: float = Field(..., ge=0.0, le=1.0)


class FarmStatusMessage(BaseMQTTMessage):
    operational_status: Literal["ONLINE", "OFFLINE", "DEGRADED", "FAULT", "STANDBY"]
    active_alerts_count: int = Field(0, ge=0)
    heartbeat_seq: int = Field(0, ge=0)
    uptime_seconds: float = Field(0.0, ge=0.0)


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
