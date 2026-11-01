# Changelog - FloatTwin 4.0

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.3.0] - 2026-11-01
### Completed
- Full regression verification: 59 passed tests across unit, integration, and end-to-end suites.
- Acceptance checklist compliance verification.
- Release tagged as `v4.0.0`.

## [1.2.0] - 2026-11-01
### Added
- Complete IEEE conference manuscript (`research/manuscript.tex`) in standard IEEEtran format.
- Authoritative peer-reviewed BibTeX bibliography (`research/references.bib`) with verified DOIs.
- Comprehensive research documentation: `literature_review.md`, `research_gap.md`, `methodology.md`.

## [1.1.0] - 2026-11-01
### Added
- Automated scenario runner (`experiments/runner.py`) executing all 10 benchmark scenarios (172,800 telemetry records).
- Exported raw CSV telemetry datasets in `experiments/results/` and summary matrix in `experiments/exports/`.
- Generated 5 publication-quality figures at 300 DPI in `research/figures/`.
- Scientific analysis report in `research/results_analysis.md`.

## [1.0.0] - 2026-11-01
### Added
- Integrated master application (`main.py`) executing the entire cyber-physical lifecycle.
- Production Docker Compose manifest (`docker-compose.yml`) for Mosquitto, InfluxDB, Node-RED, and Grafana.
- PowerShell scripts: `setup.ps1`, `start.ps1`, `stop.ps1`, `test.ps1`, `demo.ps1`.
- Complete documentation suite (`installation.md`, `user_manual.md`, `troubleshooting.md`, `testing.md`, `API.md`).
- End-to-end integration tests (`test_full_pipeline.py`).

## [0.9.0] - 2026-11-01
### Added
- Scikit-learn Isolation Forest unsupervised anomaly detection module (`analytics/anomaly_detection.py`).
- Performance and classification evaluation metrics (`analytics/metrics.py`).
- Nighttime false-positive suppression logic for solar assets.
- Ground-truth evaluation testing with zero data leakage.

## [0.8.0] - 2026-11-01
### Added
- Explainable rule-based decision engine (`analytics/decision_engine.py`).
- Low-irradiance false positive alarm suppression.
- Thermal overheat and pontoon inspection advisories.
- Multi-tier power deficit and cleaning/drone inspection triage recommendations.
- Inverter efficiency degradation diagnostic rules.

## [0.7.0] - 2026-11-01
### Added
- Five industrial Grafana dashboards JSON in `grafana/dashboards/`.
- Automated data source and dashboard provisioning manifests.
- Dashboard operational manual in `docs/dashboards.md`.

## [0.6.0] - 2026-11-01
### Added
- InfluxDB v2 time-series integration client (`database/influx_client.py`).
- SQLite local store fallback (`database/local_store.py`) enabling offline development without Docker.
- Seven measurement schemas, automated shell provisioning script, and analytical Flux queries.

## [0.5.0] - 2026-11-01
### Added
- Stateful Digital Twin representation (`digital_twin/twin_model.py`) and state machine (`digital_twin/state_manager.py`).
- High-water mark timestamp guard rejecting out-of-order stale telemetry.
- Telemetry freshness watchdog transitioning to `STALE_TELEMETRY` after 15s inactivity.
- Bidirectional synchronizer (`digital_twin/synchronization.py`) and read-only FastAPI diagnostics endpoints (`digital_twin/api.py`).

## [0.4.0] - 2026-11-01
### Added
- Production Node-RED orchestration flow (`node_red/flows.json`).
- Schema validation, 6-path topic switch router, InfluxDB line-protocol transformations, and global error catch handler.
- Node-RED setup instructions in `node_red/README.md`.

## [0.3.0] - 2026-11-01
### Added
- Standardized MQTT JSON topic schemas (`mqtt/schemas.py`).
- Paho MQTT resilient publisher and ingestion subscriber (`mqtt/publisher.py`, `mqtt/subscriber.py`).
- Mosquitto configuration and manual testing guide (`docs/mqtt_testing.md`).

## [0.2.0] - 2026-11-01
### Added
- Diurnal microclimate environmental simulation (`simulation/environment.py`).
- IEC standard PV DC mathematical power derating model and NOCT cell temperature estimation (`simulation/solar_model.py`).
- Floating solar thermal heat sink cooling offset model ($\Delta T_{water}$).
- Inverter conversion and 100 kW power clipping (`simulation/inverter.py`).
- Ten benchmark experimental scenario injectors (`simulation/scenarios.py`).

## [0.1.0] - 2026-11-01
### Added
- Project foundation directory layout according to Industry 4.0 specifications.
- Declarative YAML configuration files (`simulation.yaml`, `mqtt.yaml`, `database.yaml`).
- Pinned dependency manifest (`requirements.txt`).
- Project documentation: `README.md`, `DEVELOPMENT_LOG.md`, `VERSION_STATUS.md`.
