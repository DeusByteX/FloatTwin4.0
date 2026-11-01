"""
FloatTwin 4.0 - Step 2 Automated Test Suite.
Validates solar power calculations, temperature correction, irradiance responses,
energy accumulation, panel failure, partial shading, REST simulation APIs, and WebSocket streaming.
"""
import pytest
from fastapi.testclient import TestClient

from config.loader import load_simulation_config
from simulation.solar_model import SolarPVModel
from simulation.inverter import InverterModel
from simulation.fault_injection import FaultInjectionManager
from simulation.engine import RealTimeSimulationEngine, WeatherOverride
from digital_twin.api import app


@pytest.fixture
def config():
    return load_simulation_config()


@pytest.fixture
def pv_model(config):
    return SolarPVModel(config.photovoltaic, config.thermal_model)


@pytest.fixture
def inv_model(config):
    return InverterModel(config.inverter)


@pytest.fixture
def fault_manager():
    return FaultInjectionManager()


@pytest.fixture
def sim_engine(config):
    engine = RealTimeSimulationEngine(config=config, start_hour=8.0)
    engine.reset()
    return engine


@pytest.fixture
def api_client():
    return TestClient(app)


# ==============================================================================
# 1. Solar Power Calculations & Bound Checks
# ==============================================================================
def test_solar_power_calculation_stc(pv_model):
    """At STC (1000 W/m², 25°C cell temp), unshaded array should produce ~100 kW DC."""
    res = pv_model.calculate_dc_output(
        g_irradiance=1000.0,
        t_ambient=25.0,
        override_cooling_mode="ground_reference",
        override_delta_t=0.0,
    )
    assert res.dc_power_kw > 80.0
    assert res.dc_power_kw <= 100.0
    assert res.is_operational is True


def test_power_never_exceeds_installed_rated_capacity(pv_model):
    """Even under extreme irradiance (1400 W/m²), DC power must never exceed 100 kWp installed capacity."""
    res = pv_model.calculate_dc_output(
        g_irradiance=1400.0,
        t_ambient=10.0,  # Cold temperature boost
    )
    assert res.dc_power_kw <= 100.0


# ==============================================================================
# 2. Temperature Correction Mechanics
# ==============================================================================
def test_temperature_correction_and_floating_offset(pv_model):
    """Validates NOCT cell temperature estimation and water evaporative cooling offset."""
    t_cell_float, t_cell_ref, offset = pv_model.calculate_cell_temperature(
        g_irradiance=800.0,
        t_ambient=30.0,
        override_cooling_mode="floating",
        override_delta_t=5.0,
    )
    # Reference NOCT: 30 + (25/800)*800 = 55°C
    assert abs(t_cell_ref - 55.0) < 0.1
    # Floating cell temp must be lower by 5°C
    assert t_cell_float < t_cell_ref
    assert offset >= 5.0


# ==============================================================================
# 3. Irradiance Responses
# ==============================================================================
def test_irradiance_change_response(pv_model):
    """Monotonic increase in DC power with solar irradiance."""
    out_0 = pv_model.calculate_dc_output(g_irradiance=0.0, t_ambient=25.0)
    out_300 = pv_model.calculate_dc_output(g_irradiance=300.0, t_ambient=25.0)
    out_600 = pv_model.calculate_dc_output(g_irradiance=600.0, t_ambient=25.0)
    out_900 = pv_model.calculate_dc_output(g_irradiance=900.0, t_ambient=25.0)

    assert out_0.dc_power_kw == 0.0
    assert out_0.dc_current_a == 0.0
    assert out_300.dc_power_kw < out_600.dc_power_kw < out_900.dc_power_kw


# ==============================================================================
# 4. Energy Accumulation Integration
# ==============================================================================
def test_daily_energy_accumulation(sim_engine):
    """Verifies that running simulation steps accumulates energy monotonically."""
    sim_engine.is_running = True
    initial_energy = sim_engine.daily_energy_kwh

    # Inject sunny conditions and take 5 steps
    sim_engine.set_weather_override(WeatherOverride(solar_irradiance_w_m2=900.0, ambient_temperature_c=25.0))
    for _ in range(5):
        sim_engine.step()

    assert sim_engine.daily_energy_kwh > initial_energy
    assert sim_engine.elapsed_sim_seconds == 5 * sim_engine.sim_dt_seconds


# ==============================================================================
# 5. Fault Simulation: Solar Panel Failure
# ==============================================================================
def test_panel_failure_derates_electrical_output(sim_engine):
    """Failing 50 panels (25% of array) must reduce array capacity and DC power by ~25%."""
    sim_engine.set_weather_override(WeatherOverride(solar_irradiance_w_m2=1000.0, ambient_temperature_c=25.0))
    nominal_out = sim_engine.step()
    nominal_dc = nominal_out.dc_power_kw
    assert nominal_dc > 70.0

    # Inject 50 panel failures (Platform A)
    sim_engine.fault_manager.fail_panel_count(count=50, start_idx=0)
    fault_out = sim_engine.step()
    fault_dc = fault_out.dc_power_kw

    # Capacity ratio should be 150/200 = 0.75
    derating = sim_engine.fault_manager.compute_array_derating()
    assert derating["effective_capacity_ratio"] == 0.75
    assert derating["failed_panels_count"] == 50

    # Power should drop by approximately 25%
    ratio = fault_dc / nominal_dc
    assert 0.70 <= ratio <= 0.80

    # Restore panels and verify recovery
    sim_engine.fault_manager.recover_panels()
    restored_out = sim_engine.step()
    assert abs(restored_out.dc_power_kw - nominal_dc) < 1.0


