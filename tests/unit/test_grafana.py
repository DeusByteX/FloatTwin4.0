"""
Unit Tests for FloatTwin 4.0 Grafana Dashboards (Version 0.7).
Validates JSON syntax, dashboard UIDs, panel definitions, and provisioning YAML configurations.
"""
import json
from pathlib import Path
import yaml
import pytest

DASHBOARDS_DIR = Path("grafana/dashboards")
PROVISIONING_DIR = Path("grafana/provisioning")

REQUIRED_DASHBOARDS = [
    ("dashboard1_farm_overview.json", "floattwin_farm_overview", "FloatTwin 4.0 - Farm Overview"),
    ("dashboard2_environmental_monitoring.json", "floattwin_environmental_monitoring", "FloatTwin 4.0 - Environmental Monitoring"),
    ("dashboard3_electrical_monitoring.json", "floattwin_electrical_monitoring", "FloatTwin 4.0 - Electrical Monitoring"),
    ("dashboard4_digital_twin_monitoring.json", "floattwin_digital_twin_monitoring", "FloatTwin 4.0 - Digital Twin Monitoring"),
    ("dashboard5_decision_maintenance.json", "floattwin_decision_maintenance", "FloatTwin 4.0 - Decision and Maintenance"),
]


@pytest.mark.parametrize("filename,expected_uid,expected_title", REQUIRED_DASHBOARDS)
def test_dashboard_json_integrity(filename, expected_uid, expected_title):
    path = DASHBOARDS_DIR / filename
    assert path.exists(), f"Dashboard file {filename} does not exist"

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data.get("uid") == expected_uid
    assert data.get("title") == expected_title
    panels = data.get("panels", [])
    assert len(panels) >= 5, f"Dashboard {filename} must contain at least 5 panels"

    # Verify each panel has valid type and title
    for p in panels:
        assert "type" in p
        assert "title" in p
        assert p["title"].strip() != ""


def test_datasource_provisioning_yaml():
    path = PROVISIONING_DIR / "datasources" / "datasource.yaml"
    assert path.exists()
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    assert data["apiVersion"] == 1
    ds_list = data.get("datasources", [])
    assert len(ds_list) >= 1
    assert ds_list[0]["name"] == "InfluxDB_FloatTwin"
    assert ds_list[0]["type"] == "influxdb"


def test_dashboards_provisioning_yaml():
    path = PROVISIONING_DIR / "dashboards" / "dashboards.yaml"
    assert path.exists()
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    assert data["apiVersion"] == 1
    providers = data.get("providers", [])
    assert len(providers) >= 1
    assert providers[0]["name"] == "FloatTwin Industrial Monitoring Suite"
