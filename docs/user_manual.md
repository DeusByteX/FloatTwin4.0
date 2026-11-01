# FloatTwin 4.0 - Operational User Manual

## 1. Operating the Simulator and Digital Twin
FloatTwin 4.0 provides a single unified entry point `main.py` to launch the digital twin framework with any of the 10 experimental scenarios.

### CLI Syntax
```powershell
.\.venv\Scripts\python.exe main.py [OPTIONS]
```

### Options:
- `--scenario <NAME>`: One of the 10 scenario identifiers:
  - `exp01_normal_sunny` (Default baseline)
  - `exp02_cloudy_variable`
  - `exp03_high_ambient_temp`
  - `exp04_elevated_water_temp`
  - `exp05_floating_vs_ground`
  - `exp06_panel_degradation`
  - `exp07_inverter_efficiency_loss`
  - `exp08_communication_interruption`
  - `exp09_communication_recovery`
  - `exp10_combined_abnormalities`
- `--duration <HOURS>`: Duration in simulated hours (e.g. `24.0`, `1.0`, `0.5`).
- `--no-mqtt`: Disables network publishing to MQTT broker.
- `--no-api`: Disables background FastAPI server.
- `--port <PORT>`: Port for REST diagnostics API (Default: `8000`).

---

## 2. Inspecting the Live Digital Twin State

### REST API Endpoints:
- `http://127.0.0.1:8000/health`: System health and uptime.
- `http://127.0.0.1:8000/state`: Complete current synchronized virtual state.
- `http://127.0.0.1:8000/metrics`: Analytical KPIs (Power, PR, Cooling offset, Cumulative energy).
- `http://127.0.0.1:8000/diagnostics`: State transitions, stale message drops, sync latency.
