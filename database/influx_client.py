"""
FloatTwin 4.0 - InfluxDB Client with Automatic Local Persistence Fallback.
Handles writing and querying time-series data with Point objects and Flux queries.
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
            # Ping broker/service
            if self._client.ping():
                self.is_influx_available = True
                self._write_api = self._client.write_api(write_options=SYNCHRONOUS)
                self._query_api = self._client.query_api()
                logger.info(f"Connected to InfluxDB at {self.config.influxdb.url}")
            else:
                self.is_influx_available = False
                logger.info("InfluxDB health check failed; local SQLite fallback active.")
        except Exception as e:
            self.is_influx_available = False
            logger.info(f"InfluxDB unavailable ({e}); local SQLite fallback active.")

    def write_environmental(self, data: Dict[str, Any]) -> bool:
        """Writes environmental telemetry point to InfluxDB and/or LocalStore."""
        # Always mirror to local store for offline reproducibility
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
        """Writes electrical telemetry point to InfluxDB and/or LocalStore."""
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
                .field("ac_power", float(data.get("ac_output_power_kw", 0.0)))
                .field("dc_voltage", float(data.get("dc_voltage_v", 0.0)))
                .field("dc_current", float(data.get("dc_current_a", 0.0)))
                .field("cell_temp", float(data.get("cell_temperature_c", 0.0)))
                .field("cooling_offset", float(data.get("cooling_offset_c", 0.0)))
                .field("efficiency", float(data.get("inverter_efficiency", 0.0)))
                .field("energy_kwh", float(data.get("cumulative_energy_kwh", 0.0)))
                .field("power_deficit", float(data.get("power_deficit_kw", 0.0)))
                .field("performance_ratio", float(data.get("performance_ratio", 0.0)))
                .time(ts, influxdb_client.WritePrecision.NS)
            )
            self._write_api.write(bucket=self.config.influxdb.bucket, record=point)
            return True
        except Exception as e:
            logger.warning(f"Failed writing electrical point to InfluxDB: {e}")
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

    def query_recent(self, measurement: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Queries recent records from local store or InfluxDB."""
        return self.local_store.query_table(measurement, limit=limit)
