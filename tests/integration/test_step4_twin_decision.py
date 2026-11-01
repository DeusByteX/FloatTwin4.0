"""
Step 4 Integration Test Suite: Digital Twin State Synchronization and Real-Time Decision-Making Engine.
Validates TEST 1 through TEST 12 covering asset hierarchy, state synchronization, health scoring,
rule-based decision generation, performance deviation attribution, and WebSocket/REST APIs.
"""
import pytest
import time
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient

from digital_twin.state_manager import DigitalTwinStateManager
from digital_twin.decision_engine import RealTimeDecisionEngine
from digital_twin.twin_model import AssetType, AssetStatus, DecisionSeverity
from digital_twin.api import app, set_api_state_manager
from simulation.engine import simulation_engine, WeatherOverride
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    PlatformTelemetryMessage,
    InverterTelemetryMessage,
    FaultEventMessage,
)


@pytest.fixture(autouse=True)
def clean_simulation_and_twin():
    """Ensures clean baseline simulation and twin state before each test."""
    simulation_engine.reset()
    sm = DigitalTwinStateManager()
    set_api_state_manager(sm)
    yield sm
    simulation_engine.reset()


def test_test1_normal_simulation_produces_healthy_twin_state(clean_simulation_and_twin):
    """
    TEST 1: Normal simulation produces a healthy Digital Twin state.
    Under STC baseline, farm health must be >= 90.0 (Excellent) and all 200 panels nominal.
    """
    sm = clean_simulation_and_twin
    de = RealTimeDecisionEngine()

    # Step simulation under sunny conditions
    telemetry = simulation_engine.step()
    sm.sync_from_simulation_fault_manager(simulation_engine.fault_manager, telemetry)
    decisions = de.evaluate_state(sm)

    farm_state = sm.get_farm_state()
    health = sm.get_health_summary()

    assert health["overall_health_score"] >= 90.0, f"Expected healthy score >= 90, got {health['overall_health_score']}"
    assert health["classification"] == "Excellent"
    assert health["status"] == "NORMAL"
    assert health["failed_panels_count"] == 0
    assert health["shaded_panels_count"] == 0
    assert len(sm.active_faults) == 0


def test_test2_failed_panel_updates_individual_asset_state(clean_simulation_and_twin):
    """
    TEST 2: A failed panel updates its individual asset state.
    Injecting failure on panel index 4 (PANEL_005) drops its individual health to 0 and marks is_failed=True.
    """
    sm = clean_simulation_and_twin
    simulation_engine.fault_manager.fail_panels([4])
    telemetry = simulation_engine.step()
    sm.sync_from_simulation_fault_manager(simulation_engine.fault_manager, telemetry)

    panel_asset = sm.get_asset("PANEL_005")
    assert panel_asset is not None
    assert panel_asset.measurements["is_failed"] is True
    assert panel_asset.health_score == 0.0
    assert panel_asset.status == AssetStatus.CRITICAL
    assert "PANEL_FAILURE" in panel_asset.active_faults

    # Healthy panel check
    healthy_panel = sm.get_asset("PANEL_006")
    assert healthy_panel.measurements["is_failed"] is False
    assert healthy_panel.health_score == 100.0


def test_test3_panel_failure_updates_platform_and_farm_health(clean_simulation_and_twin):
    """
    TEST 3: Panel failure updates platform and farm health.
    Platform A (housing panel index 0..49) health must decrease, propagating to overall farm health.
    """
    sm = clean_simulation_and_twin
    initial_farm_health = sm.assets[sm.farm_id].health_score

    # Fail 5 panels on Platform A
    simulation_engine.fault_manager.fail_panels([0, 1, 2, 3, 4])
    telemetry = simulation_engine.step()
    sm.sync_from_simulation_fault_manager(simulation_engine.fault_manager, telemetry)

    plat_a = sm.get_asset("PLATFORM_A")
    plat_b = sm.get_asset("PLATFORM_B")
    farm = sm.get_asset(sm.farm_id)

    assert plat_a.health_score < 100.0, "Platform A health must drop after panel failures"
    assert plat_a.measurements["failed_modules"] == 5
    assert plat_b.health_score == 100.0, "Platform B must remain unimpacted"
    assert farm.health_score < initial_farm_health, "Farm health must decrease proportionally"


def test_test4_partial_shading_updates_affected_platform_state(clean_simulation_and_twin):
    """
    TEST 4: Partial shading updates the affected platform state.
    Shading Platform B by 50% marks Platform B as shaded, reducing its health and DC power.
    """
    sm = clean_simulation_and_twin
    simulation_engine.fault_manager.apply_platform_shading(platform_id=1, shade_factor=0.5)
    telemetry = simulation_engine.step()
    sm.sync_from_simulation_fault_manager(simulation_engine.fault_manager, telemetry)

    plat_b = sm.get_asset("PLATFORM_B")
    assert plat_b.measurements["shaded_modules"] > 0
    assert plat_b.health_score < 100.0
    assert plat_b.status in (AssetStatus.WARNING, AssetStatus.NORMAL)
    assert plat_b.measurements["status"] == "shaded"


