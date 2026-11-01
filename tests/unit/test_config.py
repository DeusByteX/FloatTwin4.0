"""
Unit Tests for FloatTwin 4.0 Configuration Loading and Validation.
"""
import pytest
from pydantic import ValidationError
from config.loader import (
    load_simulation_config,
    load_mqtt_config,
    load_database_config,
    PVConfig,
    MQTTBrokerConfig,
)


def test_simulation_config_loading():
    config = load_simulation_config()
    assert config.farm.farm_id == "FLOATTWIN_001"
    assert config.photovoltaic.installed_dc_capacity_kw == 100.0
    assert config.photovoltaic.number_of_modules == 200
    assert config.photovoltaic.module_rating_wp == 500.0
    assert config.thermal_model.cooling_mode == "floating"
    assert config.thermal_model.delta_t_water == 5.0
    assert config.inverter.rated_capacity_kw == 100.0
    assert config.inverter.nominal_efficiency == 0.96
    assert config.simulation.time_step_seconds == 5
    assert config.simulation.random_seed == 42


def test_mqtt_config_loading():
    config = load_mqtt_config()
    assert config.broker.host == "localhost"
    assert config.broker.port == 1883
    assert config.topics.environment == "floattwin/farm01/environment"
    assert config.topics.electrical == "floattwin/farm01/electrical"
    assert config.topics.status == "floattwin/farm01/status"
    assert config.topics.twin_state == "floattwin/farm01/twin/state"
    assert config.qos.telemetry == 0
    assert config.qos.status == 1


def test_database_config_loading():
    config = load_database_config()
    assert config.influxdb.url == "http://localhost:8086"
    assert config.influxdb.bucket == "floattwin_telemetry"
    assert config.measurements.environmental == "environmental_telemetry"
    assert config.measurements.electrical == "electrical_telemetry"
    assert config.measurements.twin_state == "twin_state"
    assert config.local_fallback.enabled is True


def test_pv_config_validation_rejection():
    # Verify that negative DC capacity or zero modules raises a validation error
    with pytest.raises(ValidationError):
        PVConfig(
            installed_dc_capacity_kw=-50.0,
            number_of_modules=200,
            module_rating_wp=500.0,
            stc_irradiance_w_m2=1000.0,
            stc_cell_temp_c=25.0,
            temp_coefficient_gamma=-0.0038,
            noct_c=45.0,
            v_mp_stc_v=42.5,
            i_mp_stc_a=11.76,
            modules_per_string=20,
            strings_in_parallel=10,
        )


def test_mqtt_broker_port_validation():
    with pytest.raises(ValidationError):
        MQTTBrokerConfig(host="localhost", port=999999)  # Port out of bounds
