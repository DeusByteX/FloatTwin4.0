"""
Unit Tests for FloatTwin 4.0 Database Persistence (Version 0.6).
Validates writing, reading, timestamp integrity, query filtering, and CSV export.
"""
from pathlib import Path
import pytest
from database.influx_client import FloatTwinDatabaseClient
from database.local_store import LocalDatabaseStore


@pytest.fixture
def temp_db(tmp_path):
    db_file = tmp_path / "test_floattwin.db"
    return LocalDatabaseStore(str(db_file))


@pytest.fixture
def db_client(tmp_path):
    from config.loader import load_database_config
    cfg = load_database_config()
    cfg.local_fallback.sqlite_path = str(tmp_path / "test_client_db.db")
    return FloatTwinDatabaseClient(config=cfg)


def test_insert_and_query_environmental(temp_db):
    data = {
        "farm_id": "FLOATTWIN_001",
        "asset_id": "ENV_01",
        "timestamp": "2026-06-21T12:00:00+00:00",
        "solar_irradiance_w_m2": 950.0,
        "ambient_temperature_c": 32.5,
        "water_temperature_c": 24.2,
        "relative_humidity_pct": 52.0,
        "wind_speed_m_s": 4.1,
    }
    temp_db.insert_environmental(data)
    rows = temp_db.query_table("environmental_telemetry", limit=10)
    assert len(rows) == 1
    assert rows[0]["farm_id"] == "FLOATTWIN_001"
    assert rows[0]["solar_irradiance"] == 950.0
    assert rows[0]["timestamp"] == "2026-06-21T12:00:00+00:00"


def test_insert_and_query_electrical(temp_db):
    data = {
        "farm_id": "FLOATTWIN_001",
        "asset_id": "ELEC_01",
        "timestamp": "2026-06-21T12:00:05+00:00",
        "dc_power_kw": 88.0,
        "ac_output_power_kw": 84.48,
        "dc_voltage_v": 810.0,
        "dc_current_a": 108.6,
        "cell_temperature_c": 44.5,
        "cooling_offset_c": 5.2,
        "inverter_efficiency": 0.96,
        "cumulative_energy_kwh": 210.5,
        "power_deficit_kw": 0.0,
        "performance_ratio": 0.84,
    }
    temp_db.insert_electrical(data)
    rows = temp_db.query_table("electrical_telemetry", limit=10)
    assert len(rows) == 1
    assert rows[0]["dc_power"] == 88.0
    assert rows[0]["ac_power"] == 84.48
    assert rows[0]["cooling_offset"] == 5.2


def test_insert_and_query_twin_state(temp_db):
    data = {
        "farm_id": "FLOATTWIN_001",
        "timestamp": "2026-06-21T12:00:10+00:00",
        "twin_status": "ONLINE",
        "generation_kw": 84.48,
        "irradiance_w_m2": 950.0,
        "cell_temperature_c": 44.5,
        "water_temperature_c": 24.2,
        "active_alerts": 0,
        "sync_latency_ms": 15.2,
    }
    temp_db.insert_twin_state(data)
    rows = temp_db.query_table("twin_state", limit=10)
    assert len(rows) == 1
    assert rows[0]["twin_status"] == "ONLINE"
    assert rows[0]["generation_kw"] == 84.48


def test_database_client_graceful_fallback(db_client):
    """Database client must automatically fall back to local storage when InfluxDB daemon is offline."""
    data = {
        "farm_id": "FLOATTWIN_001",
        "asset_id": "ENV_01",
        "timestamp": "2026-06-21T12:00:00+00:00",
        "solar_irradiance_w_m2": 800.0,
        "ambient_temperature_c": 30.0,
        "water_temperature_c": 23.0,
        "relative_humidity_pct": 50.0,
        "wind_speed_m_s": 3.0,
    }
    ok = db_client.write_environmental(data)
    assert ok is True
    # Verify local persistence stored the point
    records = db_client.query_recent("environmental_telemetry")
    assert len(records) == 1
    assert records[0]["solar_irradiance"] == 800.0


def test_csv_export_from_database(temp_db, tmp_path):
    """Verifies exporting historical measurements to CSV format."""
    for i in range(5):
        temp_db.insert_environmental({
            "farm_id": "FLOATTWIN_001",
            "asset_id": "ENV_01",
            "timestamp": f"2026-06-21T12:0{i}:00+00:00",
            "solar_irradiance_w_m2": 800.0 + i * 10,
            "ambient_temperature_c": 30.0 + i,
            "water_temperature_c": 23.0,
            "relative_humidity_pct": 50.0,
            "wind_speed_m_s": 3.0,
        })

    export_path = tmp_path / "exports" / "test_env_export.csv"
    res_path = temp_db.export_table_csv("environmental_telemetry", export_path)

    assert res_path.exists()
    import pandas as pd
    df = pd.read_csv(res_path)
    assert len(df) == 5
    assert "solar_irradiance" in df.columns
