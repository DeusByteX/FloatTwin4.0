# FloatTwin 4.0 - Troubleshooting and Diagnostic Resolution

| Symptom | Probable Cause | Diagnostic Command / Resolution |
|---|---|---|
| `docker: The term 'docker' is not recognized` | Docker is not installed or not added to system PATH | FloatTwin natively runs standalone in Python. Launch using `.\scripts\start.ps1` or `python main.py --no-mqtt`. |
| `paho.mqtt: Connection refused [WinError 10061]` | Local Mosquitto broker service is not active | FloatTwin automatically falls back to internal direct pipeline. To enable MQTT, run `docker-compose up -d mosquitto` or run Mosquitto daemon. |
| `Twin status displays STALE_TELEMETRY` | Telemetry transmission has stalled past `stale_data_timeout_seconds` (15s) | Check publisher health or inspect `http://localhost:8000/diagnostics` for network interruption. |
| `Power Deficit Warning / Critical Alert` | Panel degradation, inverter efficiency drop, or extreme heat injected | Inspect active scenario in `main.py` or review Grafana Dashboard 5 for triage recommendations. |
| `FastAPI port 8000 already in use` | Another process is occupying port 8000 | Specify a custom port via `--port 8080`. |
