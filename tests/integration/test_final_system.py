"""
FloatTwin 4.0 - Comprehensive End-to-End Test Suite (TEST 1 - TEST 20).
Validates the full Cyber-Physical Digital Twin lifecycle: simulation, IoT messaging,
state synchronization, machine learning inference, fault injection, and reporting.
"""
import pytest
from fastapi.testclient import TestClient
from digital_twin.api import app, _state_manager, _decision_engine, sync_twin_with_simulation
from simulation.engine import simulation_engine
from analytics.ml_service import ml_service
from digital_twin.twin_model import AssetStatus, DecisionSeverity


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# --- TEST 1: Backend service health check ---
def test_01_backend_health_check(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["UP", "HEALTHY", "OPERATIONAL", "DEGRADED"]
    assert "farm_id" in data
    assert data["total_modules"] == 200


# --- TEST 2: Simulation capacity and panel count ---
def test_02_simulation_capacity_and_panels(client):
    response = client.get("/api/simulation/current")
    assert response.status_code == 200
    data = response.json()
    assert data["total_panels"] == 200
    assert data["installed_capacity_kw"] == 100.0
    assert len(data.get("platform_sections", [])) == 4


# --- TEST 3: Water cooling effect ---
def test_03_water_cooling_offset(client):
    response = client.get("/api/simulation/current")
    assert response.status_code == 200
    data = response.json()
    assert data["cooling_offset_c"] >= 0.0


# --- TEST 4: Power capping at rated capacity ---
def test_04_power_capping_limit(client):
    response = client.get("/api/simulation/current")
    assert response.status_code == 200
    data = response.json()
    assert data["ac_power_kw"] <= 100.01
    assert data["dc_power_kw"] <= 105.0


# --- TEST 5: Fault injection - Panel failures ---
def test_05_panel_failure_injection(client):
    client.post("/api/simulation/faults", json={"action": "clear_faults"})
    resp = client.post("/api/simulation/faults", json={
        "action": "fail_panels",
        "panel_indices": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    })
    assert resp.status_code == 200
    t_resp = client.get("/api/simulation/current")
    t_data = t_resp.json()
    assert t_data["active_faults"]["panel_failure"]["failed_count"] == 10


# --- TEST 6: Fault injection - Partial shading ---
def test_06_partial_shading_injection(client):
    resp = client.post("/api/simulation/faults", json={
        "action": "partial_shading",
        "platform_id": 1,
        "shade_factor": 0.6
    })
    assert resp.status_code == 200
    t_resp = client.get("/api/simulation/current")
    t_data = t_resp.json()
    assert t_data["active_faults"]["partial_shading"]["shaded_count"] == 50


# --- TEST 7: Fault injection - Inverter trip ---
def test_07_inverter_trip_injection(client):
    resp = client.post("/api/simulation/faults", json={"action": "trip_inverter"})
    assert resp.status_code == 200
    t_resp = client.get("/api/simulation/current")
    t_data = t_resp.json()
    assert t_data["active_faults"]["inverter_failure"]["is_tripped"] is True
    assert t_data["ac_power_kw"] == 0.0


# --- TEST 8: Fault clearance ---
def test_08_fault_clearance(client):
    resp = client.post("/api/simulation/faults", json={"action": "clear_faults"})
    assert resp.status_code == 200
    t_resp = client.get("/api/simulation/current")
    t_data = t_resp.json()
    assert t_data["active_faults"]["inverter_failure"]["is_tripped"] is False
    assert t_data["active_faults"]["panel_failure"]["failed_count"] == 0
    assert t_data["active_faults"]["partial_shading"]["shaded_count"] == 0


# --- TEST 9: Digital Twin State Manager panel registry ---
def test_09_state_manager_200_panels(client):
    resp = client.get("/api/twin/panels")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 200
    assert data[0]["asset_id"] == "PANEL_001"
    assert data[199]["asset_id"] == "PANEL_200"


# --- TEST 10: Digital Twin platform registry ---
def test_10_state_manager_platforms(client):
    resp = client.get("/api/twin/platforms")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 4
    platform_ids = [p["asset_id"] for p in data]
    assert "PLATFORM_A" in platform_ids
    assert "PLATFORM_D" in platform_ids


# --- TEST 11: Real-time decision engine triggers recommendation on failure ---
def test_11_decision_engine_recommendation(client):
    client.post("/api/simulation/faults", json={
        "action": "fail_panels",
        "panel_indices": list(range(20))
    })
    sync_twin_with_simulation()
    resp = client.get("/api/twin/decisions")
    assert resp.status_code == 200
    decisions = resp.json()
    assert len(decisions) > 0
    actions = [d["recommended_action"] for d in decisions]
    assert any("panel" in a.lower() or "string" in a.lower() or "inspect" in a.lower() for a in actions)
    client.post("/api/simulation/faults", json={"action": "clear_faults"})


# --- TEST 12: Health index calculation and degradation ---
def test_12_health_index_derating(client):
    client.post("/api/simulation/faults", json={"action": "clear_faults"})
    client.post("/api/twin/reset")
    sync_twin_with_simulation()
    h_clear = client.get("/api/twin/health").json()
    assert h_clear["overall_health_score"] >= 85.0

    client.post("/api/simulation/faults", json={"action": "trip_inverter"})
    sync_twin_with_simulation()
    h_tripped = client.get("/api/twin/health").json()
    assert h_tripped["overall_health_score"] < h_clear["overall_health_score"]
    client.post("/api/simulation/faults", json={"action": "clear_faults"})
    client.post("/api/twin/reset")


# --- TEST 13: Anomaly detection API ---
def test_13_ml_anomaly_detection_api(client):
    resp = client.get("/api/ml/anomaly")
    assert resp.status_code == 200
    data = resp.json()
    assert "is_anomaly" in data
    assert "anomaly_score" in data
    assert "risk_level" in data


# --- TEST 14: Fault classification API ---
def test_14_ml_fault_classification_api(client):
    resp = client.get("/api/ml/classification")
    assert resp.status_code == 200
    data = resp.json()
    assert "predicted_class" in data
    assert "class_probabilities" in data
    assert "NORMAL" in data["class_probabilities"]


# --- TEST 15: 6-hour power generation forecasting ---
def test_15_ml_power_forecasting_api(client):
    resp = client.get("/api/ml/forecast")
    assert resp.status_code == 200
    data = resp.json()
    assert data["horizon_hours"] == 6
    assert data["forecast_points_count"] == 12  # 12 x 30min steps
    assert len(data["forecast_trajectory"]) == 12
    assert "projected_forward_energy_kwh" in data


# --- TEST 16: Model evaluation metrics ---
def test_16_ml_model_evaluation_metrics(client):
    resp = client.get("/api/ml/evaluation")
    assert resp.status_code == 200
    data = resp.json()
    assert "evaluation_metrics" in data
    assert "anomaly_detection" in data["evaluation_metrics"]
    assert "fault_classification" in data["evaluation_metrics"]


# --- TEST 17: Research benchmark floating vs ground comparison ---
def test_17_research_floating_vs_ground_comparison(client):
    resp = client.get("/api/experiments/comparison")
    assert resp.status_code == 200
    data = resp.json()
    assert "floating_pv" in data
    assert "ground_pv" in data
    assert "cooling_advantage" in data
    assert data["cooling_advantage"]["cell_temperature_difference_c"] > 0


# --- TEST 18: Executive summary reporting endpoint ---
def test_18_executive_summary_report(client):
    resp = client.get("/api/reports/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert "report_id" in data
    assert "plant_overview" in data
    assert "telemetry_summary" in data
    assert "asset_health" in data
    assert "sustainability_metrics" in data


# --- TEST 19: CSV export endpoint ---
def test_19_csv_export_endpoint(client):
    resp = client.get("/api/export/csv")
    assert resp.status_code in [200, 307]
    assert resp.headers.get("content-type", "").startswith("text/csv") or "attachment" in resp.headers.get("content-disposition", "")


# --- TEST 20: WebSocket connection check ---
def test_20_websocket_connection_stream(client):
    with client.websocket_connect("/ws/simulation") as ws:
        data = ws.receive_json()
        assert "ac_power_kw" in data
        assert "solar_irradiance_w_m2" in data
        ws.send_text("ping")
        # next is pong or telemetry
        msg = ws.receive_text()
        assert msg is not None