# ==============================================================================
# 6. Fault Simulation: Partial Shading
# ==============================================================================
def test_partial_shading_derates_power(sim_engine):
    """Applying 50% shading to Platform B (50 panels) reduces effective irradiance and power."""
    sim_engine.set_weather_override(WeatherOverride(solar_irradiance_w_m2=1000.0, ambient_temperature_c=25.0))
    nominal_out = sim_engine.step()

    # Shade Platform 1 (50 panels) with 50% shade factor
    sim_engine.fault_manager.apply_platform_shading(platform_id=1, shade_factor=0.5)
    derating = sim_engine.fault_manager.compute_array_derating()
    assert derating["shaded_panels_count"] == 50
    # Expected effective irradiance: (150*1.0 + 50*0.5) / 200 = 175/200 = 0.875
    assert abs(derating["effective_irradiance_ratio"] - 0.875) < 0.001

    shaded_out = sim_engine.step()
    assert shaded_out.dc_power_kw < nominal_out.dc_power_kw
    assert shaded_out.ac_power_kw < nominal_out.ac_power_kw

    # Clear shading
    sim_engine.fault_manager.clear_shading()
    cleared_out = sim_engine.step()
    assert abs(cleared_out.dc_power_kw - nominal_out.dc_power_kw) < 2.0


# ==============================================================================
# 7. Simulation REST API Endpoints
# ==============================================================================
def test_api_health_endpoint(api_client):
    """GET /api/health returns HTTP 200 with system status and capacity."""
    response = api_client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "UP"
    assert data["installed_capacity_kw"] == 100.0
    assert data["total_modules"] == 200


def test_api_simulation_current_endpoint(api_client):
    """GET /api/simulation/current returns all required continuous physical parameters."""
    response = api_client.get("/api/simulation/current")
    assert response.status_code == 200
    data = response.json()
    assert "solar_irradiance_w_m2" in data
    assert "ambient_temperature_c" in data
    assert "solar_panel_temperature_c" in data
    assert "wind_speed_m_s" in data
    assert "relative_humidity_pct" in data
    assert "dc_voltage_v" in data
    assert "dc_current_a" in data
    assert "ac_power_kw" in data
    assert "daily_energy_generation_kwh" in data
    assert "system_efficiency_pct" in data
    assert "platform_sections" in data
    assert len(data["platform_sections"]) == 4


def test_api_simulation_history_endpoint(api_client):
    """GET /api/simulation/history returns historical time-series points."""
    response = api_client.get("/api/simulation/history?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "history" in data
    assert isinstance(data["history"], list)


def test_api_simulation_start_stop_reset(api_client):
    """POST /api/simulation/stop, start, reset controls."""
    # Stop
    res_stop = api_client.post("/api/simulation/stop")
    assert res_stop.status_code == 200
    assert res_stop.json()["is_running"] is False

    # Start
    res_start = api_client.post("/api/simulation/start")
    assert res_start.status_code == 200
    assert res_start.json()["is_running"] is True

    # Reset
    res_reset = api_client.post("/api/simulation/reset")
    assert res_reset.status_code == 200
    assert res_reset.json()["status"] == "reset"


def test_api_weather_override_and_delete(api_client):
    """POST /api/simulation/weather and DELETE /api/simulation/weather."""
    payload = {
        "solar_irradiance_w_m2": 950.0,
        "ambient_temperature_c": 32.0,
        "wind_speed_m_s": 5.0,
        "relative_humidity_pct": 60.0,
    }
    res_post = api_client.post("/api/simulation/weather", json=payload)
    assert res_post.status_code == 200
    data = res_post.json()
    assert data["status"] == "weather_updated"
    assert data["current_irradiance_w_m2"] == 950.0

    # Delete override
    res_del = api_client.delete("/api/simulation/weather")
    assert res_del.status_code == 200
    assert res_del.json()["status"] == "weather_override_cleared"


def test_api_fault_injection_endpoint(api_client):
    """POST /api/simulation/faults for panel failure and recovery."""
    # Fail 20 panels
    payload = {"action": "fail_panels", "count": 20, "start_idx": 0}
    res = api_client.post("/api/simulation/faults", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "fault_state_updated"
    assert data["derating"]["failed_panels_count"] == 20

    # Clear faults
    res_clear = api_client.post("/api/simulation/faults", json={"action": "clear_faults"})
    assert res_clear.status_code == 200
    assert res_clear.json()["derating"]["failed_panels_count"] == 0


# ==============================================================================
# 8. WebSocket Streaming Updates
# ==============================================================================
def test_websocket_simulation_stream(api_client):
    """Validates WebSocket connection, initial telemetry push, and ping-pong message exchange."""
    with api_client.websocket_connect("/ws/simulation") as websocket:
        # Initial frame sent upon connection
        frame = websocket.receive_json()
        assert "solar_irradiance_w_m2" in frame
        assert "ac_power_kw" in frame
        assert "installed_capacity_kw" in frame
        assert frame["installed_capacity_kw"] == 100.0

        # Send ping and receive response
        websocket.send_text("ping")
        resp = websocket.receive_text()
        assert resp == "pong"
