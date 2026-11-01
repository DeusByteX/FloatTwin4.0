"""
FloatTwin 4.0 - Step 3 Integration Tests: MQTT Telemetry Pipeline.
Validates:
- TEST 1: Live telemetry publishing to MQTT broker topics.
- TEST 8: Simulation stop, reset, and restart pipeline reconnection.
- TEST 9: Broker disconnect resilience and automatic reconnection.
"""
import time
import pytest
from unittest.mock import MagicMock, patch

from config.loader import load_mqtt_config
from mqtt.publisher import FloatTwinMQTTPublisher
from mqtt.subscriber import FloatTwinMQTTSubscriber
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    PanelTelemetryMessage,
    PlatformTelemetryMessage,
    InverterTelemetryMessage,
    SystemStatusMessage,
)
from simulation.engine import RealTimeSimulationEngine, WeatherOverride


@pytest.fixture
def mqtt_config():
    return load_mqtt_config()


def test_mqtt_telemetry_payload_serialization(mqtt_config):
    """TEST 1: Validates that simulation frames serialize cleanly to all MQTT topics."""
    pub = FloatTwinMQTTPublisher(mqtt_config)
    mock_client = MagicMock()
    pub.client = mock_client
    pub.is_connected = True

    env_msg = EnvironmentalTelemetryMessage(
        farm_id="FLOATTWIN_001",
        asset_id="ENV_01",
        timestamp="2026-06-21T12:00:00+00:00",
        solar_irradiance_w_m2=950.0,
        ambient_temperature_c=32.0,
        water_temperature_c=24.0,
        relative_humidity_pct=55.0,
        wind_speed_m_s=4.5,
    )
    pub.publish_environment(env_msg)
    assert mock_client.publish.called
    args, kwargs = mock_client.publish.call_args
    assert args[0] == "floattwin/farm01/environment"
    payload = kwargs.get("payload") or (args[1] if len(args) > 1 else "")
    assert "solar_irradiance_w_m2" in payload or "950.0" in payload


def test_simulation_runs_and_publishes_mqtt():
    """TEST 1 (Execution): Simulation ticks produce telemetry and invoke MQTT publish."""
    engine = RealTimeSimulationEngine(start_hour=10.0)
    mock_pub = MagicMock()
    mock_pub.is_connected = True
    engine.mqtt_publisher = mock_pub

    engine.step()
    engine._publish_mqtt(engine.get_current_telemetry())

    assert mock_pub.publish_environment.called
    assert mock_pub.publish_electrical.called
    assert mock_pub.publish_panels.called
    assert mock_pub.publish_platform.called
    assert mock_pub.publish_inverter.called
    assert mock_pub.publish_system_status.called
    assert mock_pub.publish_twin_state.called


def test_stop_and_restart_reconnects_pipeline():
    """TEST 8: Stopping and restarting simulation maintains telemetry freshness."""
    engine = RealTimeSimulationEngine(start_hour=8.0)
    mock_pub = MagicMock()
    mock_pub.is_connected = True
    engine.mqtt_publisher = mock_pub

    # 1. Start / Run step
    engine.start()
    assert engine.is_running is True
    t1 = engine.step()
    engine._publish_mqtt(t1)
    assert mock_pub.publish_system_status.call_args[0][0].simulation_status == "RUNNING"

    # 2. Stop / Pause
    engine.stop()
    assert engine.is_running is False
    t2 = engine.step()
    engine._publish_mqtt(t2)
    assert mock_pub.publish_system_status.call_args[0][0].simulation_status == "STOPPED"

    # 3. Restart
    engine.start()
    assert engine.is_running is True
    t3 = engine.step()
    engine._publish_mqtt(t3)
    assert mock_pub.publish_system_status.call_args[0][0].simulation_status == "RUNNING"


def test_mqtt_disconnect_does_not_crash_simulation():
    """TEST 9: Temporary MQTT broker outage does not crash or block simulation."""
    engine = RealTimeSimulationEngine(start_hour=12.0)
    # Simulate completely broken / disconnected publisher
    broken_pub = FloatTwinMQTTPublisher()
    broken_pub.is_connected = False
    engine.mqtt_publisher = broken_pub

    # Ticking must succeed seamlessly
    for _ in range(5):
        t = engine.step()
        engine._publish_mqtt(t)
        assert t.ac_power_kw > 0.0

    assert engine.step_index >= 5
