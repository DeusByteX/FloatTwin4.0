# FloatTwin 4.0 - Node-RED Telemetry Orchestration

This directory contains the production Node-RED flows for ingesting, validating, transforming, and multi-routing floating solar farm telemetry.

---

## 1. Flow Overview
The orchestration flow (`flows.json`) performs:
1. **MQTT Ingestion**: Subscribes to wildcard namespace `floattwin/farm01/#`.
2. **JSON Parsing & Validation**: Ensures payloads conform to FloatTwin schema requirements (`farm_id`, `timestamp`, `source_type="simulated"`). Rejects corrupted or non-simulated packets to a quarantine log.
3. **Dynamic Topic Routing**: Distributes traffic across 6 dedicated processing pipelines:
   - `floattwin/farm01/environment` -> Environmental measurements
   - `floattwin/farm01/electrical` -> Array generation & inverter measurements
   - `floattwin/farm01/twin/state` -> Synchronized Digital Twin state records
   - `floattwin/farm01/status` -> Plant operational heartbeat & uptime
   - `floattwin/farm01/alerts` -> Anomaly & threshold violation events
   - `floattwin/farm01/decision` -> Predictive maintenance advisory actions
4. **InfluxDB Formatting**: Transforms JSON payloads into InfluxDB Line Protocol with nanosecond precision timestamps.
5. **Persistence Write**: Dispatches batched HTTP POST writes to the InfluxDB v2 `/api/v2/write` endpoint.
6. **Resilient Error Isolation**: Employs a global Catch node so malformed messages never crash the runtime.

---

## 2. Importing into Node-RED

### Option A: Local Node-RED Installation
1. Start Node-RED:
   ```bash
   node-red
   ```
2. Open your web browser at `http://localhost:1880`.
3. Click the top-right hamburger menu (`≡`) -> **Import**.
4. Select the **clipboard** tab, then copy and paste the contents of `flows.json`, or browse and upload `flows.json`.
5. Select **Import to new flow**, then click **Import**.
6. Click the red **Deploy** button in the top right corner.

### Option B: Docker Container
When launched via `docker-compose up -d`, the `flows.json` is automatically mapped into the container's data directory.
