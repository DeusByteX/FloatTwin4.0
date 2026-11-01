# FloatTwin 4.0 — Node-RED Integration and Ingestion Architecture

## 1. Overview and Operational Role

**Node-RED** serves as the central Industrial IoT (IIoT) edge integration engine in FloatTwin 4.0. It acts as the intelligent event broker between the MQTT message bus and the InfluxDB time-series storage layer.

### Core Responsibilities:
1. **MQTT Telemetry Subscription**: Listens continuously to `floattwin/farm01/#` on port `1883`.
2. **Syntactic and Semantic Validation**: Checks JSON payload structure, validates ISO-8601 timestamps, and ensures farm identifier consistency.
3. **Multi-Topic Dynamic Routing**: Directs payloads to dedicated transformation nodes based on topic.
4. **InfluxDB Line Protocol Synthesis**: Converts nested JSON dictionaries into optimized InfluxDB Line Protocol strings with high-precision nanosecond timestamps.
5. **Direct InfluxDB v2 Insertion**: Posts data to `http://influxdb:8086/api/v2/write` authenticated with Bearer tokens.
6. **Dead-Letter Logging & Error Catching**: Intercepts malformed packets, invalid timestamps, or network exceptions, logging them to a dedicated debug node without crashing the pipeline.

---

## 2. Architecture & Flow Diagram

```mermaid
flowchart TD
    subgraph MQTT_Broker ["Eclipse Mosquitto (Port 1883)"]
        TOPIC["floattwin/farm01/#"]
    end

    subgraph Node_RED_Engine ["Node-RED Edge Pipeline"]
        IN["MQTT In: floattwin/farm01/#"] --> PARSE["JSON Parser"]
        PARSE --> VALIDATE{"Validate Timestamp & Farm ID"}
        
        VALIDATE -->|Invalid| DEAD["Dead Letter & Error Logger"]
        VALIDATE -->|Valid| ROUTER["Primary Switch Router"]
        VALIDATE -->|Valid| SUBROUTER["Subsystems Switch Router"]

        ROUTER -->|/environment| ENV_F["Format Environmental Line"]
        ROUTER -->|/electrical| ELEC_F["Format Electrical Line"]
        ROUTER -->|/twin/state| TWIN_F["Format Twin State Line"]
        ROUTER -->|/status| STATUS_F["Process System Health"]
        ROUTER -->|/alerts| FAULT_F["Process Fault Events"]
        ROUTER -->|/decision| DEC_F["Process Decision Events"]

        SUBROUTER -->|/panels| PANEL_F["Format Panel Line"]
        SUBROUTER -->|/platforms| PLAT_F["Format Platform Line"]
        SUBROUTER -->|/inverters| INV_F["Format Inverter Line"]
        SUBROUTER -->|/faults| FAULT_F
        SUBROUTER -->|/system/status| STATUS_F

        ENV_F --> HTTP_INFLUX["HTTP Request: InfluxDB v2 API"]
        ELEC_F --> HTTP_INFLUX
        TWIN_F --> HTTP_INFLUX
        STATUS_F --> HTTP_INFLUX
        FAULT_F --> HTTP_INFLUX
        DEC_F --> HTTP_INFLUX
        PANEL_F --> HTTP_INFLUX
        PLAT_F --> HTTP_INFLUX
        INV_F --> HTTP_INFLUX

        CATCH["Global Error Catch Node"] -.-> DEAD
    end

    subgraph Time_Series_Storage ["InfluxDB 2.x (Port 8086)"]
        HTTP_INFLUX --> BUCKET[("Bucket: floattwin_telemetry")]
    end
```

---

## 3. Node Inventory and Functional Mapping

The complete pipeline is packaged in `node_red/flows.json` and consists of 18 configured nodes organized across three tabs:

### 3.1 Ingestion Tab (`tab_floattwin_ingestion`)
- **`broker_mosquitto_local`** (`mqtt-broker`): Connects to `mosquitto:1883`, auto-reconnects, clean session.
- **`node_mqtt_all_in`** (`mqtt in`): Subscribes to wildcard pattern `floattwin/farm01/#` with QoS 1.
- **`node_json_parser`** (`json`): Decodes binary/UTF-8 JSON string into a native JavaScript object (`msg.payload`).
- **`node_schema_validator`** (`function`):
  - Validates `msg.payload.farm_id` and `msg.payload.timestamp`.
  - Verifies `new Date(msg.payload.timestamp)` is valid.
  - Derives `msg.unix_ns` ($t_{\text{ms}} \times 10^6$) for InfluxDB precision.
  - Rejects invalid payloads to output 2 (dead-letter).
