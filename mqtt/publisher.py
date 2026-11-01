"""
FloatTwin 4.0 - Resilient Industrial MQTT Telemetry Publisher.
Publishes environmental, electrical, panels, platforms, inverters, faults,
twin state, and system status telemetry across the floattwin/farm01/# namespace.
Guarantees non-blocking execution to ensure simulation ticks continue even if broker is offline.
"""
import json
import time
import threading
from typing import Optional, Dict, Any
import paho.mqtt.client as mqtt

from config.loader import MQTTConfig, load_mqtt_config
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    PanelTelemetryMessage,
    PlatformTelemetryMessage,
    InverterTelemetryMessage,
    FaultEventMessage,
    TwinStateMessage,
    SystemStatusMessage,
    AlertMessage,
)
from utils.logger import setup_logger

logger = setup_logger("mqtt_publisher")


class FloatTwinMQTTPublisher:
    """
    Robust MQTT publisher with non-blocking execution, background reconnection,
    schema serialization, and QoS handling for Step 3.
    """

    def __init__(self, config: Optional[MQTTConfig] = None):
        self.config = config or load_mqtt_config()
        self.client_id = f"{self.config.broker.client_id_prefix}_pub_{int(time.time() * 1000) % 1000000}"
        
        # Paho MQTT v2 client setup
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=self.client_id,
            clean_session=self.config.broker.clean_session,
        )

        if self.config.broker.auth.enabled:
            self.client.username_pw_set(
                self.config.broker.auth.username,
                self.config.broker.auth.password,
            )

        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_publish = self._on_publish

        self.is_connected = False
        self.published_message_count = 0
        self._lock = threading.Lock()
        self._reconnect_thread: Optional[threading.Thread] = None

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code == 0:
            with self._lock:
                self.is_connected = True
            logger.info(f"MQTT Publisher connected to broker at {self.config.broker.host}:{self.config.broker.port}")
        else:
            with self._lock:
                self.is_connected = False
            logger.warning(f"MQTT Publisher connection failed with reason code: {reason_code}")

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties=None):
        with self._lock:
            self.is_connected = False
        logger.warning(f"MQTT Publisher disconnected from broker. Reason: {reason_code}")

    def _on_publish(self, client, userdata, mid, reason_code=None, properties=None):
        with self._lock:
            self.published_message_count += 1

    def connect(self, timeout: float = 2.0) -> bool:
        """Connects to the configured MQTT broker non-blockingly."""
        try:
            self.client.connect(
                host=self.config.broker.host,
                port=self.config.broker.port,
                keepalive=self.config.broker.keepalive,
            )
            self.client.loop_start()

            start_t = time.time()
            while not self.is_connected and (time.time() - start_t) < timeout:
                time.sleep(0.05)

            return self.is_connected
        except Exception as e:
            logger.info(f"Local MQTT broker offline at {self.config.broker.host}:{self.config.broker.port} ({e})")
            with self._lock:
                self.is_connected = False
            return False

    def disconnect(self):
        """Gracefully terminates connection and background loop."""
        try:
            self.client.loop_stop()
            self.client.disconnect()
            with self._lock:
                self.is_connected = False
        except Exception as e:
            logger.debug(f"Error during disconnect: {e}")

    def publish_json(self, topic: str, payload: Dict[str, Any], qos: int = 0, retain: bool = False) -> bool:
        """Serializes and publishes a JSON payload without blocking."""
        if not self.is_connected:
            return False
        try:
            json_str = json.dumps(payload)
            info = self.client.publish(topic, payload=json_str, qos=qos, retain=retain)
            return info.rc == mqtt.MQTT_ERR_SUCCESS
        except Exception as e:
            logger.warning(f"Failed publishing to {topic}: {e}")
            return False

    # --- Step 3 Standard Topic Publishers ---
    def publish_environment(self, msg: EnvironmentalTelemetryMessage) -> bool:
        """Publishes to floattwin/farm01/environment"""
        return self.publish_json(
            self.config.topics.environment,
            msg.model_dump(),
            qos=self.config.qos.environment,
            retain=self.config.retained.environment,
        )

    def publish_electrical(self, msg: ElectricalTelemetryMessage) -> bool:
        """Publishes to floattwin/farm01/electrical"""
        return self.publish_json(
            self.config.topics.electrical,
            msg.model_dump(),
            qos=self.config.qos.electrical,
            retain=self.config.retained.electrical,
        )

    def publish_panels(self, msg: PanelTelemetryMessage) -> bool:
        """Publishes to floattwin/farm01/panels"""
        return self.publish_json(
            self.config.topics.panels,
            msg.model_dump(),
            qos=self.config.qos.panels,
            retain=self.config.retained.panels,
        )

    def publish_platform(self, msg: PlatformTelemetryMessage) -> bool:
        """Publishes to floattwin/farm01/platforms"""
        return self.publish_json(
            self.config.topics.platforms,
            msg.model_dump(),
            qos=self.config.qos.platforms,
            retain=self.config.retained.platforms,
        )

    def publish_inverter(self, msg: InverterTelemetryMessage) -> bool:
        """Publishes to floattwin/farm01/inverters"""
        return self.publish_json(
            self.config.topics.inverters,
            msg.model_dump(),
            qos=self.config.qos.inverters,
            retain=self.config.retained.inverters,
        )

    def publish_fault(self, msg: FaultEventMessage) -> bool:
        """Publishes to floattwin/farm01/faults (QoS 1)"""
        return self.publish_json(
            self.config.topics.faults,
            msg.model_dump(),
            qos=self.config.qos.faults,
            retain=self.config.retained.faults,
        )

    def publish_system_status(self, msg: SystemStatusMessage) -> bool:
        """Publishes to floattwin/farm01/system/status (QoS 1, Retained)"""
        return self.publish_json(
            self.config.topics.system_status,
            msg.model_dump(),
            qos=self.config.qos.system_status,
            retain=self.config.retained.system_status,
        )

    def publish_twin_state(self, msg: TwinStateMessage) -> bool:
        """Publishes to floattwin/farm01/twin/state"""
        return self.publish_json(
            self.config.topics.twin_state,
            msg.model_dump(),
            qos=self.config.qos.twin_state,
            retain=self.config.retained.twin_state,
        )

    def publish_alert(self, msg: AlertMessage) -> bool:
        """Publishes operational alerts to floattwin/farm01/alerts"""
        return self.publish_json(
            self.config.topics.alerts,
            msg.model_dump(),
            qos=self.config.qos.alerts,
            retain=self.config.retained.alerts,
        )
