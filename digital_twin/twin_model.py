"""
FloatTwin 4.0 - Digital Twin Virtual State Model & Asset Hierarchy.
Defines asset states, operational statuses, health metrics, and performance deviation models.
"""
from enum import Enum
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class AssetType(str, Enum):
    FARM = "farm"
    PLATFORM = "platform"
    PANEL = "panel"
    INVERTER = "inverter"
    SENSOR = "sensor"
    ELECTRICAL = "electrical"
    COMM = "comm"


class AssetStatus(str, Enum):
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    OFFLINE = "OFFLINE"
    STALE_DATA = "STALE DATA"


class DecisionSeverity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class DecisionStatus(str, Enum):
    ACTIVE = "ACTIVE"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"


class AssetState(BaseModel):
    """Universal state representation for every asset in the floating solar farm."""
    asset_id: str
    asset_type: AssetType
    parent_id: Optional[str] = None
    status: AssetStatus = AssetStatus.NORMAL
    health_score: float = Field(100.0, ge=0.0, le=100.0)
    health_reasons: List[str] = Field(default_factory=list)
    measurements: Dict[str, Any] = Field(default_factory=dict)
    active_faults: List[str] = Field(default_factory=list)
    comm_status: str = "CONNECTED"
    last_updated: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def update_health(self, score: float, reasons: Optional[List[str]] = None):
        self.health_score = max(0.0, min(100.0, round(score, 1)))
        if reasons is not None:
            self.health_reasons = reasons

        # Update status based on standard health thresholds
        if self.comm_status in ("STALE", "OFFLINE"):
            self.status = AssetStatus.STALE_DATA if self.comm_status == "STALE" else AssetStatus.OFFLINE
        elif self.health_score >= 75.0:
            self.status = AssetStatus.NORMAL
        elif self.health_score >= 50.0:
            self.status = AssetStatus.WARNING
        else:
            self.status = AssetStatus.CRITICAL


class DecisionRecord(BaseModel):
    """Explainable decision and predictive maintenance recommendation."""
    decision_id: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    affected_asset: str
    severity: DecisionSeverity
    detected_condition: str
    supporting_measurements: Dict[str, Any] = Field(default_factory=dict)
    recommended_action: str
    reason: str
    confidence: float = 1.0  # Rule-based deterministic certainty
    status: DecisionStatus = DecisionStatus.ACTIVE


class TwinEventRecord(BaseModel):
    """Chronological event record for audit logs and lifecycle tracking."""
    event_id: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    event_type: str  # STATE_CHANGE, FAULT_DETECTED, FAULT_CLEARED, HEALTH_CHANGE, DECISION_GENERATED, COMM_FAILURE
    asset_id: str
    severity: str = "INFO"
    description: str
    details: Dict[str, Any] = Field(default_factory=dict)


class PerformanceDeviation(BaseModel):
    """Analytical deviation between expected physical yield and observed telemetry."""
    expected_dc_power_kw: float = 0.0
    actual_dc_power_kw: float = 0.0
    expected_ac_power_kw: float = 0.0
    actual_ac_power_kw: float = 0.0
    power_deficit_kw: float = 0.0
    power_deficit_pct: float = 0.0
    performance_ratio: float = 0.0
    platform_deviations: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    shading_loss_kw: float = 0.0
    panel_failure_loss_kw: float = 0.0
    thermal_derate_kw: float = 0.0
    inverter_loss_kw: float = 0.0
    unexplained_residual_kw: float = 0.0


# Legacy dataclass compatibility for existing Step 2 & 3 modules
from dataclasses import dataclass, field


@dataclass
class VirtualEnvironmentalState:
    irradiance_w_m2: float = 0.0
    ambient_temp_c: float = 25.0
    water_temp_c: float = 22.0
    relative_humidity_pct: float = 50.0
    wind_speed_m_s: float = 3.0
    last_updated: Optional[datetime] = None


@dataclass
class VirtualElectricalState:
    dc_power_kw: float = 0.0
    dc_voltage_v: float = 0.0
    dc_current_a: float = 0.0
    ac_power_kw: float = 0.0
    cell_temp_c: float = 25.0
    cooling_offset_c: float = 0.0
    cooling_mode: str = "floating"
    inverter_efficiency: float = 0.0
    is_clipping: bool = False
    cumulative_energy_kwh: float = 0.0
    expected_dc_power_kw: float = 0.0
    power_deficit_kw: float = 0.0
    performance_ratio: float = 0.0
    last_updated: Optional[datetime] = None


@dataclass
class StateTransitionRecord:
    timestamp: str
    previous_status: str
    new_status: str
    reason: str


@dataclass
class DigitalTwinState:
    farm_id: str
    twin_status: str = "SYNCING"  # ONLINE, STALE_TELEMETRY, SYNCING, FAULT, DISCONNECTED
    environment: VirtualEnvironmentalState = field(default_factory=VirtualEnvironmentalState)
    electrical: VirtualElectricalState = field(default_factory=VirtualElectricalState)
    active_alerts: int = 0
    total_telemetry_points: int = 0
    rejected_stale_count: int = 0
    last_physical_timestamp: Optional[datetime] = None
    last_twin_update: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    sync_latency_ms: float = 0.0
    state_transitions: List[StateTransitionRecord] = field(default_factory=list)

    def to_summary_dict(self) -> Dict[str, Any]:
        """Returns JSON-compatible summary dictionary matching Section 9 specification."""
        return {
            "farm_id": self.farm_id,
            "twin_status": self.twin_status,
            "generation_kw": round(self.electrical.ac_power_kw, 2),
            "dc_power_kw": round(self.electrical.dc_power_kw, 2),
            "irradiance_w_m2": round(self.environment.irradiance_w_m2, 2),
            "cell_temperature_c": round(self.electrical.cell_temp_c, 2),
            "water_temperature_c": round(self.environment.water_temp_c, 2),
            "cooling_offset_c": round(self.electrical.cooling_offset_c, 2),
            "performance_ratio": round(self.electrical.performance_ratio, 4),
            "cumulative_energy_kwh": round(self.electrical.cumulative_energy_kwh, 2),
            "active_alerts": self.active_alerts,
            "sync_latency_ms": round(self.sync_latency_ms, 2),
            "last_physical_timestamp": (
                self.last_physical_timestamp.isoformat() if self.last_physical_timestamp else None
            ),
            "last_update": self.last_twin_update.isoformat(),
        }
