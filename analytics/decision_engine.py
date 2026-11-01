"""
FloatTwin 4.0 - Intelligent Explainable Decision Engine.
Implements physics-informed rule-based diagnostic evaluation, anomaly detection,
and actionable predictive maintenance recommendations.
"""
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from config.loader import SimulationConfig, load_simulation_config
from mqtt.schemas import DecisionMessage, AlertMessage
from utils.logger import setup_logger

logger = setup_logger("decision_engine")


class IntelligentDecisionEngine:
    """
    Evaluates real-time farm telemetry against thermodynamic and electrical physical bounds.
    Generates explainable diagnostic alerts and recommended maintenance actions.
    """

    def __init__(self, config: Optional[SimulationConfig] = None):
        self.config = config or load_simulation_config()
        self.thresholds = self.config.anomaly_thresholds
        self.decision_history: List[DecisionMessage] = []
        self.alert_history: List[AlertMessage] = []
        self._alert_seq = 0
        self._decision_seq = 0

    def evaluate(self, env_data: Dict[str, Any], elec_data: Dict[str, Any]) -> tuple[List[AlertMessage], List[DecisionMessage]]:
        """
        Evaluates a synchronized telemetry pair and returns active alerts and decisions.
        """
        alerts: List[AlertMessage] = []
        decisions: List[DecisionMessage] = []

        timestamp = elec_data.get("timestamp") or env_data.get("timestamp") or datetime.now(timezone.utc).isoformat()
        farm_id = elec_data.get("farm_id", self.config.farm.farm_id)

        irradiance = env_data.get("solar_irradiance_w_m2", 0.0)
        ambient_temp = env_data.get("ambient_temperature_c", 25.0)
        water_temp = env_data.get("water_temperature_c", 22.0)

        dc_power = elec_data.get("dc_power_kw", 0.0)
        ac_power = elec_data.get("ac_output_power_kw", 0.0)
        expected_dc = elec_data.get("expected_dc_power_kw", 0.0)
        cell_temp = elec_data.get("cell_temperature_c", 25.0)
        inverter_eff = elec_data.get("inverter_efficiency", 0.0)
        v_dc = elec_data.get("dc_voltage_v", 0.0)
        i_dc = elec_data.get("dc_current_a", 0.0)

        # -------------------------------------------------------------
        # 1. Data Quality & Physical Bound Checks (Scenario 7)
        # -------------------------------------------------------------
        if irradiance < 0.0 or irradiance > self.thresholds.irradiance_max_w_m2:
            self._alert_seq += 1
            alerts.append(AlertMessage(
                farm_id=farm_id,
                asset_id="ENV_SENSOR_01",
                timestamp=timestamp,
                simulation_run_id="DATA_QUALITY",
                alert_id=f"ALT_DQ_{self._alert_seq:04d}",
                category="ENVIRONMENTAL",
                severity="CRITICAL" if irradiance < 0.0 else "WARNING",
                condition=f"Irradiance out of physical bounds: {irradiance} W/m²",
                expected_value=f"0.0 to {self.thresholds.irradiance_max_w_m2} W/m²",
                observed_value=f"{irradiance} W/m²",
                message="Irradiance sensor reading violates atmospheric solar radiation limits."
            ))

        if cell_temp < self.thresholds.cell_temp_min_c or cell_temp > self.thresholds.cell_temp_max_c:
            self._alert_seq += 1
            alerts.append(AlertMessage(
                farm_id=farm_id,
                asset_id="TEMP_SENSOR_01",
                timestamp=timestamp,
                simulation_run_id="DATA_QUALITY",
                alert_id=f"ALT_DQ_{self._alert_seq:04d}",
                category="THERMAL",
                severity="CRITICAL",
                condition=f"Cell temperature out of bounds: {cell_temp} °C",
                expected_value=f"{self.thresholds.cell_temp_min_c} to {self.thresholds.cell_temp_max_c} °C",
                observed_value=f"{cell_temp} °C",
                message="Pyranometer or thermocouple reporting invalid temperature range."
            ))

        # -------------------------------------------------------------
        # 2. Low Irradiance Handling (Section 12: Rule 1)
        # Must NEVER generate an equipment maintenance recommendation solely from low irradiance!
        # -------------------------------------------------------------
        if irradiance < 50.0:
            # During night or heavy twilight, array is naturally idle
            if dc_power > 1.0:
                self._alert_seq += 1
                alerts.append(AlertMessage(
                    farm_id=farm_id,
                    asset_id="ARRAY_01",
                    timestamp=timestamp,
                    simulation_run_id="ELECTRICAL_ANOMALY",
                    alert_id=f"ALT_ELEC_{self._alert_seq:04d}",
                    category="ELECTRICAL",
                    severity="WARNING",
                    condition=f"Spurious generation during low irradiance ({irradiance} W/m²): {dc_power} kW",
                    expected_value="0.0 kW",
                    observed_value=f"{dc_power} kW",
                    message="Unexpected non-zero power generated during nighttime/darkness."
                ))
            return alerts, decisions

        # -------------------------------------------------------------
        # 3. Excessive Cell Temperature (Scenario 2)
        # -------------------------------------------------------------
        if cell_temp >= self.thresholds.cell_temp_warning_c:
            severity = "CRITICAL" if cell_temp >= 75.0 else "MEDIUM"
            self._decision_seq += 1
            decisions.append(DecisionMessage(
                farm_id=farm_id,
                asset_id="FPV_ARRAY_01",
                timestamp=timestamp,
                simulation_run_id="THERMAL_AUDIT",
                decision_id=f"DEC_TH_{self._decision_seq:04d}",
                event_category="THERMAL_OVERHEAT",
                severity=severity,
                observed_condition=f"Cell temperature {cell_temp:.1f}°C exceeds warning threshold {self.thresholds.cell_temp_warning_c}°C",
                expected_condition=f"T_cell < {self.thresholds.cell_temp_warning_c}°C",
                reason="Water heat-sink cooling offset is insufficient or reservoir microclimate ambient is severely elevated.",
                recommended_action="Inspect floating pontoon ventilation channels and check for water-surface thermal buildup."
            ))

        # -------------------------------------------------------------
        # 4. Performance Deficit & Panel Degradation (Scenarios 3 & 5)
        # -------------------------------------------------------------
        if expected_dc > 5.0:
            deficit_pct = ((expected_dc - dc_power) / expected_dc) * 100.0
            if deficit_pct >= self.thresholds.power_deficit_critical_pct:
                self._decision_seq += 1
                decisions.append(DecisionMessage(
                    farm_id=farm_id,
                    asset_id="FPV_ARRAY_01",
                    timestamp=timestamp,
                    simulation_run_id="PERF_AUDIT",
                    decision_id=f"DEC_PERF_{self._decision_seq:04d}",
                    event_category="CRITICAL_POWER_DEFICIT",
                    severity="HIGH",
                    observed_condition=f"Observed DC power ({dc_power:.1f} kW) is {deficit_pct:.1f}% below theoretical yield ({expected_dc:.1f} kW)",
                    expected_condition=f"Deficit < {self.thresholds.power_deficit_warning_pct}%",
                    reason="Substantial generation shortfall detected under daylight conditions, indicating severe soiling, string disconnection, or panel degradation.",
                    recommended_action="Dispatch maintenance crew for drone thermography inspection and string I-V curve trace."
                ))
            elif deficit_pct >= self.thresholds.power_deficit_warning_pct:
                self._decision_seq += 1
                decisions.append(DecisionMessage(
                    farm_id=farm_id,
                    asset_id="FPV_ARRAY_01",
                    timestamp=timestamp,
                    simulation_run_id="PERF_AUDIT",
                    decision_id=f"DEC_PERF_{self._decision_seq:04d}",
                    event_category="MODERATE_POWER_DEFICIT",
                    severity="MEDIUM",
                    observed_condition=f"Observed DC power is {deficit_pct:.1f}% below expected model output",
                    expected_condition=f"Deficit < {self.thresholds.power_deficit_warning_pct}%",
                    reason="Moderate generation deficit observed, consistent with bird dropping accumulation or particulate soiling on floating modules.",
                    recommended_action="Schedule routine water-wash cleaning of floating solar array."
                ))

        # -------------------------------------------------------------
        # 5. Inverter Efficiency Loss (Scenario 4)
        # -------------------------------------------------------------
        if dc_power > 15.0 and inverter_eff < self.thresholds.inverter_efficiency_min_expected:
            self._decision_seq += 1
            decisions.append(DecisionMessage(
                farm_id=farm_id,
                asset_id="INVERTER_01",
                timestamp=timestamp,
                simulation_run_id="INVERTER_AUDIT",
                decision_id=f"DEC_INV_{self._decision_seq:04d}",
                event_category="INVERTER_EFFICIENCY_DEGRADATION",
                severity="HIGH",
                observed_condition=f"Inverter conversion efficiency {inverter_eff * 100:.1f}% is below nominal {self.thresholds.inverter_efficiency_min_expected * 100:.1f}%",
                expected_condition=f"Efficiency >= {self.thresholds.inverter_efficiency_min_expected * 100:.1f}%",
                reason="Inverter IGBT bridge thermal dissipation or harmonic loss detected during high DC input loading.",
                recommended_action="Check inverter cabinet cooling intake filters and perform semiconductor bridge thermal diagnostics."
            ))

        # -------------------------------------------------------------
        # 6. Unexpected Electrical Behaviour (Scenario 8)
        # V * I must approximately equal P_DC (within 10% tolerance)
        # -------------------------------------------------------------
        if dc_power > 5.0 and v_dc > 50.0 and i_dc > 1.0:
            calculated_power_kw = (v_dc * i_dc) / 1000.0
            discrepancy = abs(calculated_power_kw - dc_power) / dc_power
            if discrepancy > 0.15:
                self._alert_seq += 1
                alerts.append(AlertMessage(
                    farm_id=farm_id,
                    asset_id="ELEC_METER_01",
                    timestamp=timestamp,
                    simulation_run_id="ELECTRICAL_ANOMALY",
                    alert_id=f"ALT_ELEC_{self._alert_seq:04d}",
                    category="ELECTRICAL",
                    severity="WARNING",
                    condition=f"Inconsistent electrical readings: V*I={calculated_power_kw:.1f} kW vs P_DC={dc_power:.1f} kW",
                    expected_value="P_DC ≈ V_DC * I_DC within 10%",
                    observed_value=f"Discrepancy of {discrepancy * 100:.1f}%",
                    message="Electrical transducer calibration mismatch detected between DC current sensor and wattmeter."
                ))

        self.alert_history.extend(alerts)
        self.decision_history.extend(decisions)
        return alerts, decisions
