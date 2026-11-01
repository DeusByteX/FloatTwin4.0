"""
Unit Tests for FloatTwin 4.0 Intelligent Decision Engine (Version 0.8).
Validates explainable decision logic, anomaly rules, false-positive suppression, and maintenance recommendations.
"""
import pytest
from analytics.decision_engine import IntelligentDecisionEngine


@pytest.fixture
def engine():
    return IntelligentDecisionEngine()


def test_low_irradiance_no_false_maintenance(engine):
    """Nighttime or dawn low irradiance (< 50 W/m²) must NOT trigger equipment fault recommendations."""
    env = {"solar_irradiance_w_m2": 15.0, "ambient_temperature_c": 20.0, "water_temperature_c": 19.0}
    elec = {"dc_power_kw": 0.0, "ac_output_power_kw": 0.0, "expected_dc_power_kw": 0.0, "cell_temperature_c": 20.0, "inverter_efficiency": 0.0}

    alerts, decisions = engine.evaluate(env, elec)
    assert len(decisions) == 0, "Low irradiance must not trigger maintenance actions"
    assert len(alerts) == 0


def test_excessive_cell_temperature(engine):
    """Cell temperature >= 65°C must generate a thermal advisory decision."""
    env = {"solar_irradiance_w_m2": 950.0, "ambient_temperature_c": 38.0, "water_temperature_c": 28.0}
    elec = {"dc_power_kw": 75.0, "ac_output_power_kw": 72.0, "expected_dc_power_kw": 78.0, "cell_temperature_c": 68.0, "inverter_efficiency": 0.96}

    alerts, decisions = engine.evaluate(env, elec)
    assert len(decisions) >= 1
    thermal_dec = next((d for d in decisions if d.event_category == "THERMAL_OVERHEAT"), None)
    assert thermal_dec is not None
    assert thermal_dec.severity in ("MEDIUM", "CRITICAL")
    assert "ventilation" in thermal_dec.recommended_action.lower()


def test_power_deficit_degradation_alert(engine):
    """Observed power > 25% below expected power must trigger critical performance deficit decision."""
    env = {"solar_irradiance_w_m2": 900.0, "ambient_temperature_c": 30.0, "water_temperature_c": 22.0}
    # Expected is 80 kW, actual is 55 kW (31.25% deficit)
    elec = {"dc_power_kw": 55.0, "ac_output_power_kw": 52.8, "expected_dc_power_kw": 80.0, "cell_temperature_c": 45.0, "inverter_efficiency": 0.96}

    alerts, decisions = engine.evaluate(env, elec)
    perf_dec = next((d for d in decisions if "POWER_DEFICIT" in d.event_category), None)
    assert perf_dec is not None
    assert perf_dec.severity == "HIGH"
    assert "drone" in perf_dec.recommended_action.lower() or "thermography" in perf_dec.recommended_action.lower()


def test_inverter_efficiency_loss(engine):
    """Inverter efficiency < 88% while loaded must trigger inverter maintenance recommendation."""
    env = {"solar_irradiance_w_m2": 800.0, "ambient_temperature_c": 28.0, "water_temperature_c": 22.0}
    elec = {"dc_power_kw": 70.0, "ac_output_power_kw": 58.0, "expected_dc_power_kw": 70.0, "cell_temperature_c": 42.0, "inverter_efficiency": 0.82}

    alerts, decisions = engine.evaluate(env, elec)
    inv_dec = next((d for d in decisions if d.event_category == "INVERTER_EFFICIENCY_DEGRADATION"), None)
    assert inv_dec is not None
    assert inv_dec.severity == "HIGH"
    assert "inverter" in inv_dec.recommended_action.lower()


def test_invalid_sensor_data_quality_alert(engine):
    """Negative irradiance must generate a data quality critical alert."""
    env = {"solar_irradiance_w_m2": -20.0, "ambient_temperature_c": 25.0, "water_temperature_c": 22.0}
    elec = {"dc_power_kw": 0.0, "ac_output_power_kw": 0.0, "expected_dc_power_kw": 0.0, "cell_temperature_c": 25.0, "inverter_efficiency": 0.0}

    alerts, decisions = engine.evaluate(env, elec)
    dq_alert = next((a for a in alerts if a.category == "ENVIRONMENTAL"), None)
    assert dq_alert is not None
    assert dq_alert.severity == "CRITICAL"


def test_electrical_inconsistency_alert(engine):
    """Mismatch between P_DC and V*I must trigger electrical anomaly alert."""
    env = {"solar_irradiance_w_m2": 850.0, "ambient_temperature_c": 28.0, "water_temperature_c": 22.0}
    # V=800V, I=50A -> V*I = 40 kW, but reported P_DC is 75 kW (> 15% discrepancy)
    elec = {
        "dc_power_kw": 75.0,
        "ac_output_power_kw": 72.0,
        "expected_dc_power_kw": 75.0,
        "cell_temperature_c": 42.0,
        "inverter_efficiency": 0.96,
        "dc_voltage_v": 800.0,
        "dc_current_a": 50.0,
    }

    alerts, decisions = engine.evaluate(env, elec)
    elec_alert = next((a for a in alerts if a.category == "ELECTRICAL"), None)
    assert elec_alert is not None
    assert elec_alert.severity == "WARNING"
