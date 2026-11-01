"""
FloatTwin 4.0 - Digital Twin Virtual State Model.
Defines in-memory virtual asset state, derived metrics, and telemetry freshness.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional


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
