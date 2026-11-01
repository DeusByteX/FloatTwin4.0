# FloatTwin 4.0 - Industrial Grafana Dashboards Guide

## 1. Dashboard Overview
FloatTwin 4.0 provides 5 dedicated industrial monitoring dashboards designed for plant operators, digital twin engineers, and maintenance personnel.

### Dashboard 1 — Farm Overview (`floattwin_farm_overview`)
- **Key Metrics**: Farm Identity (100 kWp), Operational Status, Current AC & DC Power, Inverter Efficiency, Daily Generation, Active Alerts.
- **Visuals**: Synchronized AC vs DC generation curves and Irradiance-to-Power correlation charts.

### Dashboard 2 — Environmental Monitoring (`floattwin_environmental_monitoring`)
- **Key Metrics**: Solar Irradiance ($W/m^2$), Ambient Temperature ($^\circ C$), Reservoir Water Temperature ($^\circ C$), Relative Humidity ($\%$), Wind Speed ($m/s$).
- **Visuals**: Diurnal irradiance curve and reservoir thermal lag analysis.

### Dashboard 3 — Electrical Monitoring (`floattwin_electrical_monitoring`)
- **Key Metrics**: DC Voltage, DC Current, AC Grid Output, Inverter Efficiency, Performance Ratio ($PR$), Power Deficit ($kW$).
- **Visuals**: Expected vs. Observed power deviation and string electrical profiles.

### Dashboard 4 — Digital Twin Monitoring (`floattwin_digital_twin_monitoring`)
- **Key Metrics**: Twin Status (`ONLINE`, `STALE_TELEMETRY`, `FAULT`), Sync Latency ($ms$), Mirrored Virtual Generation, Uptime.
- **Visuals**: Synchronization latency history and digital mirror tracking.

### Dashboard 5 — Decision & Maintenance (`floattwin_decision_maintenance`)
- **Key Metrics**: Critical Anomalies, Warning Alerts, Recommended Actions Count, Hourly Average Power Deficit.
- **Visuals**: Predictive maintenance triage tables and real-time anomaly incident log.

---

## 2. Auto-Provisioning & Manual Import
Dashboards are automatically provisioned in Docker Compose using `/grafana/provisioning`.
To import manually into an existing Grafana instance:
1. Open Grafana (`http://localhost:3000`).
2. Navigate to **Dashboards** -> **New** -> **Import**.
3. Upload any of the 5 JSON files in `grafana/dashboards/`.
