"""
FloatTwin 4.0 - Digital Twin Synchronization Engine.
Coordinates MQTT ingestion across all 8 telemetry topics, state machine updates,
real-time decision engine evaluation, and periodic twin-state broadcast.
"""
import time
import threading
from datetime import datetime, timezone
from typing import Optional

from config.loader import SimulationConfig, MQTTConfig, load_simulation_config, load_mqtt_config
from digital_twin.state_manager import DigitalTwinStateManager
from digital_twin.decision_engine import RealTimeDecisionEngine
from mqtt.publisher import FloatTwinMQTTPublisher
from mqtt.subscriber import FloatTwinMQTTSubscriber
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    PlatformTelemetryMessage,
    InverterTelemetryMessage,
    FaultEventMessage,
    TwinStateMessage,
    SystemStatusMessage,
)
from utils.logger import setup_logger

logger = setup_logger("twin_synchronizer")


class DigitalTwinSynchronizer:
    """
    Subscribes to operational telemetry, synchronizes the internal virtual state,
    evaluates predictive decisions, and publishes periodic TwinStateMessages back over MQTT.
    """

    def __init__(
        self,
        sim_config: Optional[SimulationConfig] = None,
        mqtt_config: Optional[MQTTConfig] = None,
        enable_mqtt: bool = True,
    ):
        self.sim_config = sim_config or load_simulation_config()
        self.mqtt_config = mqtt_config or load_mqtt_config()
        self.state_manager = DigitalTwinStateManager(self.sim_config)
        self.decision_engine = RealTimeDecisionEngine(self.sim_config)

        self.enable_mqtt = enable_mqtt
        self.publisher: Optional[FloatTwinMQTTPublisher] = None
        self.subscriber: Optional[FloatTwinMQTTSubscriber] = None

        if self.enable_mqtt:
            self.publisher = FloatTwinMQTTPublisher(self.mqtt_config)
            self.subscriber = FloatTwinMQTTSubscriber(self.mqtt_config)
            self._setup_callbacks()

        self._running = False
        self._watchdog_thread: Optional[threading.Thread] = None

    def _setup_callbacks(self):
        if not self.subscriber:
            return

        def handle_env(msg: EnvironmentalTelemetryMessage):
            self.state_manager.update_environment(msg)
            self.decision_engine.evaluate_state(self.state_manager)
            self.broadcast_state()

        def handle_elec(msg: ElectricalTelemetryMessage):
            self.state_manager.update_electrical(msg)
            self.decision_engine.evaluate_state(self.state_manager)
            self.broadcast_state()

        def handle_plat(msg: PlatformTelemetryMessage):
            self.state_manager.update_platforms(msg)
            self.decision_engine.evaluate_state(self.state_manager)

        def handle_inv(msg: InverterTelemetryMessage):
            self.state_manager.update_inverter(msg)
            self.decision_engine.evaluate_state(self.state_manager)

        def handle_fault(msg: FaultEventMessage):
            self.state_manager.update_fault(msg)
            self.decision_engine.evaluate_state(self.state_manager)
            self.broadcast_state()

        self.subscriber.register_callback(self.mqtt_config.topics.environment, handle_env)
        self.subscriber.register_callback(self.mqtt_config.topics.electrical, handle_elec)
        self.subscriber.register_callback(self.mqtt_config.topics.platforms, handle_plat)
        self.subscriber.register_callback(self.mqtt_config.topics.inverters, handle_inv)
        self.subscriber.register_callback(self.mqtt_config.topics.faults, handle_fault)

    def broadcast_state(self):
        """Builds and publishes current TwinStateMessage to MQTT."""
        if not self.publisher or not self.publisher.is_connected:
            return

        st = self.state_manager.state
        summary = st.to_summary_dict()

        msg = TwinStateMessage(
            farm_id=st.farm_id,
            asset_id="TWIN_CORE",
            timestamp=datetime.now(timezone.utc).isoformat(),
            simulation_run_id="TWIN_SYNC",
            schema_version="1.0.0",
            source_type="simulated",
            twin_status=st.twin_status,
            generation_kw=summary["generation_kw"],
            irradiance_w_m2=summary["irradiance_w_m2"],
            cell_temperature_c=summary["cell_temperature_c"],
            water_temperature_c=summary["water_temperature_c"],
            active_alerts=summary["active_alerts"],
            stale_duration_seconds=0.0,
            sync_latency_ms=summary["sync_latency_ms"],
            last_physical_timestamp=summary["last_physical_timestamp"] or datetime.now(timezone.utc).isoformat(),
        )

        self.publisher.publish_json(
            self.mqtt_config.topics.twin_state,
            msg.model_dump(),
            qos=self.mqtt_config.qos.twin_state,
            retain=self.mqtt_config.retained.twin_state,
        )

    def _watchdog_loop(self):
        while self._running:
            self.state_manager.check_staleness()
            self.decision_engine.evaluate_state(self.state_manager)
            time.sleep(2.0)

    def start(self):
        """Starts synchronizer and watchdog thread."""
        self._running = True
        if self.enable_mqtt:
            if self.publisher:
                self.publisher.connect()
            if self.subscriber:
                self.subscriber.connect()

        self._watchdog_thread = threading.Thread(target=self._watchdog_loop, daemon=True)
        self._watchdog_thread.start()
        logger.info("Digital Twin synchronizer started.")

    def stop(self):
        """Stops synchronizer and disconnects MQTT clients."""
        self._running = False
        if self._watchdog_thread and self._watchdog_thread.is_alive():
            self._watchdog_thread.join(timeout=3.0)

        if self.subscriber:
            self.subscriber.disconnect()
        if self.publisher:
            self.publisher.disconnect()
        logger.info("Digital Twin synchronizer stopped.")
