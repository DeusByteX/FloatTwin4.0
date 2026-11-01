"""
Unit Tests for FloatTwin 4.0 MQTT Messaging and Schemas (Version 0.3).
Validates schema bounds, serialization, timestamp checking, and subscriber parsing.
"""
import pytest
from pydantic import ValidationError
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    FarmStatusMessage,
    TwinStateMessage,
    AlertMessage,
    DecisionMessage,
)
from mqtt.subscriber import FloatTwinMQTTSubscriber
from config.loader import load_mqtt_config


@pytest.fixture
def valid_env_payload():
    return {
        "farm_id": "FLOATTWIN_001",
        "asset_id": "ENV_01",
        "timestamp": "2026-06-21T12:00:00+00:00",
        "simulation_run_id": "RUN_TEST",
        "schema_version": "1.0.0",
        "source_type": "simulated",
        "solar_irradiance_w_m2": 850.5,
        "ambient_temperature_c": 31.2,
        "water_temperature_c": 23.5,
        "relative_humidity_pct": 55.0,
        "wind_speed_m_s": 3.5,
    }


@pytest.fixture
def valid_elec_payload():
    return {
        "farm_id": "FLOATTWIN_001",
        "asset_id": "ARRAY_01",
        "timestamp": "2026-06-21T12:00:00+00:00",
        "simulation_run_id": "RUN_TEST",
        "schema_version": "1.0.0",
        "source_type": "simulated",
        "cell_temperature_c": 42.5,
        "cooling_offset_c": 5.0,
        "cooling_mode": "floating",
        "dc_power_kw": 82.4,
        "dc_voltage_v": 810.0,
        "dc_current_a": 101.7,
        "ac_output_power_kw": 79.1,
        "inverter_efficiency": 0.96,
        "is_clipping": False,
        "cumulative_energy_kwh": 350.2,
        "expected_dc_power_kw": 82.4,
        "power_deficit_kw": 0.0,
        "performance_ratio": 0.84,
    }


def test_environmental_schema_validation(valid_env_payload):
    msg = EnvironmentalTelemetryMessage(**valid_env_payload)
    assert msg.solar_irradiance_w_m2 == 850.5
    assert msg.source_type == "simulated"
    assert msg.timestamp == "2026-06-21T12:00:00+00:00"


def test_invalid_timestamp_rejection(valid_env_payload):
    valid_env_payload["timestamp"] = "not-an-iso-date"
    with pytest.raises(ValidationError):
        EnvironmentalTelemetryMessage(**valid_env_payload)


def test_irradiance_out_of_bounds_rejection(valid_env_payload):
    valid_env_payload["solar_irradiance_w_m2"] = -50.0  # Negative irradiance not allowed
    with pytest.raises(ValidationError):
        EnvironmentalTelemetryMessage(**valid_env_payload)

    valid_env_payload["solar_irradiance_w_m2"] = 2500.0  # Exceeds physical solar constant
    with pytest.raises(ValidationError):
        EnvironmentalTelemetryMessage(**valid_env_payload)


def test_electrical_schema_validation(valid_elec_payload):
    msg = ElectricalTelemetryMessage(**valid_elec_payload)
    assert msg.dc_power_kw == 82.4
    assert msg.ac_output_power_kw == 79.1
    assert msg.performance_ratio == 0.84


def test_efficiency_bounds_rejection(valid_elec_payload):
    valid_elec_payload["inverter_efficiency"] = 1.25  # Efficiency cannot exceed 100%
    with pytest.raises(ValidationError):
        ElectricalTelemetryMessage(**valid_elec_payload)


def test_twin_state_schema_validation():
    state_payload = {
        "farm_id": "FLOATTWIN_001",
        "asset_id": "TWIN_CORE",
        "timestamp": "2026-06-21T12:00:05+00:00",
        "simulation_run_id": "RUN_TEST",
        "schema_version": "1.0.0",
        "source_type": "simulated",
        "twin_status": "ONLINE",
        "generation_kw": 79.1,
        "irradiance_w_m2": 850.5,
        "cell_temperature_c": 42.5,
        "water_temperature_c": 23.5,
        "active_alerts": 0,
        "stale_duration_seconds": 0.0,
        "sync_latency_ms": 12.5,
        "last_physical_timestamp": "2026-06-21T12:00:00+00:00",
    }
    msg = TwinStateMessage(**state_payload)
    assert msg.twin_status == "ONLINE"
    assert msg.generation_kw == 79.1


def test_subscriber_validation_and_parsing(valid_env_payload, valid_elec_payload):
    config = load_mqtt_config()
    subscriber = FloatTwinMQTTSubscriber(config=config)

    # Validate parsing environmental topic
    env_parsed = subscriber.validate_and_parse(config.topics.environment, valid_env_payload)
    assert isinstance(env_parsed, EnvironmentalTelemetryMessage)

    # Validate parsing electrical topic
    elec_parsed = subscriber.validate_and_parse(config.topics.electrical, valid_elec_payload)
    assert isinstance(elec_parsed, ElectricalTelemetryMessage)


def test_callback_registration_and_execution(valid_env_payload):
    config = load_mqtt_config()
    subscriber = FloatTwinMQTTSubscriber(config=config)

    received_items = []
    subscriber.register_callback(config.topics.environment, lambda obj: received_items.append(obj))

    class DummyMessage:
        def __init__(self, topic, payload):
            self.topic = topic
            self.payload = payload

    import json
    raw_bytes = json.dumps(valid_env_payload).encode("utf-8")
    subscriber._on_message(None, None, DummyMessage(config.topics.environment, raw_bytes))

    assert len(received_items) == 1
    assert isinstance(received_items[0], EnvironmentalTelemetryMessage)
    assert received_items[0].solar_irradiance_w_m2 == 850.5
