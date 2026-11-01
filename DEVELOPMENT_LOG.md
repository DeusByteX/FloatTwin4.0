# FloatTwin 4.0 - Development Log

## Chronological Project Execution Record

### 2026-11-01 - Milestone 0.1: Project Foundation & Environment Setup
- **Architectural Decision**: Adopted modular, loosely coupled architecture separating physical PV simulation, MQTT broker routing, Node-RED orchestration, stateful Digital Twin core, InfluxDB persistence, and Grafana visualization.
- **Environment Inspection**:
  - Host OS: Windows.
  - Python: 3.11.9 detected.
  - Git: 2.56.0.windows.2 initialized.
  - Docker: Not detected on system PATH. Implemented local native Python execution and simulation mode alongside Docker Compose orchestration manifests.
- **Virtual Environment**: Initialized Python 3.11 virtual environment at `.venv/`.
- **Dependencies Defined**: Pinned production-grade dependencies in `requirements.txt` (`paho-mqtt`, `pyyaml`, `pydantic`, `fastapi`, `uvicorn`, `influxdb-client`, `scikit-learn`, `numpy`, `pandas`, `matplotlib`, `scipy`, `pytest`).