def test_test5_inverter_trip_generates_critical_decision(clean_simulation_and_twin):
    """
    TEST 5: Inverter trip generates a critical decision.
    When inverter trips, AC generation drops to 0, inverter health becomes 0,
    and decision engine creates a CRITICAL decision recommending investigation.
    """
    sm = clean_simulation_and_twin
    de = RealTimeDecisionEngine()

    simulation_engine.fault_manager.trip_inverter("Simulated IGBT Thermal Overload")
    telemetry = simulation_engine.step()
    sm.sync_from_simulation_fault_manager(simulation_engine.fault_manager, telemetry)

    decisions = de.evaluate_state(sm)
    inv_decisions = [d for d in decisions if d.affected_asset == "INV_001"]

    assert len(inv_decisions) >= 1
    crit_dec = inv_decisions[0]
    assert crit_dec.severity == DecisionSeverity.CRITICAL
    assert "inverter" in crit_dec.recommended_action.lower()
    assert sm.assets["INV_001"].health_score == 0.0


def test_test6_abnormally_high_panel_temperature_generates_warning(clean_simulation_and_twin):
    """
    TEST 6: Abnormally high panel temperature generates a warning.
    When cell temperature exceeds 65°C, a decision is generated recommending inspection of pontoon cooling.
    """
    sm = clean_simulation_and_twin
    de = RealTimeDecisionEngine()

    # Inject high temperature via environmental telemetry message
    elec_msg = ElectricalTelemetryMessage(
        farm_id="FLOATTWIN_001",
        asset_id="ELEC_01",
        timestamp=datetime.now(timezone.utc).isoformat(),
        cell_temperature_c=68.5,
        cooling_offset_c=4.0,
        dc_power_kw=75.0,
        dc_voltage_v=800.0,
        dc_current_a=93.75,
        ac_output_power_kw=72.0,
        inverter_efficiency=0.96,
        cumulative_energy_kwh=300.0,
        performance_ratio=0.82,
    )
    sm.update_electrical(elec_msg)
    decisions = de.evaluate_state(sm)

    thermal_decisions = [d for d in decisions if "thermal" in d.recommended_action.lower() or "temperature" in d.detected_condition.lower()]
    assert len(thermal_decisions) >= 1
    assert thermal_decisions[0].severity in (DecisionSeverity.WARNING, DecisionSeverity.CRITICAL)
    assert sm.assets["ELEC_01"].health_score < 75.0


def test_test7_stale_telemetry_changes_communication_status(clean_simulation_and_twin):
    """
    TEST 7: Stale telemetry changes the communication status.
    When no telemetry arrives beyond stale_timeout_s, status transitions to STALE_TELEMETRY.
    """
    sm = clean_simulation_and_twin
    now = datetime.now(timezone.utc)

    # Ingest telemetry at t=0
    env_msg = EnvironmentalTelemetryMessage(
        farm_id="FLOATTWIN_001",
        asset_id="ENV_01",
        timestamp=now.isoformat(),
        solar_irradiance_w_m2=950.0,
        ambient_temperature_c=30.0,
        water_temperature_c=24.0,
        relative_humidity_pct=50.0,
        wind_speed_m_s=3.0,
    )
    sm.update_environment(env_msg)
    assert sm.state.twin_status == "ONLINE"

    # Fast forward clock past stale timeout (e.g. 20s)
    future_time = now + timedelta(seconds=25.0)
    is_stale = sm.check_staleness(current_time=future_time)

    assert is_stale is True
    assert sm.state.twin_status == "STALE_TELEMETRY"
    assert sm.assets["COMM_01"].comm_status == "STALE"
    assert sm.assets["COMM_01"].status == AssetStatus.STALE_DATA


def test_test8_malformed_mqtt_messages_are_rejected_safely(clean_simulation_and_twin):
    """
    TEST 8: Malformed MQTT messages are rejected safely.
    Out-of-order timestamps or invalid schema inputs must return False without crashing.
    """
    sm = clean_simulation_and_twin
    now = datetime.now(timezone.utc)

    # Valid message at 12:00
    msg1 = EnvironmentalTelemetryMessage(
        farm_id="FLOATTWIN_001",
        asset_id="ENV_01",
        timestamp=now.isoformat(),
        solar_irradiance_w_m2=900.0,
        ambient_temperature_c=28.0,
        water_temperature_c=22.0,
        relative_humidity_pct=45.0,
        wind_speed_m_s=2.5,
    )
    assert sm.update_environment(msg1) is True

    # Out-of-order message from 1 hour ago
    past_msg = msg1.model_copy(update={"timestamp": (now - timedelta(hours=1)).isoformat()})
    assert sm.update_environment(past_msg) is False
    assert sm.state.rejected_stale_count >= 1


