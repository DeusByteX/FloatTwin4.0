"""
FloatTwin 4.0 - Real-Time Explainable Decision-Making Engine & Performance Analytics.
Evaluates Digital Twin states against thermodynamic and electrical physical constraints.
Generates actionable predictive maintenance recommendations and performance deviation breakdowns.
"""
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import uuid

from config.loader import SimulationConfig, load_simulation_config
from digital_twin.twin_model import (
    AssetType,
    AssetStatus,
    DecisionRecord,
    DecisionSeverity,
    DecisionStatus,
    PerformanceDeviation,
)
from digital_twin.state_manager import DigitalTwinStateManager
from utils.logger import setup_logger

logger = setup_logger("decision_engine")


class RealTimeDecisionEngine:
    """
    Intelligent Rule-Based Decision Engine for FloatTwin 4.0.
    Evaluates real-time state for cyber-physical faults, thermal stresses,
    communication anomalies, and generation deficits, outputting explainable recommendations.
    """

    def __init__(self, config: Optional[SimulationConfig] = None):
        self.config = config or load_simulation_config()
        self.thresholds = self.config.anomaly_thresholds
        self.active_decisions: Dict[str, DecisionRecord] = {}
        self._seq = 0

    def evaluate_state(self, state_mgr: DigitalTwinStateManager) -> List[DecisionRecord]:
        """
        Comprehensive evaluation of the current Digital Twin state.
        Checks all 7 required scenarios and generates/updates decisions.
        """
        new_decisions: List[DecisionRecord] = []
        now_iso = datetime.now(timezone.utc).isoformat()
        farm_asset = state_mgr.assets.get(state_mgr.farm_id)
        env_asset = state_mgr.assets.get("ENV_01")
        elec_asset = state_mgr.assets.get("ELEC_01")
        inv_asset = state_mgr.assets.get("INV_001")
        comm_asset = state_mgr.assets.get("COMM_01")

        if not farm_asset or not env_asset or not elec_asset or not inv_asset:
            return []

        irradiance = env_asset.measurements.get("solar_irradiance_w_m2", 0.0)
        ambient_temp = env_asset.measurements.get("ambient_temperature_c", 25.0)
        water_temp = env_asset.measurements.get("water_temperature_c", 22.0)
        cell_temp = elec_asset.measurements.get("cell_temperature_c", 25.0)
        actual_dc_kw = elec_asset.measurements.get("dc_power_kw", 0.0)
        actual_ac_kw = elec_asset.measurements.get("ac_power_kw", 0.0)
        inverter_eff = inv_asset.measurements.get("efficiency", 0.96)
        inv_tripped = inv_asset.measurements.get("is_tripped", False)

        # ---------------------------------------------------------------------
        # SCENARIO 4: Inverter Protective Trip
        # ---------------------------------------------------------------------
        if inv_tripped:
            self._seq += 1
            dec = DecisionRecord(
                decision_id=f"DEC_INV_TRIP_{self._seq:04d}",
                timestamp=now_iso,
                affected_asset="INV_001",
                severity=DecisionSeverity.CRITICAL,
                detected_condition="Inverter protective trip is active; AC grid feed-in is completely isolated (0.0 kW).",
                supporting_measurements={
                    "is_tripped": True,
                    "dc_input_power_kw": actual_dc_kw,
                    "ac_output_power_kw": actual_ac_kw,
                    "rated_capacity_kw": inv_asset.measurements.get("rated_capacity_kw", 100.0),
                },
                recommended_action="Investigate inverter protection and electrical conditions; inspect IGBT module, DC bus overvoltage, and AC grid disconnect breaker.",
                reason="Protective relay or thermal shutdown tripped inverter to prevent catastrophic semiconductor breakdown.",
                confidence=1.0,
                status=DecisionStatus.ACTIVE,
            )
            new_decisions.append(dec)

        # ---------------------------------------------------------------------
        # SCENARIO 1: Panel Failure Detected
        # ---------------------------------------------------------------------
        failed_panels = [a for a in state_mgr.assets.values() if a.asset_type == AssetType.PANEL and a.measurements.get("is_failed")]
        for p in failed_panels:
            self._seq += 1
            dec = DecisionRecord(
                decision_id=f"DEC_FAIL_{p.asset_id}_{self._seq:04d}",
                timestamp=now_iso,
                affected_asset=p.asset_id,
                severity=DecisionSeverity.CRITICAL,
                detected_condition=f"Panel failure detected on {p.asset_id}; zero electrical output (0 W).",
                supporting_measurements={
                    "panel_id": p.asset_id,
                    "platform": p.parent_id,
                    "operating_dc_power_w": 0.0,
                    "rated_wp": p.measurements.get("rated_wp", 500.0),
                    "is_failed": True,
                },
                recommended_action=f"Inspect or replace the affected panel ({p.asset_id}) on {p.parent_id}.",
                reason="Open-circuit failure or severe internal bypass diode failure resulting in complete loss of string current contribution.",
                confidence=1.0,
                status=DecisionStatus.ACTIVE,
            )
            new_decisions.append(dec)

        # ---------------------------------------------------------------------
        # SCENARIO 2: Partial Shading Detected
        # ---------------------------------------------------------------------
        shaded_panels = [a for a in state_mgr.assets.values() if a.asset_type == AssetType.PANEL and a.measurements.get("shade_factor", 0.0) > 0.0]
        if shaded_panels:
            # Group by platform
            platform_shaded_counts: Dict[str, List[str]] = {}
            for sp in shaded_panels:
                platform_shaded_counts.setdefault(sp.parent_id, []).append(sp.asset_id)

            for plat_id, p_list in platform_shaded_counts.items():
                self._seq += 1
                plat_asset = state_mgr.assets.get(plat_id)
                plat_power = plat_asset.measurements.get("dc_power_kw", 0.0) if plat_asset else 0.0
                dec = DecisionRecord(
                    decision_id=f"DEC_SHADE_{plat_id}_{self._seq:04d}",
                    timestamp=now_iso,
                    affected_asset=plat_id,
                    severity=DecisionSeverity.WARNING,
                    detected_condition=f"Partial shading detected on {plat_id} ({len(p_list)} modules affected).",
                    supporting_measurements={
                        "platform_id": plat_id,
                        "shaded_modules_count": len(p_list),
                        "affected_modules": p_list[:5],  # Sample
                        "platform_dc_power_kw": plat_power,
                    },
                    recommended_action=f"Investigate debris, shading or environmental obstruction on {plat_id}.",
                    reason="Localized photon attenuation from bird droppings, biological fouling, algae on pontoon surface, or cloud cover derating string voltage.",
                    confidence=1.0,
                    status=DecisionStatus.ACTIVE,
                )
                new_decisions.append(dec)

        # ---------------------------------------------------------------------
        # SCENARIO 3: Abnormally High Panel Temperature
        # ---------------------------------------------------------------------
        temp_warning_threshold = getattr(self.thresholds, "cell_temp_warning_c", 65.0)
        if cell_temp >= temp_warning_threshold:
            self._seq += 1
            severity = DecisionSeverity.CRITICAL if cell_temp >= 75.0 else DecisionSeverity.WARNING
            dec = DecisionRecord(
                decision_id=f"DEC_TEMP_{self._seq:04d}",
                timestamp=now_iso,
                affected_asset="ELEC_01",
                severity=severity,
                detected_condition=f"Abnormally high panel temperature detected: {cell_temp:.1f} °C (Threshold: {temp_warning_threshold:.1f} °C).",
                supporting_measurements={
                    "cell_temperature_c": cell_temp,
                    "ambient_temperature_c": ambient_temp,
                    "water_temperature_c": water_temp,
                    "cooling_offset_c": elec_asset.measurements.get("cooling_offset_c", 0.0),
                },
                recommended_action="Inspect thermal conditions and cooling performance; verify pontoon underside water contact and ventilation.",
                reason="Elevated cell temperatures severely degrade silicon PV efficiency and accelerate ethylene vinyl acetate (EVA) encapsulant degradation.",
                confidence=1.0,
                status=DecisionStatus.ACTIVE,
            )
            new_decisions.append(dec)

        # ---------------------------------------------------------------------
        # SCENARIO 6: Communication Failure / Stale Telemetry
        # ---------------------------------------------------------------------
        is_stale = state_mgr.check_staleness()
        if is_stale or (comm_asset and comm_asset.comm_status in ("STALE", "OFFLINE")):
            self._seq += 1
            dec = DecisionRecord(
                decision_id=f"DEC_COMM_STALE_{self._seq:04d}",
                timestamp=now_iso,
                affected_asset="COMM_01",
                severity=DecisionSeverity.WARNING,
                detected_condition="Communication failure: telemetry stream is stale or disconnected.",
                supporting_measurements={
                    "twin_status": state_mgr.state.twin_status,
                    "stale_timeout_s": state_mgr.stale_timeout_s,
                    "comm_status": comm_asset.comm_status if comm_asset else "STALE",
                },
                recommended_action="Inspect the relevant network or sensor connection; check MQTT broker status and telemetry gateway process.",
                reason="No fresh telemetry frames received within the staleness watchdog window, preventing digital twin synchronization.",
                confidence=1.0,
                status=DecisionStatus.ACTIVE,
            )
            new_decisions.append(dec)

        # ---------------------------------------------------------------------
        # SCENARIO 7: Abnormal Platform Generation Comparison
        # ---------------------------------------------------------------------
        if irradiance > 200.0:
            platform_powers = {
                p: state_mgr.assets[f"PLATFORM_{p}"].measurements.get("dc_power_kw", 0.0)
                for p in ("A", "B", "C", "D")
            }
            avg_platform_power = sum(platform_powers.values()) / 4.0
            if avg_platform_power > 2.0:
                for p_id, p_power in platform_powers.items():
                    rel_deviation = (avg_platform_power - p_power) / avg_platform_power
                    # If one platform is > 25% lower than average of peers
                    if rel_deviation >= 0.25:
                        self._seq += 1
                        full_plat_id = f"PLATFORM_{p_id}"
                        dec = DecisionRecord(
                            decision_id=f"DEC_PLAT_DEV_{p_id}_{self._seq:04d}",
                            timestamp=now_iso,
                            affected_asset=full_plat_id,
                            severity=DecisionSeverity.WARNING,
                            detected_condition=f"Abnormal platform generation on {full_plat_id}: power output is {rel_deviation*100:.1f}% below peer platform average.",
                            supporting_measurements={
                                "platform_id": full_plat_id,
                                "platform_power_kw": p_power,
                                "peer_average_kw": round(avg_platform_power, 2),
                                "deviation_pct": round(rel_deviation * 100.0, 1),
                                "all_platforms_kw": platform_powers,
                            },
                            recommended_action=f"Investigate the affected platform ({full_plat_id}) and compare its performance with the other platforms.",
                            reason="Significant subarray power asymmetry indicates localized floating structure tilt, localized bird soiling, or string disconnect.",
                            confidence=1.0,
                            status=DecisionStatus.ACTIVE,
                        )
                        new_decisions.append(dec)

        # ---------------------------------------------------------------------
        # SCENARIO 5: Reduced Power Generation (Unexplained Deficit)
        # ---------------------------------------------------------------------
        perf = self.calculate_performance_deviation(state_mgr)
        if irradiance >= 200.0 and perf.expected_dc_power_kw > 10.0:
            if perf.unexplained_residual_kw > 5.0 and perf.power_deficit_pct >= 15.0:
                self._seq += 1
                dec = DecisionRecord(
                    decision_id=f"DEC_POWER_DEFICIT_{self._seq:04d}",
                    timestamp=now_iso,
                    affected_asset=state_mgr.farm_id,
                    severity=DecisionSeverity.WARNING if perf.power_deficit_pct < 25.0 else DecisionSeverity.CRITICAL,
                    detected_condition=f"Reduced power generation: actual DC output ({actual_dc_kw:.1f} kW) is {perf.power_deficit_pct:.1f}% below theoretical yield ({perf.expected_dc_power_kw:.1f} kW).",
                    supporting_measurements={
                        "expected_dc_kw": perf.expected_dc_power_kw,
                        "actual_dc_kw": actual_dc_kw,
                        "deficit_kw": perf.power_deficit_kw,
                        "deficit_pct": perf.power_deficit_pct,
                        "shading_loss_kw": perf.shading_loss_kw,
                        "panel_failure_loss_kw": perf.panel_failure_loss_kw,
                        "thermal_derate_kw": perf.thermal_derate_kw,
                        "unexplained_residual_kw": perf.unexplained_residual_kw,
                    },
                    recommended_action="Compare irradiance, temperature, shading and electrical losses; perform string testing and thermography.",
                    reason="Array generation shortfall exceeds documented environmental and temperature losses, pointing to undetected electrical leakage or module degradation.",
                    confidence=1.0,
                    status=DecisionStatus.ACTIVE,
                )
                new_decisions.append(dec)

        # Record all into state manager history and local cache
        for d in new_decisions:
            self.active_decisions[d.decision_id] = d
            state_mgr.record_decision(d)

        return new_decisions

    def calculate_performance_deviation(self, state_mgr: DigitalTwinStateManager) -> PerformanceDeviation:
        """
        Calculates expected versus actual physical generation using documented mathematical PV equations.
        Attributes deviations to irradiance, temperature, shading, failures, and inverter losses.
        """
        env_asset = state_mgr.assets.get("ENV_01")
        elec_asset = state_mgr.assets.get("ELEC_01")
        inv_asset = state_mgr.assets.get("INV_001")

        if not env_asset or not elec_asset or not inv_asset:
            return PerformanceDeviation()

        irradiance = env_asset.measurements.get("solar_irradiance_w_m2", 0.0)
        ambient_temp = env_asset.measurements.get("ambient_temperature_c", 25.0)
        water_temp = env_asset.measurements.get("water_temperature_c", 22.0)
        cell_temp = elec_asset.measurements.get("cell_temperature_c", 25.0)
        actual_dc_kw = elec_asset.measurements.get("dc_power_kw", 0.0)
        actual_ac_kw = elec_asset.measurements.get("ac_power_kw", 0.0)

        p_stc_kw = 100.0  # 200 panels * 500 Wp
        g_stc = 1000.0
        t_stc = 25.0
        gamma_temp_coeff = -0.0035  # -0.35%/°C
        system_loss_factor = 0.97   # DC cable and dirt baseline loss
        nominal_inv_eff = 0.96

        # 1. Unshaded Theoretical DC Power at current irradiance & temperature
        # P_exp = P_STC * (G / G_STC) * [1 + gamma * (T_cell - T_STC)] * eta_losses
        temp_correction = 1.0 + gamma_temp_coeff * (cell_temp - t_stc)
        expected_dc_kw = max(0.0, p_stc_kw * (irradiance / g_stc) * temp_correction * system_loss_factor)
        expected_ac_kw = expected_dc_kw * nominal_inv_eff

        # 2. Deficits
        dc_deficit_kw = max(0.0, expected_dc_kw - actual_dc_kw)
        dc_deficit_pct = (dc_deficit_kw / expected_dc_kw * 100.0) if expected_dc_kw > 0.001 else 0.0

        # Performance Ratio: PR = P_AC / (P_STC * G/G_STC)
        reference_yield = p_stc_kw * (irradiance / g_stc)
        pr = (actual_ac_kw / reference_yield) if reference_yield > 0.01 else 0.0

        # 3. Component Loss Breakdown
        # Panel failure loss
        failed_count = sum(1 for a in state_mgr.assets.values() if a.asset_type == AssetType.PANEL and a.measurements.get("is_failed"))
        single_mod_expected = expected_dc_kw / 200.0
        failure_loss_kw = failed_count * single_mod_expected

        # Shading loss
        shading_loss_kw = 0.0
        for a in state_mgr.assets.values():
            if a.asset_type == AssetType.PANEL and not a.measurements.get("is_failed"):
                s_factor = a.measurements.get("shade_factor", 0.0)
                if s_factor > 0.0:
                    shading_loss_kw += (s_factor * single_mod_expected)

        # Thermal derating loss compared to STC (25°C)
        stc_ideal_dc_kw = p_stc_kw * (irradiance / g_stc) * system_loss_factor
        thermal_loss_kw = max(0.0, stc_ideal_dc_kw - expected_dc_kw)

        # Inverter conversion loss
        inverter_loss_kw = max(0.0, actual_dc_kw - actual_ac_kw)

        # Residual unexplained deficit
        explained_dc_losses = failure_loss_kw + shading_loss_kw
        unexplained_kw = max(0.0, dc_deficit_kw - explained_dc_losses)

        # Platform-wise deviations
        platform_devs: Dict[str, Dict[str, float]] = {}
        for p in ("A", "B", "C", "D"):
            p_id = f"PLATFORM_{p}"
            plat = state_mgr.assets.get(p_id)
            p_actual = plat.measurements.get("dc_power_kw", 0.0) if plat else 0.0
            p_expected = expected_dc_kw / 4.0
            p_def = max(0.0, p_expected - p_actual)
            p_def_pct = (p_def / p_expected * 100.0) if p_expected > 0.01 else 0.0
            platform_devs[p_id] = {
                "expected_kw": round(p_expected, 2),
                "actual_kw": round(p_actual, 2),
                "deficit_kw": round(p_def, 2),
                "deficit_pct": round(p_def_pct, 1),
            }

        return PerformanceDeviation(
            expected_dc_power_kw=round(expected_dc_kw, 2),
            actual_dc_power_kw=round(actual_dc_kw, 2),
            expected_ac_power_kw=round(expected_ac_kw, 2),
            actual_ac_power_kw=round(actual_ac_kw, 2),
            power_deficit_kw=round(dc_deficit_kw, 2),
            power_deficit_pct=round(dc_deficit_pct, 2),
            performance_ratio=round(pr, 4),
            platform_deviations=platform_devs,
            shading_loss_kw=round(shading_loss_kw, 2),
            panel_failure_loss_kw=round(failure_loss_kw, 2),
            thermal_derate_kw=round(thermal_loss_kw, 2),
            inverter_loss_kw=round(inverter_loss_kw, 2),
            unexplained_residual_kw=round(unexplained_kw, 2),
        )
