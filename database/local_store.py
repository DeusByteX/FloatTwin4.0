"""
FloatTwin 4.0 - Local Persistence & Fallback Database Module.
Provides SQLite persistence for all 7 telemetry measurements when InfluxDB
is offline, guaranteeing zero telemetry loss and local querying capabilities.
"""
import sqlite3
import json
import time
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

            # 3. Panel Data (Step 3)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS panel_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    farm_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    total_panels INTEGER,
                    working_panels INTEGER,
                    failed_panels INTEGER,
                    shaded_panels INTEGER,
                    capacity_ratio REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 4. Platform Data (Step 3)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS platform_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    farm_id TEXT NOT NULL,
                    platform_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    total_modules INTEGER,
                    working_modules INTEGER,
                    failed_modules INTEGER,
                    shaded_modules INTEGER,
                    dc_power_kw REAL,
                    status TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 5. Inverter Data (Step 3)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS inverter_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    farm_id TEXT NOT NULL,
                    inverter_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    rated_capacity_kw REAL,
                    dc_input_kw REAL,
                    ac_output_kw REAL,
                    efficiency REAL,
                    is_clipping INTEGER,
                    is_tripped INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 6. Fault Events (Step 3)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS fault_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    farm_id TEXT NOT NULL,
                    event_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    affected_component TEXT,
                    details TEXT,
                    is_active INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 7. System Health (Step 3)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS system_health (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    farm_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    simulation_status TEXT,
                    installed_capacity_kw REAL,
                    total_panels INTEGER,
                    uptime_seconds REAL,
                    active_faults_count INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 8. Twin State & Status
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

            # 9. Digital Twin Events (Step 4)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS twin_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    asset_id TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    description TEXT,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 10. Digital Twin Decisions (Step 4)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS twin_decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    decision_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    affected_asset TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    detected_condition TEXT,
                    recommended_action TEXT,
                    reason TEXT,
                    supporting_measurements TEXT,
                    confidence REAL,
                    status TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    def insert_environmental(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO environmental_telemetry
                (farm_id, asset_id, timestamp, solar_irradiance, ambient_temp, water_temp, humidity, wind_speed)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("farm_id", "FLOATTWIN_001"),
                data.get("asset_id", "ENV_01"),
                data.get("timestamp"),
                data.get("solar_irradiance_w_m2"),
                data.get("ambient_temperature_c"),
                data.get("water_temperature_c"),
                data.get("relative_humidity_pct"),
                data.get("wind_speed_m_s"),
            ))
            conn.commit()

    def insert_electrical(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO electrical_telemetry
                (farm_id, asset_id, timestamp, dc_power, ac_power, dc_voltage, dc_current, cell_temp, cooling_offset, efficiency, energy_kwh, power_deficit, performance_ratio)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("farm_id", "FLOATTWIN_001"),
                data.get("asset_id", "ELEC_01"),
                data.get("timestamp"),
                data.get("dc_power_kw"),
                data.get("ac_output_power_kw", data.get("ac_power_kw", 0.0)),
                data.get("dc_voltage_v"),
                data.get("dc_current_a"),
                data.get("cell_temperature_c", data.get("solar_panel_temperature_c", 0.0)),
                data.get("cooling_offset_c", 0.0),
                data.get("inverter_efficiency", data.get("inverter_efficiency_pct", 0.0) / 100.0),
                data.get("cumulative_energy_kwh", data.get("daily_energy_generation_kwh", 0.0)),
                data.get("power_deficit_kw", 0.0),
                data.get("performance_ratio", 0.0),
            ))
            conn.commit()

    def insert_panel_data(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO panel_data
                (farm_id, timestamp, total_panels, working_panels, failed_panels, shaded_panels, capacity_ratio)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("farm_id", "FLOATTWIN_001"),
                data.get("timestamp"),
                data.get("total_panels", 200),
                data.get("working_panels_count", 200),
                data.get("failed_panels_count", 0),
                data.get("shaded_panels_count", 0),
                data.get("effective_capacity_ratio", 1.0),
            ))
            conn.commit()

    def insert_platform_data(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO platform_data
                (farm_id, platform_id, timestamp, total_modules, working_modules, failed_modules, shaded_modules, dc_power_kw, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("farm_id", "FLOATTWIN_001"),
                data.get("platform_id", "PLATFORM_A"),
                data.get("timestamp"),
                data.get("total_modules", 50),
                data.get("working_modules", 50),
                data.get("failed_modules", 0),
                data.get("shaded_modules", 0),
                data.get("dc_power_kw", 0.0),
                data.get("status", "nominal"),
            ))
            conn.commit()

    def insert_inverter_data(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO inverter_data
                (farm_id, inverter_id, timestamp, rated_capacity_kw, dc_input_kw, ac_output_kw, efficiency, is_clipping, is_tripped)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("farm_id", "FLOATTWIN_001"),
                data.get("inverter_id", "INV_001"),
                data.get("timestamp"),
                data.get("rated_capacity_kw", 100.0),
                data.get("dc_input_power_kw", 0.0),
                data.get("ac_output_power_kw", 0.0),
                data.get("efficiency", 0.96),
                1 if data.get("is_clipping") else 0,
                1 if data.get("is_tripped") else 0,
            ))
            conn.commit()

    def insert_fault_event(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            details_json = json.dumps(data.get("details", {}))
            cur.execute("""
                INSERT INTO fault_events
                (farm_id, event_id, timestamp, event_type, severity, affected_component, details, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("farm_id", "FLOATTWIN_001"),
                data.get("event_id", f"FLT_{int(time.time() * 1000)}"),
                data.get("timestamp"),
                data.get("event_type", "fault"),
                data.get("severity", "WARNING"),
                data.get("affected_component", "ARRAY"),
                details_json,
                1 if data.get("is_active", True) else 0,
            ))
            conn.commit()

    def insert_system_health(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO system_health
                (farm_id, timestamp, simulation_status, installed_capacity_kw, total_panels, uptime_seconds, active_faults_count)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("farm_id", "FLOATTWIN_001"),
                data.get("timestamp"),
                data.get("simulation_status", "RUNNING"),
                data.get("installed_capacity_kw", 100.0),
                data.get("total_panels", 200),
                data.get("uptime_seconds", 0.0),
                data.get("active_faults_count", 0),
            ))
            conn.commit()

    def insert_twin_state(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            timestamp = data.get("timestamp") or data.get("last_update") or data.get("last_physical_timestamp")
            cur.execute("""
                INSERT INTO twin_state
                (farm_id, timestamp, twin_status, generation_kw, irradiance, cell_temp, water_temp, active_alerts, sync_latency_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("farm_id", "FLOATTWIN_001"),
                timestamp,
                data.get("twin_status", "ONLINE"),
                data.get("generation_kw", 0.0),
                data.get("irradiance", 0.0),
                data.get("cell_temp", 0.0),
                data.get("water_temp", 0.0),
                data.get("active_alerts", 0),
                data.get("sync_latency_ms", 0.0),
            ))
            conn.commit()

    def insert_twin_event(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            details_json = json.dumps(data.get("details", {}))
            cur.execute("""
                INSERT INTO twin_events
                (event_id, timestamp, event_type, asset_id, severity, description, details)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("event_id", f"EVT_{int(time.time() * 1000)}"),
                data.get("timestamp"),
                data.get("event_type", "STATE_CHANGE"),
                data.get("asset_id", "FLOATTWIN_001"),
                data.get("severity", "INFO"),
                data.get("description", ""),
                details_json,
            ))
            conn.commit()

    def insert_twin_decision(self, data: Dict[str, Any]):
        with self._get_connection() as conn:
            cur = conn.cursor()
            measurements_json = json.dumps(data.get("supporting_measurements", {}))
            cur.execute("""
                INSERT INTO twin_decisions
                (decision_id, timestamp, affected_asset, severity, detected_condition, recommended_action, reason, supporting_measurements, confidence, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("decision_id", f"DEC_{int(time.time() * 1000)}"),
                data.get("timestamp"),
                data.get("affected_asset", "FLOATTWIN_001"),
                data.get("severity", "WARNING"),
                data.get("detected_condition", ""),
                data.get("recommended_action", ""),
                data.get("reason", ""),
                measurements_json,
                data.get("confidence", 1.0),
                data.get("status", "ACTIVE"),
            ))
            conn.commit()

    def query_twin_events(
        self,
        asset_id: Optional[str] = None,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT * FROM twin_events WHERE 1=1"
            params = []
            if asset_id:
                query += " AND asset_id = ?"
                params.append(asset_id)
            if event_type:
                query += " AND event_type = ?"
                params.append(event_type)
            if severity:
                query += " AND severity = ?"
                params.append(severity)
            query += " ORDER BY id DESC LIMIT ?"
            params.append(limit)
            cur.execute(query, params)
            rows = cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                if d.get("details"):
                    try:
                        d["details"] = json.loads(d["details"])
                    except Exception:
                        pass
                results.append(d)
            return results

    def query_twin_decisions(
        self,
        asset_id: Optional[str] = None,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT * FROM twin_decisions WHERE 1=1"
            params = []
            if asset_id:
                query += " AND affected_asset = ?"
                params.append(asset_id)
            if severity:
                query += " AND severity = ?"
                params.append(severity)
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY id DESC LIMIT ?"
            params.append(limit)
            cur.execute(query, params)
            rows = cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                if d.get("supporting_measurements"):
                    try:
                        d["supporting_measurements"] = json.loads(d["supporting_measurements"])
                    except Exception:
                        pass
                results.append(d)
            return results

    def query_table(self, table_name: str, limit: int = 100) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.cursor()
            cur.execute(f"SELECT * FROM {table_name} ORDER BY id DESC LIMIT ?", (limit,))
            rows = cur.fetchall()
            return [dict(r) for r in rows]

    def query_latest(self, table_name: str) -> Optional[Dict[str, Any]]:
        records = self.query_table(table_name, limit=1)
        return records[0] if records else None

    def export_table_csv(self, table_name: str, output_path: Any) -> Path:
        """Exports all records from a SQLite table to a CSV file."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        records = self.query_table(table_name, limit=100000)
        df = pd.DataFrame(records)
        df.to_csv(out, index=False)
        logger.info(f"Exported {len(df)} rows from {table_name} to {out}")
        return out
