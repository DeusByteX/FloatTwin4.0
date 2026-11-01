"""
FloatTwin 4.0 - Master Integrated Cyber-Physical Digital Twin Platform.
Launches the end-to-end simulation, MQTT pipeline, synchronized digital twin engine,
decision-making diagnostics, time-series storage, and REST API.
"""
import argparse
import sys
import time
import threading
from datetime import datetime, timezone
import uvicorn

from config.loader import load_simulation_config, load_mqtt_config, load_database_config
from simulation.simulator import FloatTwinSimulator, SimulationTelemetryPoint
from simulation.scenarios import ScenarioType
from digital_twin.state_manager import DigitalTwinStateManager
from digital_twin.api import app, set_api_state_manager
from analytics.decision_engine import IntelligentDecisionEngine
from database.influx_client import FloatTwinDatabaseClient
from mqtt.publisher import FloatTwinMQTTPublisher
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    FarmStatusMessage,
    TwinStateMessage,
)
from utils.logger import setup_logger

logger = setup_logger("floattwin_core")


class FloatTwinIntegratedApplication:
    """
    Coordinates real-time execution of all FloatTwin 4.0 subsystems.
    """

    def __init__(
        self,
        scenario: str = "exp01_normal_sunny",
        duration_hours: float = 1.0,
        start_hour: float = 8.0,
        enable_mqtt: bool = True,
        enable_api: bool = True,
        api_port: int = 8000,
        keep_alive: bool = False,
    ):
        self.sim_config = load_simulation_config()
        self.mqtt_config = load_mqtt_config()
        self.db_config = load_database_config()

        # Parse scenario type
        try:
            self.scenario_type = ScenarioType(scenario)
        except ValueError:
            logger.warning(f"Unknown scenario '{scenario}'. Defaulting to 'exp01_normal_sunny'.")
            self.scenario_type = ScenarioType.EXP01_NORMAL_SUNNY

        self.duration_hours = duration_hours
        self.start_hour = start_hour
        self.enable_mqtt = enable_mqtt
        self.enable_api = enable_api
        self.api_port = api_port
        self.keep_alive = keep_alive

        # Subsystems
        self.simulator = FloatTwinSimulator(
            config=self.sim_config,
            scenario_type=self.scenario_type,
            start_hour=start_hour,
        )
        self.state_manager = DigitalTwinStateManager(config=self.sim_config)
        self.decision_engine = IntelligentDecisionEngine(config=self.sim_config)
        self.db_client = FloatTwinDatabaseClient(config=self.db_config)
        self.publisher = FloatTwinMQTTPublisher(config=self.mqtt_config) if enable_mqtt else None

        # Link State Manager to API
        set_api_state_manager(self.state_manager)

        self._api_server = None
        self._is_running = False

    def start_api_server(self):
        """Starts FastAPI diagnostic endpoints in a background thread."""
        config = uvicorn.Config(app, host="127.0.0.1", port=self.api_port, log_level="warning")
        self._api_server = uvicorn.Server(config)
        t = threading.Thread(target=self._api_server.run, daemon=True)
        t.start()
        logger.info(f"Diagnostics REST API live at http://127.0.0.1:{self.api_port}")

    def process_telemetry_step(self, pt: SimulationTelemetryPoint):
        """
        Executes end-to-end cyber-physical pipeline for a single telemetry point.
        """
        # 1. Update Digital Twin Virtual State
        env_dict = {
            "farm_id": pt.farm_id,
            "asset_id": "ENV_01",
            "timestamp": pt.timestamp,
            "simulation_run_id": pt.run_id,
            "schema_version": "1.0.0",
            "source_type": "simulated",
            "solar_irradiance_w_m2": pt.solar_irradiance_w_m2,
            "ambient_temperature_c": pt.ambient_temperature_c,
            "water_temperature_c": pt.water_temperature_c,
            "relative_humidity_pct": pt.relative_humidity_pct,
            "wind_speed_m_s": pt.wind_speed_m_s,
        }
        elec_dict = {
            "farm_id": pt.farm_id,
            "asset_id": "ARRAY_01",
            "timestamp": pt.timestamp,
            "simulation_run_id": pt.run_id,
            "schema_version": "1.0.0",
            "source_type": "simulated",
            "cell_temperature_c": pt.cell_temperature_c,
            "cooling_offset_c": pt.cooling_offset_c,
            "cooling_mode": pt.cooling_mode,
            "dc_power_kw": pt.dc_power_kw,
            "dc_voltage_v": pt.dc_voltage_v,
            "dc_current_a": pt.dc_current_a,
            "ac_output_power_kw": pt.ac_output_power_kw,
            "inverter_efficiency": pt.inverter_efficiency,
            "is_clipping": pt.is_clipping,
            "cumulative_energy_kwh": pt.cumulative_energy_kwh,
            "expected_dc_power_kw": pt.expected_dc_power_kw,
            "power_deficit_kw": pt.power_deficit_kw,
            "performance_ratio": pt.performance_ratio,
        }

        # Check communication availability (Scenario 8 & 9 support)
        if pt.mqtt_active:
            self.state_manager.update_environment(EnvironmentalTelemetryMessage(**env_dict))
            self.state_manager.update_electrical(ElectricalTelemetryMessage(**elec_dict))
        else:
            # Simulated network drop: twin does not receive fresh telemetry
            pass

        self.state_manager.check_staleness()

        # 2. Intelligent Decision-Making & Fault Diagnosis
        alerts, decisions = self.decision_engine.evaluate(env_dict, elec_dict)
        self.state_manager.update_alert_count(len(alerts))

        # 3. Time-Series Persistence
        self.db_client.write_environmental(env_dict)
        self.db_client.write_electrical(elec_dict)
        self.db_client.write_twin_state(self.state_manager.state.to_summary_dict())

        # 4. Asynchronous MQTT Publication (if enabled and network is active)
        if self.publisher and self.publisher.is_connected and pt.mqtt_active:
            self.publisher.publish_environment(EnvironmentalTelemetryMessage(**env_dict))
            self.publisher.publish_electrical(ElectricalTelemetryMessage(**elec_dict))
            for alt in alerts:
                self.publisher.publish_alert(alt)

    def run(self):
        """Runs the complete integrated application session."""
        logger.info(f"Initializing FloatTwin 4.0 session [Scenario: {self.scenario_type.value}, Duration: {self.duration_hours}h]")
        self._is_running = True

        if self.enable_api:
            self.start_api_server()

        if self.enable_mqtt and self.publisher:
            connected = self.publisher.connect(timeout=2.0)
            if not connected:
                logger.info("Local Mosquitto broker offline; proceeding with direct state pipeline.")

        try:
            records = self.simulator.run_simulation(
                duration_hours=self.duration_hours,
                callback=self.process_telemetry_step,
            )
            logger.info("Simulation run completed successfully.")
            st = self.state_manager.state.to_summary_dict()
            logger.info(
                f"Twin Final State -> Status: {st['twin_status']}, Energy: {st['cumulative_energy_kwh']} kWh, Active Alerts: {st['active_alerts']}"
            )
            if self.keep_alive and self.enable_api:
                logger.info(f"Interactive Web Frontend is live at http://127.0.0.1:{self.api_port}/ (Press Ctrl+C to stop)")
                while self._is_running:
                    time.sleep(1)
            return records
        except KeyboardInterrupt:
            logger.info("User requested shutdown.")
        finally:
            self.shutdown()

    def shutdown(self):
        """Gracefully terminates background services."""
        self._is_running = False
        if self.publisher:
            self.publisher.disconnect()
        logger.info("FloatTwin application shutdown complete.")


def main():
    parser = argparse.ArgumentParser(description="FloatTwin 4.0 Integrated Digital Twin Platform")
    parser.add_argument("--scenario", type=str, default="exp01_normal_sunny", help="Scenario identifier")
    parser.add_argument("--duration", type=float, default=1.0, help="Simulation duration in hours")
    parser.add_argument("--no-mqtt", action="store_true", help="Disable external MQTT publishing")
    parser.add_argument("--no-api", action="store_true", help="Disable REST diagnostics API")
    parser.add_argument("--port", type=int, default=8000, help="REST API port")
    parser.add_argument("--server", action="store_true", help="Keep web server alive for interactive browser usage")

    args = parser.parse_args()

    app_instance = FloatTwinIntegratedApplication(
        scenario=args.scenario,
        duration_hours=args.duration,
        enable_mqtt=not args.no_mqtt,
        enable_api=not args.no_api,
        api_port=args.port,
        keep_alive=args.server,
    )
    app_instance.run()


if __name__ == "__main__":
    main()
