"""
End-to-End Integration Tests for FloatTwin 4.0 (Version 1.0).
Verifies the complete cyber-physical pipeline from simulation through state synchronization,
fault diagnosis, database persistence, and REST API inspection.
"""
import pytest
from main import FloatTwinIntegratedApplication
from digital_twin.api import app
from fastapi.testclient import TestClient


def test_end_to_end_normal_operation(tmp_path):
    """Full lifecycle: simulator -> twin -> decision -> database -> API."""
    app_instance = FloatTwinIntegratedApplication(
        scenario="exp01_normal_sunny",
        duration_hours=0.05,  # 3 minutes of simulation (36 steps)
        enable_mqtt=False,
        enable_api=False,
    )
    # Redirect DB to temp SQLite file
    app_instance.db_client.local_store.db_path = tmp_path / "test_e2e_norm.db"
    app_instance.db_client.local_store._init_tables()

    records = app_instance.run()
    assert len(records) > 0

    # Verify Digital Twin updated and is ONLINE
    st = app_instance.state_manager.state
    assert st.twin_status == "ONLINE"
    assert st.total_telemetry_points == len(records) * 2  # env + elec
    assert st.electrical.cumulative_energy_kwh >= 0.0

    # Verify REST API
    client = TestClient(app)
    res_state = client.get("/state")
    assert res_state.status_code == 200
    state_json = res_state.json()
    assert state_json["twin_status"] == "ONLINE"
    assert state_json["farm_id"] == "FLOATTWIN_001"

    # Verify Database persistence
    stored_env = app_instance.db_client.query_recent("environmental_telemetry", limit=100)
    assert len(stored_env) == len(records)


def test_end_to_end_fault_injection_and_decision(tmp_path):
    """Verifies that panel degradation scenario generates active maintenance recommendations."""
    app_instance = FloatTwinIntegratedApplication(
        scenario="exp06_panel_degradation",
        duration_hours=0.05,
        enable_mqtt=False,
        enable_api=False,
    )
    app_instance.db_client.local_store.db_path = tmp_path / "test_e2e_fault.db"
    app_instance.db_client.local_store._init_tables()

    records = app_instance.run()
    assert len(records) > 0

    # Decision engine must have recorded deficit decisions during daylight
    decisions = app_instance.decision_engine.decision_history
    assert len(decisions) > 0
    perf_dec = next((d for d in decisions if "POWER_DEFICIT" in d.event_category), None)
    assert perf_dec is not None
    assert "drone" in perf_dec.recommended_action.lower() or "cleaning" in perf_dec.recommended_action.lower()


def test_end_to_end_comm_recovery():
    """Verifies state machine resilience during communication interruption and subsequent recovery."""
    app_instance = FloatTwinIntegratedApplication(
        scenario="exp09_communication_recovery",
        duration_hours=0.08,
        enable_mqtt=False,
        enable_api=False,
    )
    records = app_instance.run()
    assert len(records) > 0

    # Verify state transitions recorded changes
    transitions = app_instance.state_manager.state.state_transitions
    assert len(transitions) >= 1
