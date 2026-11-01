# FloatTwin 4.0 - Time-Series Database Architecture and Operation Manual

## 1. Overview
FloatTwin 4.0 utilizes InfluxDB 2.7+ as its primary time-series engine, coupled with an automated local SQLite persistence fallback. This dual architecture ensures that telemetry is safely stored with nanosecond precision in industrial deployments while maintaining local offline reproducibility when containers are inactive.

---

## 2. Measurement Schemas

| Measurement | Tags (Indexed) | Fields (Values) | Retention |
|---|---|---|---|
| `environmental_telemetry` | `farm_id`, `asset_id` | `solar_irradiance` (float), `ambient_temp` (float), `water_temp` (float), `humidity` (float), `wind_speed` (float) | 30 Days |
| `electrical_telemetry` | `farm_id`, `asset_id` | `dc_power` (float), `ac_power` (float), `dc_voltage` (float), `dc_current` (float), `cell_temp` (float), `cooling_offset` (float), `efficiency` (float), `energy_kwh` (float), `power_deficit` (float), `pr` (float) | 30 Days |
| `farm_status` | `farm_id`, `status` | `heartbeat_seq` (int), `uptime_seconds` (float), `active_alerts` (int) | 30 Days |
| `twin_state` | `farm_id`, `status` | `generation_kw` (float), `irradiance` (float), `cell_temp` (float), `water_temp` (float), `active_alerts` (int), `sync_latency_ms` (float) | 30 Days |
| `anomaly_events` | `farm_id`, `severity`, `category` | `condition` (string), `message` (string) | 90 Days |
| `decision_events` | `farm_id`, `severity` | `action` (string), `reason` (string) | 90 Days |
| `experiment_results` | `run_id`, `scenario_name` | `duration_hours` (float), `total_energy_kwh` (float), `average_pr` (float) | Indefinite |

---

## 3. High-Cardinality Avoidance
All dynamic numerical measurements (irradiance, power, temperature) are strictly stored as **fields**, never as tags. Tags are reserved for static categorizations (`farm_id`, `asset_id`, `severity`, `status`), keeping series cardinality below 50 series keys across the entire farm.

---

## 4. Backup & Restore

### InfluxDB CLI Backup:
```bash
influx backup /var/backups/influxdb/ --org floattwin_org --token floattwin-super-secret-admin-token-2026
```

### InfluxDB CLI Restore:
```bash
influx restore /var/backups/influxdb/ --org floattwin_org --token floattwin-super-secret-admin-token-2026
```

### SQLite Local Fallback Export:
```powershell
.\.venv\Scripts\python.exe -c "from database.local_store import LocalDatabaseStore; from pathlib import Path; db = LocalDatabaseStore(); db.export_table_csv('electrical_telemetry', Path('experiments/exports/electrical.csv'))"
```
