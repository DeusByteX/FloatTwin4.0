"""
Unit Tests for FloatTwin 4.0 Digital Twin Engine (Version 0.5).
Validates state machine synchronization, stale-data rejection,
freshness watchdog, transition logging, and REST diagnostics API.
"""
from datetime import datetime, timezone, timedelta
import pytest
from config.loader import load_simulation_config
from digital_twin.state_manager import DigitalTwinStateManager
from digital_twin.api import app, set_api_state_manager
from mqtt.schemas import EnvironmentalTelemetryMessage, ElectricalTelemetryMessage
from fastapi.testclient import TestClient


@pytest.fixture
def state_mgr():
    config = load_simulation_config()
    return DigitalTwinStateManager(config)


@pytest.fixture
def sample_env():
    return EnvironmentalTelemetryMessage(
        farm_id="FLOATTWIN_001",
        asset_id="ENV_01",
        timestamp="2026-06-21T12:00:00+00:00",
        simulation_run_id="TEST_RUN",
        schema_version="1.0.0",
        source_type="simulated",
        solar_irradiance_w_m2=920.0,
        ambient_temperature_c=33.0,
        water_temperature_c=25.0,
        relative_humidity_pct=48.0,
        wind_speed_m_s=3.8,
    )


@pytest.fixture
def sample_elec():
    return ElectricalTelemetryMessage(
        farm_id="FLOATTWIN_001",
        asset_id="ELEC_01",
        timestamp="2026-06-21T12:00:05+00:00",
        simulation_run_id="TEST_RUN",
        schema_version="1.0.0",
        source_type="simulated",
        cell_temperature_c=44.0,
        cooling_offset_c=5.0,
        cooling_mode="floating",
        dc_power_kw=88.5,
        dc_voltage_v=815.0,
        dc_current_a=108.5,
        ac_output_power_kw=85.0,
        inverter_efficiency=0.96,
        is_clipping=False,
        cumulative_energy_kwh=420.0,
        expected_dc_power_kw=88.5,
        power_deficit_kw=0.0,
        performance_ratio=0.85,
    )


def test_twin_state_synchronization(state_mgr, sample_env, sample_elec):
    """Digital Twin must update virtual state when fresh telemetry arrives."""
    assert state_mgr.state.twin_status == "SYNCING"

    # Ingest environmental
    ok_env = state_mgr.update_environment(sample_env)
    assert ok_env is True
    assert state_mgr.state.twin_status == "ONLINE"
    assert state_mgr.state.environment.irradiance_w_m2 == 920.0

    # Ingest electrical
    ok_elec = state_mgr.update_electrical(sample_elec)
    assert ok_elec is True
    assert state_mgr.state.electrical.ac_power_kw == 85.0
    assert state_mgr.state.electrical.cell_temp_c == 44.0
    assert state_mgr.state.total_telemetry_points == 2


def test_out_of_order_telemetry_rejection(state_mgr, sample_env, sample_elec):
    """Older messages must not overwrite newer state."""
    state_mgr.update_environment(sample_env)  # Time: 12:00:00
    state_mgr.update_electrical(sample_elec)   # Time: 12:00:05

    # Attempt to inject older environmental telemetry (11:59:00)
    older_env = sample_env.model_copy(update={"timestamp": "2026-06-21T11:59:00+00:00", "solar_irradiance_w_m2": 100.0})
    rejected = state_mgr.update_environment(older_env)

    assert rejected is False
    assert state_mgr.state.rejected_stale_count == 1
    # State must retain previous newer value
    assert state_mgr.state.environment.irradiance_w_m2 == 920.0


def test_staleness_watchdog_transition(state_mgr, sample_env):
    """When telemetry stops arriving past threshold, twin status must become STALE_TELEMETRY."""
    state_mgr.update_environment(sample_env)
    assert state_mgr.state.twin_status == "ONLINE"

    # Simulate 20 seconds passing without any message (timeout is 15s)
    future_time = datetime.now(timezone.utc) + timedelta(seconds=20)
    is_stale = state_mgr.check_staleness(current_time=future_time)

    assert is_stale is True
    assert state_mgr.state.twin_status == "STALE_TELEMETRY"
    assert len(state_mgr.state.state_transitions) >= 2


def test_reconnection_restores_online(state_mgr, sample_env):
    """Subsequent fresh message restores STALE_TELEMETRY to ONLINE."""
    state_mgr.update_environment(sample_env)
    future_time = datetime.now(timezone.utc) + timedelta(seconds=20)
    state_mgr.check_staleness(current_time=future_time)
    assert state_mgr.state.twin_status == "STALE_TELEMETRY"

    # Fresh newer message arrives
    fresh_env = sample_env.model_copy(update={"timestamp": "2026-06-21T12:05:00+00:00"})
    state_mgr.update_environment(fresh_env)
    assert state_mgr.state.twin_status == "ONLINE"


def test_alert_fault_transition(state_mgr, sample_env):
    """Active alerts must transition status to FAULT, clearing must restore ONLINE."""
    state_mgr.update_environment(sample_env)
    assert state_mgr.state.twin_status == "ONLINE"

    state_mgr.update_alert_count(2)
    assert state_mgr.state.twin_status == "FAULT"
    assert state_mgr.state.active_alerts == 2

    state_mgr.update_alert_count(0)
    assert state_mgr.state.twin_status == "ONLINE"


def test_fastapi_diagnostics_endpoints(state_mgr, sample_env, sample_elec):
    """FastAPI endpoints must return accurate state and diagnostics."""
    state_mgr.update_environment(sample_env)
    state_mgr.update_electrical(sample_elec)
    set_api_state_manager(state_mgr)

    client = TestClient(app)

    # Health endpoint
    res_health = client.get("/health")
    assert res_health.status_code == 200
    data_health = res_health.json()
    assert data_health["status"] == "UP"
    assert data_health["farm_id"] == "FLOATTWIN_001"

    # State endpoint
    res_state = client.get("/state")
    assert res_state.status_code == 200
    data_state = res_state.json()
    assert data_state["generation_kw"] == 85.0
    assert data_state["irradiance_w_m2"] == 920.0

    # Metrics endpoint
    res_metrics = client.get("/metrics")
    assert res_metrics.status_code == 200
    data_metrics = res_metrics.json()
    assert data_metrics["ac_power_generation_kw"] == 85.0
    assert data_metrics["performance_ratio"] == 0.85

    # Diagnostics endpoint
    res_diag = client.get("/diagnostics")
    assert res_diag.status_code == 200
    data_diag = res_diag.json()
    assert data_diag["total_telemetry_points"] == 2
