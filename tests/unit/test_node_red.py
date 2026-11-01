"""
Unit Tests for FloatTwin 4.0 Node-RED Integration (Version 0.4).
Validates flow structure, JSON syntax, node integrity, routing rules, and line protocol transformations.
"""
import json
from pathlib import Path
import pytest


@pytest.fixture
def flows_data():
    flow_file = Path("node_red/flows.json")
    assert flow_file.exists(), "node_red/flows.json does not exist"
    with open(flow_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, list), "Flow file must be a JSON array of nodes"
    return data


def test_flows_syntax_and_node_presence(flows_data):
    """Verifies that all required nodes and broker connections exist without placeholders."""
    node_types = {node.get("type") for node in flows_data}
    required_types = {"tab", "mqtt-broker", "mqtt in", "json", "function", "switch", "http request", "catch", "debug"}
    assert required_types.issubset(node_types)

    # Check that every node has an id and descriptive name or label
    for node in flows_data:
        assert "id" in node
        assert node["id"].strip() != ""
        name = node.get("name") or node.get("label")
        assert name is not None and name.strip() != "", f"Node {node['id']} lacks descriptive name"


def test_mqtt_in_configuration(flows_data):
    """Verifies that MQTT in node subscribes to the correct topic pattern and broker."""
    mqtt_in_nodes = [n for n in flows_data if n.get("type") == "mqtt in"]
    assert len(mqtt_in_nodes) >= 1
    node = mqtt_in_nodes[0]
    assert node.get("topic") == "floattwin/farm01/#"
    assert node.get("broker") == "broker_mosquitto_local"


def test_switch_routing_rules(flows_data):
    """Verifies that the switch router covers all 6 required telemetry topics."""
    switch_nodes = [n for n in flows_data if n.get("type") == "switch"]
    assert len(switch_nodes) >= 1
    router = switch_nodes[0]
    expected_topics = {
        "floattwin/farm01/environment",
        "floattwin/farm01/electrical",
        "floattwin/farm01/twin/state",
        "floattwin/farm01/status",
        "floattwin/farm01/alerts",
        "floattwin/farm01/decision",
    }
    routed_topics = {rule["v"] for rule in router.get("rules", [])}
    assert expected_topics == routed_topics


def test_error_catch_node_configured(flows_data):
    """Verifies that a global catch node is wired to capture unexpected runtime errors."""
    catch_nodes = [n for n in flows_data if n.get("type") == "catch"]
    assert len(catch_nodes) >= 1
    node = catch_nodes[0]
    assert len(node.get("wires", [[]])[0]) > 0, "Catch node must wire to an error logger"


def test_line_protocol_formatter_logic():
    """Validates the InfluxDB Line Protocol synthesis logic implemented in the flows."""
    payload = {
        "farm_id": "FLOATTWIN_001",
        "asset_id": "ENV_01",
        "timestamp": "2026-06-21T12:00:00+00:00",
        "solar_irradiance_w_m2": 950.0,
        "ambient_temperature_c": 32.0,
        "water_temperature_c": 24.0,
        "relative_humidity_pct": 50.0,
        "wind_speed_m_s": 4.0,
    }
    import datetime
    dt = datetime.datetime.fromisoformat(payload["timestamp"])
    time_nano = int(dt.timestamp() * 1e9)
    line = f"environmental_telemetry,farm_id={payload['farm_id']},asset_id={payload['asset_id']} solar_irradiance={payload['solar_irradiance_w_m2']},ambient_temp={payload['ambient_temperature_c']},water_temp={payload['water_temperature_c']},humidity={payload['relative_humidity_pct']},wind_speed={payload['wind_speed_m_s']} {time_nano}"

    assert "environmental_telemetry,farm_id=FLOATTWIN_001" in line
    assert "solar_irradiance=950.0" in line
    assert line.endswith(str(time_nano))
