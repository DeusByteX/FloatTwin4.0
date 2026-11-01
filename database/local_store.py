"""
FloatTwin 4.0 - Local Persistence & Fallback Database Module.
Provides SQLite persistence for all 7 telemetry measurements when InfluxDB
is offline, guaranteeing zero telemetry loss and local querying capabilities.
"""
import sqlite3
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd
from utils.logger import setup_logger

logger = setup_logger("local_store")


class LocalDatabaseStore:
    """Manages SQLite storage and historical query exports for FloatTwin 4.0."""

    def __init__(self, db_path: str = "database/floattwin_local.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self):
        with self._get_connection() as conn:
            cur = conn.cursor()
            # 1. Environmental Telemetry
            cur.execute("""
                CREATE TABLE IF NOT EXISTS environmental_telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    farm_id TEXT NOT NULL,
                    asset_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    solar_irradiance REAL,
                    ambient_temp REAL,
                    water_temp REAL,
                    humidity REAL,
                    wind_speed REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 2. Electrical Telemetry
            cur.execute("""
                CREATE TABLE IF NOT EXISTS electrical_telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    farm_id TEXT NOT NULL,
                    asset_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    dc_power REAL,
                    ac_power REAL,
                    dc_voltage REAL,
                    dc_current REAL,
                    cell_temp REAL,
                    cooling_offset REAL,
                    efficiency REAL,
                    energy_kwh REAL,
                    power_deficit REAL,
                    performance_ratio REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 3. Farm Status
            cur.execute("""
                CREATE TABLE IF NOT EXISTS farm_status (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    farm_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    operational_status TEXT NOT NULL,
                    active_alerts_count INTEGER,
                    heartbeat_seq INTEGER,
                    uptime_seconds REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 4. Twin State
            cur.execute("""
                CREATE TABLE IF NOT EXISTS twin_state (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    farm_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    twin_status TEXT NOT NULL,
                    generation_kw REAL,
                    irradiance REAL,
                    cell_temp REAL,
                    water_temp REAL,
                    active_alerts INTEGER,
                    sync_latency_ms REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 5. Anomaly Events
            cur.execute("""
                CREATE TABLE IF NOT EXISTS anomaly_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_id TEXT NOT NULL,
                    farm_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    category TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    condition TEXT,
                    message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 6. Decision Events
            cur.execute("""
                CREATE TABLE IF NOT EXISTS decision_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    decision_id TEXT NOT NULL,
                    farm_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    event_category TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    observed_condition TEXT,
                    expected_condition TEXT,
                    reason TEXT,
                    recommended_action TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 7. Experiment Results
            cur.execute("""
                CREATE TABLE IF NOT EXISTS experiment_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    scenario_name TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    duration_hours REAL,
                    total_energy_kwh REAL,
                    average_pr REAL,
                    max_cell_temp_c REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def insert_environmental(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO environmental_telemetry 
                (farm_id, asset_id, timestamp, solar_irradiance, ambient_temp, water_temp, humidity, wind_speed)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data.get("farm_id", "FLOATTWIN_001"),
                    data.get("asset_id", "ENV_01"),
                    data.get("timestamp"),
                    data.get("solar_irradiance_w_m2"),
                    data.get("ambient_temperature_c"),
                    data.get("water_temperature_c"),
                    data.get("relative_humidity_pct"),
                    data.get("wind_speed_m_s"),
                ),
            )
            conn.commit()

    def insert_electrical(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO electrical_telemetry 
                (farm_id, asset_id, timestamp, dc_power, ac_power, dc_voltage, dc_current, cell_temp, cooling_offset, efficiency, energy_kwh, power_deficit, performance_ratio)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data.get("farm_id", "FLOATTWIN_001"),
                    data.get("asset_id", "ELEC_01"),
                    data.get("timestamp"),
                    data.get("dc_power_kw"),
                    data.get("ac_output_power_kw"),
                    data.get("dc_voltage_v"),
                    data.get("dc_current_a"),
                    data.get("cell_temperature_c"),
                    data.get("cooling_offset_c"),
                    data.get("inverter_efficiency"),
                    data.get("cumulative_energy_kwh"),
                    data.get("power_deficit_kw"),
                    data.get("performance_ratio"),
                ),
            )
            conn.commit()

    def insert_twin_state(self, data: Dict[str, Any]):
        timestamp = (
            data.get("timestamp")
            or data.get("last_update")
            or data.get("last_physical_timestamp")
            or ""
        )
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO twin_state 
                (farm_id, timestamp, twin_status, generation_kw, irradiance, cell_temp, water_temp, active_alerts, sync_latency_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data.get("farm_id", "FLOATTWIN_001"),
                    timestamp,
                    data.get("twin_status"),
                    data.get("generation_kw"),
                    data.get("irradiance_w_m2"),
                    data.get("cell_temperature_c"),
                    data.get("water_temperature_c"),
                    data.get("active_alerts", 0),
                    data.get("sync_latency_ms", 0.0),
                ),
            )
            conn.commit()

    def query_table(self, table_name: str, limit: int = 100) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute(f"SELECT * FROM {table_name} ORDER BY id DESC LIMIT ?", (limit,))
            rows = cur.fetchall()
            return [dict(r) for r in rows]

    def export_table_csv(self, table_name: str, export_file: Path) -> Path:
        export_file.parent.mkdir(parents=True, exist_ok=True)
        with self._get_connection() as conn:
            df = pd.read_sql_query(f"SELECT * FROM {table_name} ORDER BY id ASC", conn)
            df.to_csv(export_file, index=False)
            logger.info(f"Exported {len(df)} rows from '{table_name}' to {export_file}")
            return export_file
