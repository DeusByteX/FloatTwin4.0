"""
FloatTwin 4.0 - Centralized Digital Twin State Manager.
Maintains the complete virtual representation of the 100 kWp floating solar PV farm,
including all 200 modules, 4 floating platforms, central inverters, sensors,
health assessments, and active cyber-physical faults.
"""
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
import uuid

from config.loader import SimulationConfig, load_simulation_config
from digital_twin.twin_model import (
    AssetType,
    AssetStatus,
    AssetState,
    DecisionRecord,
    TwinEventRecord,
    PerformanceDeviation,
    DigitalTwinState,
    StateTransitionRecord,
)
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    PanelTelemetryMessage,
    PlatformTelemetryMessage,
    InverterTelemetryMessage,
    FaultEventMessage,
    SystemStatusMessage,
)
from utils.logger import setup_logger

logger = setup_logger("state_manager")


class DigitalTwinStateManager:
    """
    Centralized State Manager for FloatTwin 4.0.
    Maintains hierarchical virtual asset models synchronized with real-time physical telemetry.
    """

    def __init__(self, config: Optional[SimulationConfig] = None):
        self.config = config or load_simulation_config()
        self.farm_id = self.config.farm.farm_id
        self.stale_timeout_s = getattr(self.config.anomaly_thresholds, "stale_data_timeout_seconds", 10.0)

        # Legacy state compatibility
        self.state = DigitalTwinState(farm_id=self.farm_id)

        # Hierarchical Asset Registry
        self.assets: Dict[str, AssetState] = {}
        self.active_faults: Dict[str, Dict[str, Any]] = {}
        self.events_history: List[TwinEventRecord] = []
        self.decisions_history: List[DecisionRecord] = []
        self._max_history = 1000

        self._initialize_assets()

    def _initialize_assets(self):
        """Builds initial asset tree: Farm -> 4 Platforms -> 200 Modules + Inverter + Sensors."""
        now_iso = datetime.now(timezone.utc).isoformat()

        # 1. Farm Root Asset
        self.assets[self.farm_id] = AssetState(
            asset_id=self.farm_id,
            asset_type=AssetType.FARM,
            parent_id=None,
            status=AssetStatus.NORMAL,
            health_score=100.0,
            health_reasons=["All subsystems reporting nominal operation."],
            measurements={
                "installed_capacity_kw": 100.0,
                "total_panels": 200,
                "ac_power_kw": 0.0,
                "dc_power_kw": 0.0,
                "energy_kwh": 0.0,
                "performance_ratio": 0.0,
            },
            last_updated=now_iso,
        )

        # 2. Four Floating Platforms (A, B, C, D)
        platform_names = ["PLATFORM_A", "PLATFORM_B", "PLATFORM_C", "PLATFORM_D"]
        for p_idx, p_id in enumerate(platform_names):
            self.assets[p_id] = AssetState(
                asset_id=p_id,
                asset_type=AssetType.PLATFORM,
                parent_id=self.farm_id,
                status=AssetStatus.NORMAL,
                health_score=100.0,
                health_reasons=["Platform pontoon structural and electrical integrity nominal."],
                measurements={
                    "platform_index": p_idx,
                    "total_modules": 50,
                    "working_modules": 50,
                    "failed_modules": 0,
                    "shaded_modules": 0,
                    "dc_power_kw": 0.0,
                    "water_temperature_c": 22.0,
                    "tilt_angle_deg": 12.0,
                },
                last_updated=now_iso,
            )

        # 3. 200 Solar Panels (PANEL_001 to PANEL_200)
        for i in range(200):
            panel_id = f"PANEL_{i+1:03d}"
            p_letter = chr(ord('A') + (i // 50))
            platform_id = f"PLATFORM_{p_letter}"
            self.assets[panel_id] = AssetState(
                asset_id=panel_id,
                asset_type=AssetType.PANEL,
                parent_id=platform_id,
                status=AssetStatus.NORMAL,
                health_score=100.0,
                health_reasons=["Panel operational at standard STC specifications."],
                measurements={
                    "index": i,
                    "rated_wp": 500.0,
                    "operating_dc_power_w": 0.0,
                    "cell_temperature_c": 25.0,
                    "shade_factor": 0.0,
                    "is_failed": False,
                },
                last_updated=now_iso,
            )

        # 4. Central Inverter (INV_001)
        self.assets["INV_001"] = AssetState(
            asset_id="INV_001",
            asset_type=AssetType.INVERTER,
            parent_id=self.farm_id,
            status=AssetStatus.NORMAL,
            health_score=100.0,
            health_reasons=["Central inverter grid synchronization active and nominal."],
            measurements={
                "rated_capacity_kw": 100.0,
                "dc_input_power_kw": 0.0,
                "ac_output_power_kw": 0.0,
                "efficiency": 0.96,
                "is_clipping": False,
                "is_tripped": False,
            },
            last_updated=now_iso,
        )

        # 5. Environmental Sensor (ENV_01)
        self.assets["ENV_01"] = AssetState(
            asset_id="ENV_01",
            asset_type=AssetType.SENSOR,
            parent_id=self.farm_id,
            status=AssetStatus.NORMAL,
            health_score=100.0,
            health_reasons=["Pyranometer and weather instrumentation calibrated."],
            measurements={
                "solar_irradiance_w_m2": 0.0,
                "ambient_temperature_c": 25.0,
                "water_temperature_c": 22.0,
                "relative_humidity_pct": 50.0,
                "wind_speed_m_s": 3.0,
            },
            last_updated=now_iso,
        )

        # 6. Electrical Power Subsystem (ELEC_01)
        self.assets["ELEC_01"] = AssetState(
            asset_id="ELEC_01",
            asset_type=AssetType.ELECTRICAL,
            parent_id=self.farm_id,
            status=AssetStatus.NORMAL,
            health_score=100.0,
            health_reasons=["DC string voltage and array currents balanced."],
            measurements={
                "dc_voltage_v": 0.0,
                "dc_current_a": 0.0,
                "dc_power_kw": 0.0,
                "ac_power_kw": 0.0,
                "cell_temperature_c": 25.0,
                "cooling_offset_c": 0.0,
                "performance_ratio": 0.0,
            },
            last_updated=now_iso,
        )

        # 7. Communications Subsystem (COMM_01)
        self.assets["COMM_01"] = AssetState(
            asset_id="COMM_01",
            asset_type=AssetType.COMM,
            parent_id=self.farm_id,
            status=AssetStatus.NORMAL,
            health_score=100.0,
            health_reasons=["MQTT and WebSocket telemetry transport pipelines active."],
            measurements={
                "mqtt_connected": True,
                "stale_duration_seconds": 0.0,
                "total_telemetry_points": 0,
            },
            last_updated=now_iso,
        )

    # -------------------------------------------------------------------------
    # State Synchronization Methods (High-Water Mark + Validation)
    # -------------------------------------------------------------------------

    def parse_iso(self, ts_str: str) -> datetime:
        return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))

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

            self.record_event(
                event_type="STATE_CHANGE",
                asset_id=self.farm_id,
                severity="INFO" if new_status in ("ONLINE", "NORMAL") else "WARNING",
                description=f"Farm twin status transitioned to {new_status}: {reason}",
                details={"previous_status": rec.previous_status, "new_status": new_status},
            )

    def record_event(
        self,
        event_type: str,
        asset_id: str,
        severity: str,
        description: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> TwinEventRecord:
        """Records an event into persistent chronological history."""
        rec = TwinEventRecord(
            event_id=f"EVT_{uuid.uuid4().hex[:8].upper()}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            event_type=event_type,
            asset_id=asset_id,
            severity=severity,
            description=description,
            details=details or {},
        )
        self.events_history.append(rec)
        if len(self.events_history) > self._max_history:
            self.events_history.pop(0)
        return rec

    def record_decision(self, decision: DecisionRecord):
        """Appends a new actionable recommendation to decision history."""
        self.decisions_history.append(decision)
        if len(self.decisions_history) > self._max_history:
            self.decisions_history.pop(0)

        # Also emit a twin event for decision audit trail
        self.record_event(
            event_type="DECISION_GENERATED",
            asset_id=decision.affected_asset,
            severity=decision.severity.value,
            description=f"Actionable Recommendation [{decision.severity.value}]: {decision.recommended_action}",
            details={
                "decision_id": decision.decision_id,
                "detected_condition": decision.detected_condition,
                "reason": decision.reason,
                "supporting_measurements": decision.supporting_measurements,
            },
        )

    def update_environment(self, msg: EnvironmentalTelemetryMessage) -> bool:
        """Updates environmental state with high-water mark timestamp guard."""
        try:
            msg_time = self.parse_iso(msg.timestamp)
        except Exception:
            return False

        if self.state.last_physical_timestamp and msg_time < self.state.last_physical_timestamp:
            self.state.rejected_stale_count += 1
            return False

        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()

        # Update legacy model
        env = self.state.environment
        env.irradiance_w_m2 = msg.solar_irradiance_w_m2
        env.ambient_temp_c = msg.ambient_temperature_c
        env.water_temp_c = msg.water_temperature_c
        env.relative_humidity_pct = msg.relative_humidity_pct
        env.wind_speed_m_s = msg.wind_speed_m_s
        env.last_updated = now

        self.state.last_physical_timestamp = msg_time
        self.state.last_twin_update = now
        self.state.total_telemetry_points += 1

        # Update Asset: ENV_01
        env_asset = self.assets["ENV_01"]
        env_asset.comm_status = "CONNECTED"
        env_asset.last_updated = now_iso
        env_asset.measurements = {
            "solar_irradiance_w_m2": msg.solar_irradiance_w_m2,
            "ambient_temperature_c": msg.ambient_temperature_c,
            "water_temperature_c": msg.water_temperature_c,
            "relative_humidity_pct": msg.relative_humidity_pct,
            "wind_speed_m_s": msg.wind_speed_m_s,
        }

        # Validate physics bounds
        if msg.solar_irradiance_w_m2 < 0.0 or msg.solar_irradiance_w_m2 > 1500.0:
            env_asset.update_health(20.0, [f"Irradiance reading out of physical bounds: {msg.solar_irradiance_w_m2} W/m²"])
        else:
            env_asset.update_health(100.0, ["Environmental telemetry reading within expected bounds."])

        # Restore status if previously STALE
        if self.state.twin_status in ("STALE_TELEMETRY", "SYNCING", "DISCONNECTED"):
            self.transition_status("ONLINE", "Fresh environmental telemetry received")

        return True

    def update_electrical(self, msg: ElectricalTelemetryMessage) -> bool:
        """Updates electrical virtual state with high-water mark guard."""
        try:
            msg_time = self.parse_iso(msg.timestamp)
        except Exception:
            return False

        if self.state.last_physical_timestamp and msg_time < self.state.last_physical_timestamp:
            self.state.rejected_stale_count += 1
            return False

        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()

        # Update legacy model
        elec = self.state.electrical
        elec.dc_power_kw = msg.dc_power_kw
        elec.dc_voltage_v = msg.dc_voltage_v
        elec.dc_current_a = msg.dc_current_a
        elec.ac_power_kw = msg.ac_output_power_kw
        elec.cell_temp_c = msg.cell_temperature_c
        elec.cooling_offset_c = msg.cooling_offset_c
        elec.cooling_mode = getattr(msg, "cooling_mode", "floating")
        elec.inverter_efficiency = msg.inverter_efficiency
        elec.is_clipping = getattr(msg, "is_clipping", False)
        elec.cumulative_energy_kwh = msg.cumulative_energy_kwh
        elec.expected_dc_power_kw = getattr(msg, "expected_dc_power_kw", msg.dc_power_kw)
        elec.power_deficit_kw = getattr(msg, "instantaneous_power_deficit_kw", 0.0)
        elec.performance_ratio = msg.performance_ratio
        elec.last_updated = now

        self.state.last_physical_timestamp = msg_time
        self.state.last_twin_update = now
        self.state.total_telemetry_points += 1

        # Update Asset: ELEC_01
        elec_asset = self.assets["ELEC_01"]
        elec_asset.comm_status = "CONNECTED"
        elec_asset.last_updated = now_iso
        elec_asset.measurements = {
            "dc_voltage_v": msg.dc_voltage_v,
            "dc_current_a": msg.dc_current_a,
            "dc_power_kw": msg.dc_power_kw,
            "ac_power_kw": msg.ac_output_power_kw,
            "cell_temperature_c": msg.cell_temperature_c,
            "cooling_offset_c": msg.cooling_offset_c,
            "inverter_efficiency": msg.inverter_efficiency,
            "cumulative_energy_kwh": msg.cumulative_energy_kwh,
            "performance_ratio": msg.performance_ratio,
            "power_deficit_kw": elec.power_deficit_kw,
        }

        # Check cell temperature anomaly
        if msg.cell_temperature_c >= 65.0:
            elec_asset.update_health(
                45.0 if msg.cell_temperature_c < 75.0 else 15.0,
                [f"Abnormally high panel cell temperature: {msg.cell_temperature_c:.1f} °C (Threshold: 65.0 °C)"],
            )
        else:
            elec_asset.update_health(98.0, ["Electrical telemetry and operating voltages nominal."])

        # Update Farm Root Asset
        farm_asset = self.assets[self.farm_id]
        farm_asset.last_updated = now_iso
        farm_asset.measurements.update({
            "ac_power_kw": msg.ac_output_power_kw,
            "dc_power_kw": msg.dc_power_kw,
            "energy_kwh": msg.cumulative_energy_kwh,
            "performance_ratio": msg.performance_ratio,
        })

        if self.state.twin_status in ("STALE_TELEMETRY", "SYNCING", "DISCONNECTED"):
            self.transition_status("ONLINE", "Fresh electrical telemetry received")

        self._recalculate_farm_health()
        return True

    def update_platforms(self, msg: PlatformTelemetryMessage) -> bool:
        """Updates individual floating platform subarray state and propagates health."""
        p_id = msg.platform_id
        if p_id not in self.assets:
            return False

        now_iso = datetime.now(timezone.utc).isoformat()
        platform_asset = self.assets[p_id]
        platform_asset.comm_status = "CONNECTED"
        platform_asset.last_updated = now_iso
        platform_asset.measurements.update({
            "total_modules": msg.total_modules,
            "working_modules": msg.working_modules,
            "failed_modules": msg.failed_modules,
            "shaded_modules": msg.shaded_modules,
            "shade_factor": getattr(msg, "shade_factor", 0.0),
            "dc_power_kw": msg.dc_power_kw,
            "water_temperature_c": getattr(msg, "water_temperature_c", 22.0),
            "status": msg.status,
        })

        # Calculate platform health based on working modules, shading, and power
        reasons = []
        health = 100.0

        if msg.failed_modules > 0:
            pct_failed = (msg.failed_modules / msg.total_modules) * 100.0
            health -= (pct_failed * 1.5)
            reasons.append(f"{msg.failed_modules} module(s) failed on {p_id}.")

        if msg.shaded_modules > 0:
            pct_shaded = (msg.shaded_modules / msg.total_modules) * 100.0
            health -= (pct_shaded * 0.7)
            reasons.append(f"{msg.shaded_modules} module(s) partially shaded on {p_id}.")

        if msg.status == "faulted":
            health = min(health, 20.0)
            reasons.append(f"{p_id} marked as FAULTED.")
        elif msg.status == "shaded":
            health = min(health, 70.0)

        if not reasons:
            reasons.append(f"{p_id} operating nominally with full module generation.")

        platform_asset.update_health(health, reasons)
        self._recalculate_farm_health()
        return True

    def update_inverter(self, msg: InverterTelemetryMessage) -> bool:
        """Updates central inverter telemetry and evaluates protective trips."""
        inv_asset = self.assets["INV_001"]
        now_iso = datetime.now(timezone.utc).isoformat()
        inv_asset.comm_status = "CONNECTED"
        inv_asset.last_updated = now_iso
        inv_asset.measurements.update({
            "rated_capacity_kw": msg.rated_capacity_kw,
            "dc_input_power_kw": msg.dc_input_power_kw,
            "ac_output_power_kw": msg.ac_output_power_kw,
            "efficiency": msg.efficiency,
            "is_clipping": msg.is_clipping,
            "is_tripped": msg.is_tripped,
        })

        if msg.is_tripped:
            inv_asset.update_health(0.0, ["Protective inverter trip active! AC power delivery isolated to 0 kW."])
            inv_asset.active_faults = ["INVERTER_TRIP"]
        elif msg.efficiency < 0.88 and msg.dc_input_power_kw > 15.0:
            inv_asset.update_health(50.0, [f"Inverter conversion efficiency degraded: {msg.efficiency*100:.1f}% (Expected >= 88%)."])
            inv_asset.active_faults = ["EFFICIENCY_DEGRADED"]
        else:
            inv_asset.update_health(98.0, ["Inverter operating within high conversion efficiency nominal band."])
            inv_asset.active_faults = []

        self._recalculate_farm_health()
        return True

    def update_panel_state(
        self,
        panel_idx: int,
        is_failed: bool,
        shade_factor: float = 0.0,
        measured_w: float = 0.0,
    ) -> bool:
        """Updates individual solar module state (indices 0 to 199)."""
        panel_id = f"PANEL_{panel_idx+1:03d}"
        if panel_id not in self.assets:
            return False

        panel_asset = self.assets[panel_id]
        now_iso = datetime.now(timezone.utc).isoformat()
        panel_asset.last_updated = now_iso
        panel_asset.measurements.update({
            "is_failed": is_failed,
            "shade_factor": shade_factor,
            "operating_dc_power_w": measured_w,
        })

        reasons = []
        if is_failed:
            panel_asset.active_faults = ["PANEL_FAILURE"]
            panel_asset.update_health(0.0, ["Open-circuit panel fault: 0 W power output."])
        elif shade_factor > 0.0:
            panel_asset.active_faults = ["PARTIAL_SHADING"]
            score = max(20.0, 100.0 * (1.0 - shade_factor))
            panel_asset.update_health(score, [f"Partial shading derating module output by {shade_factor*100:.0f}%."])
        else:
            panel_asset.active_faults = []
            panel_asset.update_health(100.0, ["Module healthy at full rated capacity."])

        return True

    def sync_from_simulation_fault_manager(self, fault_manager: Any, telemetry: Any):
        """
        Synchronizes all 200 individual panels, 4 platforms, and inverters
        directly from the physical simulation fault manager and observation frame.
        """
        failed_indices = getattr(fault_manager.panel_failure, "failed_panel_indices", set())
        shaded_indices = getattr(fault_manager.partial_shading, "shaded_panel_indices", set())
        shade_factor = getattr(fault_manager.partial_shading, "shade_factor", 0.5)
        inverter_tripped = getattr(fault_manager.inverter_failure, "is_tripped", False)
        trip_reason = getattr(fault_manager.inverter_failure, "tripped_reason", "IGBT Over-Temperature Trip")

        # 1. Update 200 panels
        for i in range(200):
            is_failed = i in failed_indices
            is_shaded = i in shaded_indices
            mod_shade_factor = shade_factor if is_shaded else 0.0
            p_idx = i // 50
            plat = telemetry.platforms[p_idx] if hasattr(telemetry, "platforms") and p_idx < len(telemetry.platforms) else None
            plat_power_w = (plat.dc_power_kw * 1000.0) if plat else (telemetry.dc_power_kw * 1000.0 / 4.0)
            active_in_plat = max(1, 50 - len([idx for idx in failed_indices if idx // 50 == p_idx]))
            mod_w = 0.0 if is_failed else (plat_power_w / active_in_plat)
            self.update_panel_state(i, is_failed, mod_shade_factor, measured_w=round(mod_w, 1))

        # 2. Update 4 Platforms
        plat_list = getattr(telemetry, "platform_sections", getattr(telemetry, "platforms", []))
        for p_idx, plat in enumerate(plat_list):
            if isinstance(plat, dict):
                p_id = plat.get("platform_id")
                w_mods = plat.get("working_modules", 50)
                f_mods = plat.get("failed_modules", 0)
                s_mods = plat.get("shaded_modules", 0)
                p_kw = plat.get("dc_power_kw", 0.0)
                p_status = plat.get("status", "nominal")
            else:
                p_id = getattr(plat, "platform_id")
                w_mods = getattr(plat, "working_modules", 50)
                f_mods = getattr(plat, "failed_modules", 0)
                s_mods = getattr(plat, "shaded_modules", 0)
                p_kw = getattr(plat, "dc_power_kw", 0.0)
                p_status = getattr(plat, "status", "nominal")

            if p_id in self.assets:
                p_asset = self.assets[p_id]
                p_asset.measurements.update({
                    "working_modules": w_mods,
                    "failed_modules": f_mods,
                    "shaded_modules": s_mods,
                    "dc_power_kw": p_kw,
                    "status": p_status,
                })
                reasons = []
                health = 100.0
                if f_mods > 0:
                    health -= (f_mods / 50.0) * 100.0
                    reasons.append(f"{f_mods} failed modules detected.")
                if s_mods > 0:
                    health -= (s_mods / 50.0) * 50.0
                    reasons.append(f"{s_mods} modules undergoing partial shading.")
                if p_status == "faulted":
                    health = min(health, 20.0)
                elif p_status == "shaded":
                    health = min(health, 70.0)
                if not reasons:
                    reasons.append("Platform modules operational.")
                p_asset.update_health(health, reasons)

        # 3. Update Inverter
        eff_pct = telemetry.inverter_efficiency_pct if hasattr(telemetry, "inverter_efficiency_pct") else 96.0
        eff = eff_pct / 100.0
        self.update_inverter(InverterTelemetryMessage(
            farm_id=self.farm_id,
            inverter_id="INV_001",
            timestamp=telemetry.timestamp,
            rated_capacity_kw=100.0,
            dc_input_power_kw=telemetry.dc_power_kw,
            ac_output_power_kw=telemetry.ac_power_kw,
            efficiency=eff,
            efficiency_pct=eff_pct,
            is_clipping=telemetry.is_clipping,
            is_tripped=inverter_tripped,
            tripped_reason=trip_reason if inverter_tripped else "",
        ))

        # 4. Update Active Faults Registry
        self.active_faults.clear()
        if failed_indices:
            self.active_faults["PANEL_FAILURE"] = {
                "event_type": "PANEL_FAILURE",
                "count": len(failed_indices),
                "panel_indices": list(failed_indices),
                "severity": "CRITICAL" if len(failed_indices) > 5 else "WARNING",
            }
        if shaded_indices:
            self.active_faults["PARTIAL_SHADING"] = {
                "event_type": "PARTIAL_SHADING",
                "count": len(shaded_indices),
                "panel_indices": list(shaded_indices),
                "shade_factor": shade_factor,
                "severity": "WARNING",
            }
        if inverter_tripped:
            self.active_faults["INVERTER_TRIP"] = {
                "event_type": "INVERTER_TRIP",
                "reason": trip_reason,
                "severity": "CRITICAL",
            }

        self.update_alert_count(len(self.active_faults))
        self._recalculate_farm_health()

    def update_fault(self, msg: FaultEventMessage):
        """Updates fault event status from MQTT."""
        now_iso = datetime.now(timezone.utc).isoformat()
        f_id = msg.event_id or f"FLT_{uuid.uuid4().hex[:6]}"

        if msg.is_active:
            self.active_faults[f_id] = {
                "event_id": f_id,
                "event_type": msg.event_type,
                "affected_component": msg.affected_component,
                "severity": msg.severity,
                "description": msg.description,
                "timestamp": msg.timestamp,
            }
            if msg.affected_component in self.assets:
                self.assets[msg.affected_component].active_faults.append(msg.event_type)

            self.record_event(
                event_type="FAULT_DETECTED",
                asset_id=msg.affected_component,
                severity=msg.severity,
                description=f"Fault detected [{msg.severity}]: {msg.description}",
                details={"event_id": f_id, "event_type": msg.event_type},
            )
        else:
            if f_id in self.active_faults:
                del self.active_faults[f_id]
            if msg.affected_component in self.assets:
                if msg.event_type in self.assets[msg.affected_component].active_faults:
                    self.assets[msg.affected_component].active_faults.remove(msg.event_type)

            self.record_event(
                event_type="FAULT_CLEARED",
                asset_id=msg.affected_component,
                severity="INFO",
                description=f"Fault cleared: {msg.event_type} on {msg.affected_component}",
                details={"event_id": f_id},
            )

        self.update_alert_count(len(self.active_faults))
        self._recalculate_farm_health()

    def _recalculate_farm_health(self):
        """
        Derives farm composite health score from constituent subsystems:
        Panels (35%), Platforms (25%), Inverter (25%), Sensor/Comms (15%).
        """
        # Panel aggregate health
        panel_assets = [a for a in self.assets.values() if a.asset_type == AssetType.PANEL]
        avg_panel_health = sum(p.health_score for p in panel_assets) / max(1, len(panel_assets))

        # Platform aggregate health
        platform_assets = [a for a in self.assets.values() if a.asset_type == AssetType.PLATFORM]
        avg_platform_health = sum(p.health_score for p in platform_assets) / max(1, len(platform_assets))

        # Inverter health
        inv_health = self.assets["INV_001"].health_score

        # Sensor & Comm health
        sensor_health = (self.assets["ENV_01"].health_score + self.assets["COMM_01"].health_score) / 2.0

        # Weighted composite
        composite = (
            (avg_panel_health * 0.35)
            + (avg_platform_health * 0.25)
            + (inv_health * 0.25)
            + (sensor_health * 0.15)
        )

        reasons = []
        if inv_health < 50.0:
            reasons.append("Inverter protective trip or severe conversion degradation active.")
        if avg_platform_health < 80.0:
            reasons.append("One or more floating platforms experiencing module failures or cloud shading.")
        if avg_panel_health < 90.0:
            failed_count = sum(1 for p in panel_assets if p.health_score == 0.0)
            if failed_count > 0:
                reasons.append(f"{failed_count} open-circuit failed panel(s) derating array.")
        if sensor_health < 80.0:
            reasons.append("Sensor or telemetry communication channels degraded.")

        if not reasons:
            reasons.append("All floating PV subsystems operating at peak nominal capacity.")

        farm_asset = self.assets[self.farm_id]
        farm_asset.update_health(composite, reasons)

    def check_staleness(self, current_time: Optional[datetime] = None) -> bool:
        """
        Watchdog: Checks if incoming telemetry has ceased past stale_timeout_s.
        Updates communication statuses and degrades health accordingly.
        """
        now = current_time or datetime.now(timezone.utc)
        if self.state.last_physical_timestamp is None:
            return False

        elapsed = (now - self.state.last_twin_update).total_seconds()
        is_stale = elapsed > self.stale_timeout_s

        if is_stale:
            if self.state.twin_status != "STALE_TELEMETRY":
                self.transition_status(
                    "STALE_TELEMETRY",
                    f"No telemetry received for {elapsed:.1f}s (threshold={self.stale_timeout_s}s)",
                )

            # Update communication assets
            comm_asset = self.assets["COMM_01"]
            comm_asset.comm_status = "STALE"
            comm_asset.update_health(20.0, [f"Telemetry stream interrupted for {elapsed:.1f}s"])

            env_asset = self.assets["ENV_01"]
            env_asset.comm_status = "STALE"
            env_asset.update_health(30.0, ["Meteorological telemetry stale."])

            elec_asset = self.assets["ELEC_01"]
            elec_asset.comm_status = "STALE"
            elec_asset.update_health(30.0, ["Electrical telemetry stale."])

            self._recalculate_farm_health()
            return True
        else:
            if self.assets["COMM_01"].comm_status == "STALE":
                self.assets["COMM_01"].comm_status = "CONNECTED"
                self.assets["COMM_01"].update_health(100.0, ["Telemetry connection healthy."])
                self._recalculate_farm_health()
            return False

    def update_alert_count(self, count: int):
        """Updates active alert counts on twin state."""
        self.state.active_alerts = count
        if count > 0 and self.state.twin_status == "ONLINE":
            self.transition_status("FAULT", f"{count} active fault alert(s) detected")
        elif count == 0 and self.state.twin_status == "FAULT":
            self.transition_status("ONLINE", "All active fault alerts cleared")

    # -------------------------------------------------------------------------
    # Query & Access Interfaces
    # -------------------------------------------------------------------------

    def get_asset(self, asset_id: str) -> Optional[AssetState]:
        return self.assets.get(asset_id)

    def get_all_assets(self, asset_type: Optional[AssetType] = None) -> List[AssetState]:
        if asset_type:
            return [a for a in self.assets.values() if a.asset_type == asset_type]
        return list(self.assets.values())

    def get_farm_state(self) -> Dict[str, Any]:
        """Returns comprehensive digital twin state payload."""
        farm_asset = self.assets[self.farm_id]
        summary = self.state.to_summary_dict()
        summary.update({
            "farm_health_score": farm_asset.health_score,
            "farm_status": farm_asset.status.value,
            "health_reasons": farm_asset.health_reasons,
            "active_faults": self.active_faults,
            "active_faults_count": len(self.active_faults),
            "asset_counts": {
                "total": len(self.assets),
                "panels": 200,
                "platforms": 4,
                "inverters": 1,
                "sensors": 1,
            },
            "platforms": [self.assets[f"PLATFORM_{p}"].dict() for p in ("A", "B", "C", "D")],
            "inverter": self.assets["INV_001"].dict(),
            "environment": self.assets["ENV_01"].dict(),
            "electrical": self.assets["ELEC_01"].dict(),
        })
        return summary

    def get_health_summary(self) -> Dict[str, Any]:
        """Returns health classification and breakdown across farm assets."""
        farm = self.assets[self.farm_id]
        score = farm.health_score

        if score >= 90.0:
            classification = "Excellent"
        elif score >= 75.0:
            classification = "Good"
        elif score >= 50.0:
            classification = "Warning"
        elif score >= 25.0:
            classification = "Poor"
        else:
            classification = "Critical"

        return {
            "farm_id": self.farm_id,
            "overall_health_score": score,
            "classification": classification,
            "status": farm.status.value,
            "reasons": farm.health_reasons,
            "subsystems": {
                "platforms": {p: self.assets[f"PLATFORM_{p}"].health_score for p in ("A", "B", "C", "D")},
                "inverter": self.assets["INV_001"].health_score,
                "environment_sensors": self.assets["ENV_01"].health_score,
                "communications": self.assets["COMM_01"].health_score,
            },
            "failed_panels_count": sum(1 for a in self.assets.values() if a.asset_type == AssetType.PANEL and a.health_score == 0.0),
            "shaded_panels_count": sum(1 for a in self.assets.values() if a.asset_type == AssetType.PANEL and 0.0 < a.health_score < 100.0),
        }

    def reset_twin(self):
        """Resets digital twin state back to baseline normal operating state."""
        self.state = DigitalTwinState(farm_id=self.farm_id)
        self.active_faults.clear()
        self._initialize_assets()
        self.record_event(
            event_type="STATE_CHANGE",
            asset_id=self.farm_id,
            severity="INFO",
            description="Digital twin state and asset models reset to baseline STC.",
        )
