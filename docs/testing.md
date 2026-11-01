# FloatTwin 4.0 - Testing Manual

## 1. Running the Automated Test Suite
The project includes a comprehensive Pytest suite spanning unit, integration, and end-to-end tests:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## 2. Test Directory Breakdown
- `tests/unit/test_config.py`: Configuration loading and schema validation.
- `tests/unit/test_solar_simulation.py`: Physics equations, NOCT, floating cooling advantage, inverter clipping.
- `tests/unit/test_mqtt.py`: Pydantic message schemas, bounds checking, serialization.
- `tests/unit/test_node_red.py`: Node-RED flow JSON integrity, routing, error catch nodes.
- `tests/unit/test_digital_twin.py`: Synchronized state machine, high-water mark stale guards, freshness watchdog.
- `tests/unit/test_database.py`: InfluxDB client, SQLite local fallback, Flux queries, CSV exports.
- `tests/unit/test_grafana.py`: Dashboard JSON schemas, panel definitions, auto-provisioning YAML.
- `tests/unit/test_decision_engine.py`: Explainable rules, false positive suppression, multi-tier alerts.
- `tests/unit/test_machine_learning.py`: Isolation Forest anomaly detector, train/test independence, F1 metrics.
- `tests/end_to_end/test_full_pipeline.py`: Complete cyber-physical lifecycle, fault injection, and recovery.
