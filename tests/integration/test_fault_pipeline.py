"""
FloatTwin 4.0 - Step 3 Integration Tests: Cyber-Physical Fault Pipeline.
Validates:
- TEST 5: Panel failure propagation through MQTT, InfluxDB, and Grafana queries.
- TEST 6: Partial shading on Platform B and power derating propagation.
- TEST 7: Inverter tripping with zero AC generation and event recording.
- TEST 10: Frontend WebSocket stream continues receiving real-time telemetry.
"""
import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from simulation.engine import RealTimeSimulationEngine, WeatherOverride
from database.influx_client import FloatTwinDatabaseClient
from digital_twin.api import app


@pytest.fixture
def api_client():
    return TestClient(app)


def test_panel_failure_propagation():
    """TEST 5: Inject panel failure and verify propagation to telemetry, MQTT, and InfluxDB."""
    engine = RealTimeSimulationEngine(start_hour=11.0)
    mock_pub = MagicMock()
    mock_pub.is_connected = True
    engine.mqtt_publisher = mock_pub
    db_client = FloatTwinDatabaseClient()
    engine.db_client = db_client

    # Normal step
    engine.step()

    # Inject failure of 20 panels
    engine.fault_manager.fail_panel_count(count=20, start_idx=0)
    t = engine.step()
    engine._publish_mqtt(t)
    engine._persist_telemetry(t)

    # 1. Telemetry reflected
    assert t.active_faults["panel_failure"]["failed_count"] == 20

    # 2. MQTT publication triggered
    assert mock_pub.publish_panels.called
    panel_args = mock_pub.publish_panels.call_args[0][0]
    assert panel_args.failed_panels_count == 20

    # 3. InfluxDB query retrieves failure count
    failed_count = db_client.query_panel_failure_counts()
    assert failed_count == 20


def test_partial_shading_platform_b_derating():
    """TEST 6: Partial shading on Platform B derates Platform B power and overall output."""
    engine = RealTimeSimulationEngine(start_hour=12.0)
    db_client = FloatTwinDatabaseClient()
    engine.db_client = db_client

    # Nominal baseline
    engine.set_weather_override(WeatherOverride(solar_irradiance_w_m2=1000.0, ambient_temperature_c=25.0))
    t_nominal = engine.step()
    p_b_nominal = next(p for p in t_nominal.platform_sections if p["platform_id"] == "PLATFORM_B")["dc_power_kw"]

    # 50% shading on Platform B
    engine.fault_manager.apply_platform_shading(platform_id=1, shade_factor=0.5)
    t_shaded = engine.step()
    engine._persist_telemetry(t_shaded)

    p_b_shaded = next(p for p in t_shaded.platform_sections if p["platform_id"] == "PLATFORM_B")["dc_power_kw"]

    # Platform B power must derate by ~50%
    assert p_b_shaded < p_b_nominal
    assert abs(p_b_shaded - (p_b_nominal * 0.5)) < 3.0

    # Overall DC power decreases
    assert t_shaded.dc_power_kw < t_nominal.dc_power_kw


def test_inverter_trip_pipeline():
    """TEST 7: Inverter trip forces AC output to zero and records fault event."""
    engine = RealTimeSimulationEngine(start_hour=12.0)
    mock_pub = MagicMock()
    mock_pub.is_connected = True
    engine.mqtt_publisher = mock_pub
    db_client = FloatTwinDatabaseClient()
    engine.db_client = db_client

    # Operating normally
    engine.step()

    # Trip Inverter
    engine.fault_manager.trip_inverter(reason="IGBT Over-Temperature Trip")
    t = engine.step()
    engine._publish_mqtt(t)
    engine._persist_telemetry(t)

    # AC output must be 0.0 kW while DC bus voltage remains
    assert t.ac_power_kw == 0.0
    assert t.dc_voltage_v > 0.0
    assert t.active_faults["inverter_failure"]["is_tripped"] is True

    # Fault event must be published and persisted
    assert mock_pub.publish_fault.called
    events = db_client.query_fault_event_history(limit=5)
    assert len(events) > 0


def test_websocket_frontend_receives_live_telemetry(api_client):
    """TEST 10: Frontend WebSocket stream continues receiving real-time simulation updates."""
    with api_client.websocket_connect("/ws/simulation") as websocket:
        # Initial frame
        frame1 = websocket.receive_json()
        assert frame1["installed_capacity_kw"] == 100.0
        assert "solar_irradiance_w_m2" in frame1
        assert "ac_power_kw" in frame1

        # Ping heartbeat
        websocket.send_text("ping")
        pong = websocket.receive_text()
        assert pong == "pong"