- **`node_global_error_catch`** (`catch`): Listens for unhandled exceptions across all nodes and routes them to the error logger.
- **`node_error_logger`** (`debug`): Outputs dead-letter events and rejected schemas to sidebar and stdout console.

### 3.2 Routing & Formatting Nodes
- **`node_topic_router`** (`switch`): Routes standard telemetry topics (`environment`, `electrical`, `twin/state`, `status`, `alerts`, `decision`).
- **`node_subsystems_router`** (`switch`): Routes asset-specific telemetry topics (`panels`, `platforms`, `inverters`, `faults`, `system/status`).
- **`node_format_env_line`** (`function`): Constructs `environmental_data` measurement string.
- **`node_format_elec_line`** (`function`): Constructs `electrical_data` measurement string.
- **`node_format_panel_line`** (`function`): Constructs `panel_data` measurement string with integer panel counts (`i` suffix).
- **`node_format_platform_line`** (`function`): Constructs `platform_data` measurement string tagged by `platform_id` and `status`.
- **`node_format_inverter_line`** (`function`): Constructs `inverter_data` measurement string.
- **`node_format_twin_line`** (`function`): Constructs `twin_state` measurement string.
- **`node_process_fault`** (`function`): Constructs `fault_events` measurement string and logs warning alerts.
- **`node_process_status`** (`function`): Constructs `system_health` measurement string.

### 3.3 Storage Tab (`tab_floattwin_influxdb`)
- **`node_influx_writer`** (`http request`):
  - Target URL: `http://influxdb:8086/api/v2/write?org=floattwin&bucket=floattwin_telemetry&precision=ns`
  - Method: `POST`
  - Headers: `Authorization: Token floattwin-super-secret-admin-token-2026`, `Content-Type: text/plain; charset=utf-8`
- **`node_debug_influx_res`** (`debug`): Monitors InfluxDB HTTP status codes (204 No Content for successful writes).

---

## 4. InfluxDB Line Protocol Formatting Rules

Node-RED ensures strict adherence to the InfluxDB Line Protocol grammar:
$$\text{measurement}[,\text{tag\_key}=\text{tag\_val}\dots]\ \text{field\_key}=\text{field\_val}\dots\ [\text{timestamp\_ns}]$$

### Example Transformations:

**Input JSON (`floattwin/farm01/electrical`):**
```json
{
  "farm_id": "FLOATTWIN_001",
  "asset_id": "ELEC_01",
  "timestamp": "2026-06-21T12:00:00+00:00",
  "dc_power_kw": 87.42,
  "ac_output_power_kw": 83.92,
  "dc_voltage_v": 680.50,
  "dc_current_a": 128.46,
  "cell_temperature_c": 44.85,
  "cooling_offset_c": 7.35,
  "inverter_efficiency": 0.96,
  "cumulative_energy_kwh": 412.85,
  "instantaneous_power_deficit_kw": 0.00,
  "performance_ratio": 0.883
}
```

**Synthesized Line Protocol:**
```text
electrical_data,farm_id=FLOATTWIN_001,asset_id=ELEC_01 dc_power=87.42,ac_power=83.92,dc_voltage=680.50,dc_current=128.46,cell_temp=44.85,cooling_offset=7.35,efficiency=0.96,energy_kwh=412.85,power_deficit=0.00,performance_ratio=0.883 1782043200000000000
```

---

## 5. Deployment and Import Instructions

### Option A: Automatic via Docker Compose
When launched via `docker compose up -d`, Node-RED automatically mounts `node_red/flows.json` to `/data/flows.json` within the container.

### Option B: Manual UI Import
1. Open Node-RED in your web browser: `http://localhost:1880`.
2. Click the hamburger menu (top right) $\rightarrow$ **Import**.
3. Select **Clipboard** or click **select a file to import**.
4. Browse to `node_red/flows.json` and upload.
5. Choose **Import to: Existing nodes / Replace**, then click **Import**.
6. Click the red **Deploy** button in the top right header.

### Option C: Validating via Unit Tests
Execute the automated test suite to verify flow integrity:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_node_red.py -v
```
