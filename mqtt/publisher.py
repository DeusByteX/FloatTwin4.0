"""
FloatTwin 4.0 - Resilient MQTT Telemetry Publisher.
Publishes environmental, electrical, status, and alert telemetry with Paho MQTT.
"""
import json
import time
from typing import Optional, Dict, Any
import paho.mqtt.client as mqtt

from config.loader import MQTTConfig, load_mqtt_config
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    FarmStatusMessage,
    AlertMessage,
)
from utils.logger import setup_logger

logger = setup_logger("mqtt_publisher")


class FloatTwinMQTTPublisher:
    """
    Robust MQTT publisher with reconnection backoff, schema serialization,
    and QoS handling.
    """

    def __init__(self, config: Optional[MQTTConfig] = None):
        self.config = config or load_mqtt_config()
        self.client_id = f"{self.config.broker.client_id_prefix}_pub_{int(time.time())}"
        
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

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code == 0:
            self.is_connected = True
            logger.info(f"MQTT Publisher connected to {self.config.broker.host}:{self.config.broker.port}")
        else:
            self.is_connected = False
            logger.warning(f"MQTT Publisher connection failed with reason code: {reason_code}")

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties=None):
        self.is_connected = False
        logger.warning(f"MQTT Publisher disconnected. Reason: {reason_code}")

    def _on_publish(self, client, userdata, mid, reason_code=None, properties=None):
        self.published_message_count += 1

    def connect(self, timeout: float = 5.0) -> bool:
        """Connects to the configured MQTT broker with retry."""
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
            logger.warning(f"Failed to connect to MQTT broker ({self.config.broker.host}:{self.config.broker.port}): {e}")
            self.is_connected = False
            return False

    def disconnect(self):
        """Disconnects and terminates the background loop."""
        try:
            self.client.loop_stop()
            self.client.disconnect()
            self.is_connected = False
        except Exception as e:
            logger.debug(f"Error during disconnect: {e}")

    def publish_json(self, topic: str, payload: Dict[str, Any], qos: int = 0, retain: bool = False) -> bool:
        """Serializes and publishes a JSON payload to a specified MQTT topic."""
        try:
            json_str = json.dumps(payload)
            info = self.client.publish(topic, payload=json_str, qos=qos, retain=retain)
            return info.rc == mqtt.MQTT_ERR_SUCCESS
        except Exception as e:
            logger.error(f"Failed to publish message to {topic}: {e}")
            return False

    def publish_environment(self, msg: EnvironmentalTelemetryMessage) -> bool:
        return self.publish_json(
            self.config.topics.environment,
            msg.model_dump(),
            qos=self.config.qos.telemetry,
            retain=self.config.retained.telemetry,
        )

    def publish_electrical(self, msg: ElectricalTelemetryMessage) -> bool:
        return self.publish_json(
            self.config.topics.electrical,
            msg.model_dump(),
            qos=self.config.qos.telemetry,
            retain=self.config.retained.telemetry,
        )

    def publish_status(self, msg: FarmStatusMessage) -> bool:
        return self.publish_json(
            self.config.topics.status,
            msg.model_dump(),
            qos=self.config.qos.status,
            retain=self.config.retained.status,
        )

    def publish_alert(self, msg: AlertMessage) -> bool:
        return self.publish_json(
            self.config.topics.alerts,
            msg.model_dump(),
            qos=self.config.qos.alerts,
            retain=self.config.retained.alerts,
        )
