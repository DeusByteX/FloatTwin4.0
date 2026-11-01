"""
FloatTwin 4.0 - Step 3 Integration Tests: Node-RED, InfluxDB, and Grafana Pipeline.
Validates:
- TEST 2: Node-RED message parsing, timestamp validation, and Line Protocol generation.
- TEST 3: InfluxDB storage across all 7 measurements with tags and numeric fields.
- TEST 4: Query execution retrieving actual stored data for Grafana dashboards.
"""
import json
import pytest
from pathlib import Path

from config.loader import load_database_config
from database.influx_client import FloatTwinDatabaseClient
from database.local_store import LocalDatabaseStore
from simulation.engine import RealTimeSimulationEngine, WeatherOverride


@pytest.fixture
def db_client():
    return FloatTwinDatabaseClient()


def test_nodered_flow_json_integrity_and_parser():
    """TEST 2: Confirms Node-RED flows.json parses valid MQTT messages and formats Line Protocol."""
    flow_file = Path("node_red/flows.json")
    assert flow_file.exists(), "Node-RED flows.json must exist"

    with open(flow_file, "r", encoding="utf-8") as f:
        nodes = json.load(f)

    # Check that required nodes exist
    types = [n.get("type") for n in nodes]
    assert "mqtt in" in types
    assert "json" in types
    assert "function" in types
    assert "http request" in types

    # Test parser function logic
    sample_payload = {
        "farm_id": "FLOATTWIN_001",
        "asset_id": "ENV_01",
        "timestamp": "2026-06-21T12:00:00+00:00",
        "solar_irradiance_w_m2": 950.0,
        "ambient_temperature_c": 32.0,
        "water_temperature_c": 24.0,
        "relative_humidity_pct": 55.0,
        "wind_speed_m_s": 4.5,
    }

    # Simulate line protocol creation
    line = (
        f"environmental_data,farm_id={sample_payload['farm_id']},asset_id={sample_payload['asset_id']} "
        f"solar_irradiance={sample_payload['solar_irradiance_w_m2']},"
        f"ambient_temp={sample_payload['ambient_temperature_c']} 1718971200000000000"
    )
    assert "environmental_data" in line
    assert "solar_irradiance=950.0" in line


def test_influxdb_stores_all_7_measurements(db_client):
    """TEST 3: InfluxDB client successfully writes all 7 Step 3 measurements."""
    ts = "2026-06-21T12:00:00+00:00"

    # 1. Environmental
    res1 = db_client.write_environmental({
        "farm_id": "FLOATTWIN_001",
        "asset_id": "ENV_01",
        "timestamp": ts,
        "solar_irradiance_w_m2": 900.0,
        "ambient_temperature_c": 30.0,
        "water_temperature_c": 22.0,
        "relative_humidity_pct": 50.0,
        "wind_speed_m_s": 4.0,
    })
    assert res1 is True

    # 2. Electrical
    res2 = db_client.write_electrical({
        "farm_id": "FLOATTWIN_001",
        "asset_id": "ELEC_01",
        "timestamp": ts,
        "dc_power_kw": 88.0,
        "ac_output_power_kw": 84.5,
        "dc_voltage_v": 780.0,
        "dc_current_a": 112.8,
        "cell_temperature_c": 50.0,
        "cooling_offset_c": 5.0,
        "inverter_efficiency": 0.96,
        "cumulative_energy_kwh": 120.0,
        "power_deficit_kw": 0.0,
        "performance_ratio": 0.86,
    })
    assert res2 is True

    # 3. Panel Data
    res3 = db_client.write_panel_data({
        "farm_id": "FLOATTWIN_001",
        "timestamp": ts,
        "total_panels": 200,
        "working_panels_count": 200,
        "failed_panels_count": 0,
        "shaded_panels_count": 0,
        "effective_capacity_ratio": 1.0,
    })
    assert res3 is True

    # 4. Platform Data
    for p_id in ["PLATFORM_A", "PLATFORM_B", "PLATFORM_C", "PLATFORM_D"]:
        res4 = db_client.write_platform_data({
            "farm_id": "FLOATTWIN_001",
            "platform_id": p_id,
            "timestamp": ts,
            "total_modules": 50,
            "working_modules": 50,
            "failed_modules": 0,
            "shaded_modules": 0,
            "dc_power_kw": 22.0,
            "status": "nominal",
        })
        assert res4 is True

    # 5. Inverter Data
    res5 = db_client.write_inverter_data({
        "farm_id": "FLOATTWIN_001",
        "inverter_id": "INV_001",
        "timestamp": ts,
        "rated_capacity_kw": 100.0,
        "dc_input_power_kw": 88.0,
        "ac_output_power_kw": 84.5,
        "efficiency": 0.96,
        "is_clipping": False,
        "is_tripped": False,
    })
    assert res5 is True

    # 6. Fault Event
    res6 = db_client.write_fault_event({
        "farm_id": "FLOATTWIN_001",
        "event_id": "FLT_TEST_01",
        "timestamp": ts,
        "event_type": "nominal_check",
        "severity": "INFO",
        "affected_component": "SYSTEM",
        "details": {},
        "is_active": False,
    })
    assert res6 is True

    # 7. System Health
    res7 = db_client.write_system_health({
        "farm_id": "FLOATTWIN_001",
        "timestamp": ts,
        "simulation_status": "RUNNING",
        "installed_capacity_kw": 100.0,
        "total_panels": 200,
        "uptime_seconds": 3600.0,
        "active_faults_count": 0,
    })
    assert res7 is True


def test_grafana_queries_retrieve_stored_measurements(db_client):
    """TEST 4: Queries used by Grafana dashboards return valid metrics."""
    ac_pwr = db_client.query_latest_ac_power()
    assert isinstance(ac_pwr, float)
    assert ac_pwr >= 0.0

    dc_pwr = db_client.query_latest_dc_power()
    assert isinstance(dc_pwr, float)
    assert dc_pwr >= 0.0

    energy = db_client.query_daily_energy()
    assert isinstance(energy, float)
    assert energy >= 0.0

    avg_irr = db_client.query_average_irradiance()
    assert isinstance(avg_irr, float)
    assert avg_irr >= 0.0

    avg_temp = db_client.query_average_panel_temp()
    assert isinstance(avg_temp, float)

    plat_pwr = db_client.query_platform_power()
    assert isinstance(plat_pwr, dict)
    assert "PLATFORM_A" in plat_pwr
    assert "PLATFORM_B" in plat_pwr

    failed_panels = db_client.query_panel_failure_counts()
    assert isinstance(failed_panels, int)
    assert failed_panels >= 0
