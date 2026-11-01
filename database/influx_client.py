"""
FloatTwin 4.0 - InfluxDB Client with Automatic Local Persistence Fallback.
Handles writing and querying time-series data with InfluxDB Point objects and Flux queries,
supporting the 7 Step 3 measurements and offline SQLite fallback.
"""
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import influxdb_client
from influxdb_client.client.write_api import SYNCHRONOUS

from config.loader import DatabaseConfig, load_database_config
from database.local_store import LocalDatabaseStore
from utils.logger import setup_logger

logger = setup_logger("influx_client")


class FloatTwinDatabaseClient:
    """
    Unified time-series database interface supporting InfluxDB v2
    with automatic fallback to SQLite LocalStore.
    """

    def __init__(self, config: Optional[DatabaseConfig] = None):
        self.config = config or load_database_config()
        self.local_store = LocalDatabaseStore(self.config.local_fallback.sqlite_path)
        self.is_influx_available = False

        self._client: Optional[influxdb_client.InfluxDBClient] = None
        self._write_api = None
        self._query_api = None

        self._init_influx()

    def _init_influx(self):
        try:
            self._client = influxdb_client.InfluxDBClient(
                url=self.config.influxdb.url,
                token=self.config.influxdb.token,
                org=self.config.influxdb.org,
                timeout=2000,  # 2s connect timeout
            )
            if self._client.ping():
                self.is_influx_available = True
                self._write_api = self._client.write_api(write_options=SYNCHRONOUS)
                self._query_api = self._client.query_api()
                logger.info(f"Connected to InfluxDB at {self.config.influxdb.url} (Org: {self.config.influxdb.org})")
            else:
                self.is_influx_available = False
                logger.info("InfluxDB health check failed; local SQLite fallback active.")
        except Exception as e:
            self.is_influx_available = False
            logger.info(f"InfluxDB unavailable ({e}); local SQLite fallback active.")

    # --- Step 3 Measurement Writers ---

    def write_environmental(self, data: Dict[str, Any]) -> bool:
        """Writes environmental_data to InfluxDB and mirrors to SQLite."""
        self.local_store.insert_environmental(data)
        if not self.is_influx_available or not self._write_api:
            return True

        try:
            ts_str = data.get("timestamp") or data.get("last_update") or data.get("last_physical_timestamp")
            ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            point = (
                influxdb_client.Point(self.config.measurements.environmental)
                .tag("farm_id", data.get("farm_id", "FLOATTWIN_001"))
                .tag("asset_id", data.get("asset_id", "ENV_01"))
                .field("solar_irradiance", float(data.get("solar_irradiance_w_m2", 0.0)))
                .field("ambient_temp", float(data.get("ambient_temperature_c", 0.0)))
                .field("water_temp", float(data.get("water_temperature_c", 0.0)))
                .field("humidity", float(data.get("relative_humidity_pct", 0.0)))
                .field("wind_speed", float(data.get("wind_speed_m_s", 0.0)))
                .time(ts, influxdb_client.WritePrecision.NS)
            )
            self._write_api.write(bucket=self.config.influxdb.bucket, record=point)
            return True
        except Exception as e:
            logger.warning(f"Failed writing environmental point to InfluxDB: {e}")
            return False

    def write_electrical(self, data: Dict[str, Any]) -> bool:
        """Writes electrical_data to InfluxDB and mirrors to SQLite."""
        self.local_store.insert_electrical(data)
        if not self.is_influx_available or not self._write_api:
            return True

        try:
            ts_str = data.get("timestamp") or data.get("last_update") or data.get("last_physical_timestamp")
            ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            point = (
                influxdb_client.Point(self.config.measurements.electrical)
                .tag("farm_id", data.get("farm_id", "FLOATTWIN_001"))
                .tag("asset_id", data.get("asset_id", "ELEC_01"))
                .field("dc_power", float(data.get("dc_power_kw", 0.0)))
                .field("ac_power", float(data.get("ac_output_power_kw", data.get("ac_power_kw", 0.0))))
                .field("dc_voltage", float(data.get("dc_voltage_v", 0.0)))
                .field("dc_current", float(data.get("dc_current_a", 0.0)))
                .field("cell_temp", float(data.get("cell_temperature_c", data.get("solar_panel_temperature_c", 0.0))))
                .field("cooling_offset", float(data.get("cooling_offset_c", 0.0)))
                .field("efficiency", float(data.get("inverter_efficiency", data.get("inverter_efficiency_pct", 0.0) / 100.0)))
                .field("energy_kwh", float(data.get("cumulative_energy_kwh", data.get("daily_energy_generation_kwh", 0.0))))
                .field("power_deficit", float(data.get("power_deficit_kw", 0.0)))
                .field("performance_ratio", float(data.get("performance_ratio", 0.0)))
                .time(ts, influxdb_client.WritePrecision.NS)
            )
            self._write_api.write(bucket=self.config.influxdb.bucket, record=point)
            return True
        except Exception as e:
            logger.warning(f"Failed writing electrical point to InfluxDB: {e}")
            return False

    def write_panel_data(self, data: Dict[str, Any]) -> bool:
        """Writes panel_data to InfluxDB and mirrors to SQLite."""
        self.local_store.insert_panel_data(data)
        if not self.is_influx_available or not self._write_api:
            return True

        try:
            ts = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
            point = (
                influxdb_client.Point(self.config.measurements.panel_data)
                .tag("farm_id", data.get("farm_id", "FLOATTWIN_001"))
                .field("total_panels", int(data.get("total_panels", 200)))
                .field("working_panels", int(data.get("working_panels_count", 200)))
                .field("failed_panels", int(data.get("failed_panels_count", 0)))
                .field("shaded_panels", int(data.get("shaded_panels_count", 0)))
                .field("capacity_ratio", float(data.get("effective_capacity_ratio", 1.0)))
                .time(ts, influxdb_client.WritePrecision.NS)
            )
            self._write_api.write(bucket=self.config.influxdb.bucket, record=point)
            return True
        except Exception as e:
            logger.warning(f"Failed writing panel data to InfluxDB: {e}")
            return False

    def write_platform_data(self, data: Dict[str, Any]) -> bool:
        """Writes platform_data to InfluxDB and mirrors to SQLite."""
        self.local_store.insert_platform_data(data)
        if not self.is_influx_available or not self._write_api:
            return True

        try:
            ts = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
            point = (
                influxdb_client.Point(self.config.measurements.platform_data)
                .tag("farm_id", data.get("farm_id", "FLOATTWIN_001"))
                .tag("platform_id", data.get("platform_id", "PLATFORM_A"))
                .tag("status", data.get("status", "nominal"))
                .field("total_modules", int(data.get("total_modules", 50)))
                .field("working_modules", int(data.get("working_modules", 50)))
                .field("failed_modules", int(data.get("failed_modules", 0)))
                .field("shaded_modules", int(data.get("shaded_modules", 0)))
                .field("dc_power_kw", float(data.get("dc_power_kw", 0.0)))
                .time(ts, influxdb_client.WritePrecision.NS)
            )
            self._write_api.write(bucket=self.config.influxdb.bucket, record=point)
            return True
        except Exception as e:
            logger.warning(f"Failed writing platform data to InfluxDB: {e}")
            return False

    def write_inverter_data(self, data: Dict[str, Any]) -> bool:
        """Writes inverter_data to InfluxDB and mirrors to SQLite."""
        self.local_store.insert_inverter_data(data)
        if not self.is_influx_available or not self._write_api:
            return True

        try:
            ts = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
            point = (
                influxdb_client.Point(self.config.measurements.inverter_data)
                .tag("farm_id", data.get("farm_id", "FLOATTWIN_001"))
                .tag("inverter_id", data.get("inverter_id", "INV_001"))
                .field("rated_capacity_kw", float(data.get("rated_capacity_kw", 100.0)))
                .field("dc_input_kw", float(data.get("dc_input_power_kw", 0.0)))
                .field("ac_output_kw", float(data.get("ac_output_power_kw", 0.0)))
                .field("efficiency", float(data.get("efficiency", 0.96)))
                .field("is_clipping", 1 if data.get("is_clipping") else 0)
                .field("is_tripped", 1 if data.get("is_tripped") else 0)
                .time(ts, influxdb_client.WritePrecision.NS)
            )
            self._write_api.write(bucket=self.config.influxdb.bucket, record=point)
            return True
        except Exception as e:
            logger.warning(f"Failed writing inverter data to InfluxDB: {e}")
            return False

    def write_fault_event(self, data: Dict[str, Any]) -> bool:
        """Writes fault_events to InfluxDB and mirrors to SQLite."""
        self.local_store.insert_fault_event(data)
        if not self.is_influx_available or not self._write_api:
            return True

        try:
            ts = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
            point = (
                influxdb_client.Point(self.config.measurements.fault_events)
                .tag("farm_id", data.get("farm_id", "FLOATTWIN_001"))
                .tag("event_id", data.get("event_id", "FAULT_01"))
                .tag("status", "ACTIVE" if data.get("is_active", True) else "CLEARED")
                .field("event_type", str(data.get("event_type", "fault")))
                .field("severity", str(data.get("severity", "WARNING")))
                .field("affected_component", str(data.get("affected_component", "ARRAY")))
                .field("is_active", 1 if data.get("is_active", True) else 0)
                .time(ts, influxdb_client.WritePrecision.NS)
            )
            self._write_api.write(bucket=self.config.influxdb.bucket, record=point)
            return True
        except Exception as e:
            logger.warning(f"Failed writing fault event to InfluxDB: {e}")
            return False

    def write_system_health(self, data: Dict[str, Any]) -> bool:
        """Writes system_health to InfluxDB and mirrors to SQLite."""
        self.local_store.insert_system_health(data)
        if not self.is_influx_available or not self._write_api:
            return True

        try:
            ts = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
            point = (
                influxdb_client.Point(self.config.measurements.system_health)
                .tag("farm_id", data.get("farm_id", "FLOATTWIN_001"))
                .tag("status", data.get("simulation_status", "RUNNING"))
                .field("installed_capacity_kw", float(data.get("installed_capacity_kw", 100.0)))
                .field("total_panels", int(data.get("total_panels", 200)))
                .field("uptime_seconds", float(data.get("uptime_seconds", 0.0)))
                .field("active_faults_count", int(data.get("active_faults_count", 0)))
                .time(ts, influxdb_client.WritePrecision.NS)
            )
            self._write_api.write(bucket=self.config.influxdb.bucket, record=point)
            return True
        except Exception as e:
            logger.warning(f"Failed writing system health to InfluxDB: {e}")
            return False

    def write_twin_state(self, data: Dict[str, Any]) -> bool:
        """Writes synchronized digital twin state to InfluxDB and/or LocalStore."""
        self.local_store.insert_twin_state(data)
        if not self.is_influx_available or not self._write_api:
            return True

        try:
            ts_str = data.get("timestamp") or data.get("last_update") or data.get("last_physical_timestamp")
            ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            point = (
                influxdb_client.Point(self.config.measurements.twin_state)
                .tag("farm_id", data.get("farm_id", "FLOATTWIN_001"))
                .tag("status", data.get("twin_status", "ONLINE"))
                .field("generation_kw", float(data.get("generation_kw", 0.0)))
                .field("irradiance", float(data.get("irradiance_w_m2", 0.0)))
                .field("cell_temp", float(data.get("cell_temperature_c", 0.0)))
                .field("water_temp", float(data.get("water_temperature_c", 0.0)))
                .field("active_alerts", int(data.get("active_alerts", 0)))
                .field("sync_latency_ms", float(data.get("sync_latency_ms", 0.0)))
                .time(ts, influxdb_client.WritePrecision.NS)
            )
            self._write_api.write(bucket=self.config.influxdb.bucket, record=point)
            return True
        except Exception as e:
            logger.warning(f"Failed writing twin state to InfluxDB: {e}")
            return False

    # --- Step 5 Required Query APIs ---

    def query_recent(self, measurement: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Queries recent records from local store or InfluxDB."""
        return self.local_store.query_table(measurement, limit=limit)

    def query_latest_ac_power(self) -> float:
        """Retrieves the latest AC power in kW."""
        if self.is_influx_available and self._query_api:
            query = f'''
                from(bucket: "{self.config.influxdb.bucket}")
                |> range(start: -1h)
                |> filter(fn: (r) => r._measurement == "{self.config.measurements.electrical}" and r._field == "ac_power")
                |> last()
            '''
            try:
                tables = self._query_api.query(query, org=self.config.influxdb.org)
                for table in tables:
                    for record in table.records:
                        return float(record.get_value())
            except Exception as e:
                logger.debug(f"Influx query fallback: {e}")
        row = self.local_store.query_latest("electrical_telemetry")
        return float(row["ac_power"]) if row and row["ac_power"] is not None else 0.0

    def query_latest_dc_power(self) -> float:
        """Retrieves the latest DC power in kW."""
        if self.is_influx_available and self._query_api:
            query = f'''
                from(bucket: "{self.config.influxdb.bucket}")
                |> range(start: -1h)
                |> filter(fn: (r) => r._measurement == "{self.config.measurements.electrical}" and r._field == "dc_power")
                |> last()
            '''
            try:
                tables = self._query_api.query(query, org=self.config.influxdb.org)
                for table in tables:
                    for record in table.records:
                        return float(record.get_value())
            except Exception as e:
                logger.debug(f"Influx query fallback: {e}")
        row = self.local_store.query_latest("electrical_telemetry")
        return float(row["dc_power"]) if row and row["dc_power"] is not None else 0.0

    def query_daily_energy(self) -> float:
        """Retrieves accumulated daily energy generation in kWh."""
        if self.is_influx_available and self._query_api:
            query = f'''
                from(bucket: "{self.config.influxdb.bucket}")
                |> range(start: -24h)
                |> filter(fn: (r) => r._measurement == "{self.config.measurements.electrical}" and r._field == "energy_kwh")
                |> last()
            '''
            try:
                tables = self._query_api.query(query, org=self.config.influxdb.org)
                for table in tables:
                    for record in table.records:
                        return float(record.get_value())
            except Exception as e:
                logger.debug(f"Influx query fallback: {e}")
        row = self.local_store.query_latest("electrical_telemetry")
        return float(row["energy_kwh"]) if row and row["energy_kwh"] is not None else 0.0

    def query_average_irradiance(self) -> float:
        """Retrieves average solar irradiance in W/m² over the recent hour."""
        if self.is_influx_available and self._query_api:
            query = f'''
                from(bucket: "{self.config.influxdb.bucket}")
                |> range(start: -1h)
                |> filter(fn: (r) => r._measurement == "{self.config.measurements.environmental}" and r._field == "solar_irradiance")
                |> mean()
            '''
            try:
                tables = self._query_api.query(query, org=self.config.influxdb.org)
                for table in tables:
                    for record in table.records:
                        return float(record.get_value())
            except Exception as e:
                logger.debug(f"Influx query fallback: {e}")
        records = self.local_store.query_table("environmental_telemetry", limit=60)
        if records:
            vals = [r["solar_irradiance"] for r in records if r["solar_irradiance"] is not None]
            return sum(vals) / len(vals) if vals else 0.0
        return 0.0

    def query_average_panel_temp(self) -> float:
        """Retrieves average solar panel temperature in °C."""
        if self.is_influx_available and self._query_api:
            query = f'''
                from(bucket: "{self.config.influxdb.bucket}")
                |> range(start: -1h)
                |> filter(fn: (r) => r._measurement == "{self.config.measurements.electrical}" and r._field == "cell_temp")
                |> mean()
            '''
            try:
                tables = self._query_api.query(query, org=self.config.influxdb.org)
                for table in tables:
                    for record in table.records:
                        return float(record.get_value())
            except Exception as e:
                logger.debug(f"Influx query fallback: {e}")
        records = self.local_store.query_table("electrical_telemetry", limit=60)
        if records:
            vals = [r["cell_temp"] for r in records if r["cell_temp"] is not None]
            return sum(vals) / len(vals) if vals else 0.0
        return 0.0

    def query_platform_power(self) -> Dict[str, float]:
        """Retrieves latest DC power generated per platform section."""
        records = self.local_store.query_table("platform_data", limit=20)
        res = {"PLATFORM_A": 0.0, "PLATFORM_B": 0.0, "PLATFORM_C": 0.0, "PLATFORM_D": 0.0}
        seen = set()
        for r in records:
            pid = r["platform_id"]
            if pid not in seen and pid in res:
                res[pid] = float(r["dc_power_kw"])
                seen.add(pid)
        return res

    def query_fault_event_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Retrieves recent fault events."""
        return self.local_store.query_table("fault_events", limit=limit)

    def query_panel_failure_counts(self) -> int:
        """Retrieves the current number of failed panels."""
        row = self.local_store.query_latest("panel_data")
        return int(row["failed_panels"]) if row and row["failed_panels"] is not None else 0
