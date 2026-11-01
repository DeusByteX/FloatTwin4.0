"""
FloatTwin 4.0 - Digital Twin State Machine and Freshness Manager.
Maintains state synchronization, high-water mark timestamp enforcement,
stale-data detection, and state transition logging.
"""
from datetime import datetime, timezone
from typing import Optional
from config.loader import SimulationConfig, load_simulation_config
from digital_twin.twin_model import (
    DigitalTwinState,
    StateTransitionRecord,
)
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
)
from utils.logger import setup_logger

logger = setup_logger("state_manager")


class DigitalTwinStateManager:
    """
    Core state machine managing virtual synchronized state for the floating solar farm.
    Guarantees out-of-order rejection and telemetry staleness tracking.
    """

    def __init__(self, config: Optional[SimulationConfig] = None):
        self.config = config or load_simulation_config()
        self.stale_timeout_s = self.config.anomaly_thresholds.stale_data_timeout_seconds
        self.state = DigitalTwinState(farm_id=self.config.farm.farm_id)

    def transition_status(self, new_status: str, reason: str):
        """Transitions operational status and logs record if status changed."""
        if self.state.twin_status != new_status:
            rec = StateTransitionRecord(
                timestamp=datetime.now(timezone.utc).isoformat(),
                previous_status=self.state.twin_status,
                new_status=new_status,
                reason=reason,
            )
            self.state.state_transitions.append(rec)
            logger.info(f"Twin status changed: {rec.previous_status} -> {new_status} (Reason: {reason})")
            self.state.twin_status = new_status

    def parse_iso(self, ts_str: str) -> datetime:
        return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))

    def update_environment(self, msg: EnvironmentalTelemetryMessage) -> bool:
        """Updates environmental state with high-water mark timestamp guard."""
        msg_time = self.parse_iso(msg.timestamp)

        # High-water mark protection: reject out-of-order stale telemetry
        if self.state.last_physical_timestamp and msg_time < self.state.last_physical_timestamp:
            self.state.rejected_stale_count += 1
            logger.warning(
                f"Rejected out-of-order environmental telemetry: msg_time={msg.timestamp} < last={self.state.last_physical_timestamp.isoformat()}"
            )
            return False

        now = datetime.now(timezone.utc)
        self.state.environment.irradiance_w_m2 = msg.solar_irradiance_w_m2
        self.state.environment.ambient_temp_c = msg.ambient_temperature_c
        self.state.environment.water_temp_c = msg.water_temperature_c
        self.state.environment.relative_humidity_pct = msg.relative_humidity_pct
        self.state.environment.wind_speed_m_s = msg.wind_speed_m_s
        self.state.environment.last_updated = now

        self.state.last_physical_timestamp = msg_time
        self.state.last_twin_update = now
        self.state.total_telemetry_points += 1

        # Check if we were in STALE or SYNCING mode, restore to ONLINE
        if self.state.twin_status in ("STALE_TELEMETRY", "SYNCING", "DISCONNECTED"):
            self.transition_status("ONLINE", "Fresh environmental telemetry received")

        return True

    def update_electrical(self, msg: ElectricalTelemetryMessage) -> bool:
        """Updates electrical virtual state with high-water mark guard."""
        msg_time = self.parse_iso(msg.timestamp)

        if self.state.last_physical_timestamp and msg_time < self.state.last_physical_timestamp:
            self.state.rejected_stale_count += 1
            logger.warning(f"Rejected out-of-order electrical telemetry: msg_time={msg.timestamp}")
            return False

        now = datetime.now(timezone.utc)
        elec = self.state.electrical
        elec.dc_power_kw = msg.dc_power_kw
        elec.dc_voltage_v = msg.dc_voltage_v
        elec.dc_current_a = msg.dc_current_a
        elec.ac_power_kw = msg.ac_output_power_kw
        elec.cell_temp_c = msg.cell_temperature_c
        elec.cooling_offset_c = msg.cooling_offset_c
        elec.cooling_mode = msg.cooling_mode
        elec.inverter_efficiency = msg.inverter_efficiency
        elec.is_clipping = msg.is_clipping
        elec.cumulative_energy_kwh = msg.cumulative_energy_kwh
        elec.expected_dc_power_kw = msg.expected_dc_power_kw
        elec.power_deficit_kw = msg.power_deficit_kw
        elec.performance_ratio = msg.performance_ratio
        elec.last_updated = now

        self.state.last_physical_timestamp = msg_time
        self.state.last_twin_update = now
        self.state.total_telemetry_points += 1

        if self.state.twin_status in ("STALE_TELEMETRY", "SYNCING", "DISCONNECTED"):
            self.transition_status("ONLINE", "Fresh electrical telemetry received")

        return True

    def check_staleness(self, current_time: Optional[datetime] = None) -> bool:
        """
        Evaluates data freshness watchdog.
        Returns True if telemetry is currently stale.
        """
        now = current_time or datetime.now(timezone.utc)
        if self.state.last_physical_timestamp is None:
            return False

        elapsed = (now - self.state.last_twin_update).total_seconds()
        if elapsed > self.stale_timeout_s:
            if self.state.twin_status != "STALE_TELEMETRY":
                self.transition_status(
                    "STALE_TELEMETRY",
                    f"No telemetry received for {elapsed:.1f}s (threshold={self.stale_timeout_s}s)",
                )
            return True
        return False

    def update_alert_count(self, count: int):
        self.state.active_alerts = count
        if count > 0 and self.state.twin_status == "ONLINE":
            self.transition_status("FAULT", f"{count} active fault alert(s) detected")
        elif count == 0 and self.state.twin_status == "FAULT":
            self.transition_status("ONLINE", "All active fault alerts cleared")