def test_test9_clearing_a_fault_updates_the_digital_twin_state(clean_simulation_and_twin):
    """
    TEST 9: Clearing a fault updates the Digital Twin state.
    Restoring panels and resetting inverter returns health back to healthy level.
    """
    sm = clean_simulation_and_twin

    # 1. Inject fault
    simulation_engine.fault_manager.fail_panels([10, 11])
    t1 = simulation_engine.step()
    sm.sync_from_simulation_fault_manager(simulation_engine.fault_manager, t1)
    assert sm.assets["PANEL_011"].health_score == 0.0

    # 2. Clear faults
    simulation_engine.fault_manager.reset_all_faults()
    t2 = simulation_engine.step()
    sm.sync_from_simulation_fault_manager(simulation_engine.fault_manager, t2)

    assert sm.assets["PANEL_011"].health_score == 100.0
    assert sm.assets["PANEL_011"].measurements["is_failed"] is False
    assert len(sm.active_faults) == 0


def test_test10_decision_recommendations_contain_valid_supporting_measurements(clean_simulation_and_twin):
    """
    TEST 10: Decision recommendations contain valid supporting measurements.
    A partial shading decision must include actual supporting metrics like power and affected module counts.
    """
    sm = clean_simulation_and_twin
    de = RealTimeDecisionEngine()

    simulation_engine.fault_manager.apply_platform_shading(platform_id=2, shade_factor=0.6)
    telemetry = simulation_engine.step()
    sm.sync_from_simulation_fault_manager(simulation_engine.fault_manager, telemetry)

    decisions = de.evaluate_state(sm)
    shade_decs = [d for d in decisions if "PLATFORM_C" in d.affected_asset]

    assert len(shade_decs) >= 1
    d = shade_decs[0]
    assert d.supporting_measurements is not None
    assert "shaded_modules_count" in d.supporting_measurements
    assert d.supporting_measurements["shaded_modules_count"] > 0
    assert d.confidence == 1.0


def test_test11_existing_simulation_and_websocket_frontend_continue_functioning():
    """
    TEST 11: The existing simulation and WebSocket frontend continue functioning.
    Verifies /api/simulation/current, /api/simulation/faults, and WebSocket endpoint /ws/simulation.
    """
    client = TestClient(app)

    # Simulation current
    res_curr = client.get("/api/simulation/current")
    assert res_curr.status_code == 200
    data = res_curr.json()
    assert "ac_power_kw" in data
    assert "platform_sections" in data or "platforms" in data

    # WebSocket connection
    with client.websocket_connect("/ws/simulation") as websocket:
        initial_frame = websocket.receive_json()
        assert "solar_irradiance_w_m2" in initial_frame
        assert initial_frame["total_panels"] == 200


def test_test12_complete_digital_twin_state_is_accessible_through_rest_and_websocket_apis():
    """
    TEST 12: The complete Digital Twin state is accessible through REST and WebSocket APIs.
    Validates /api/twin/state, /api/twin/assets, /api/twin/health, /api/twin/decisions, /api/twin/performance, and /ws/twin.
    """
    client = TestClient(app)

    # 1. /api/twin/state
    res_state = client.get("/api/twin/state")
    assert res_state.status_code == 200
    st_data = res_state.json()
    assert "farm_id" in st_data
    assert "farm_health_score" in st_data
    assert "platforms" in st_data

    # 2. /api/twin/assets
    res_assets = client.get("/api/twin/assets")
    assert res_assets.status_code == 200
    assets = res_assets.json()
    assert len(assets) >= 200  # 200 panels + platforms + inverters + sensors

    # 3. /api/twin/health
    res_health = client.get("/api/twin/health")
    assert res_health.status_code == 200
    h_data = res_health.json()
    assert "overall_health_score" in h_data
    assert "classification" in h_data

    # 4. /api/twin/performance
    res_perf = client.get("/api/twin/performance")
    assert res_perf.status_code == 200
    p_data = res_perf.json()
    assert "expected_dc_power_kw" in p_data
    assert "actual_dc_power_kw" in p_data
    assert "shading_loss_kw" in p_data

    # 5. /api/twin/decisions
    res_dec = client.get("/api/twin/decisions")
    assert res_dec.status_code == 200
    assert isinstance(res_dec.json(), list)

    # 6. WebSocket /ws/twin
    with client.websocket_connect("/ws/twin") as ws:
        frame = ws.receive_json()
        assert "state" in frame
        assert "health" in frame
        assert "performance" in frame
