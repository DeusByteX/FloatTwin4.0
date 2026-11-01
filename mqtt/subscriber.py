"""
FloatTwin 4.0 - MQTT Telemetry Subscriber and Ingestion Router.
Receives, validates, and dispatches MQTT messages to registered callback handlers.
"""
import json
import time
from typing import Optional, Dict, Any, Callable, List
import paho.mqtt.client as mqtt

from config.loader import MQTTConfig, load_mqtt_config
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    FarmStatusMessage,
    TwinStateMessage,
    AlertMessage,
    DecisionMessage,
)
from utils.logger import setup_logger

logger = setup_logger("mqtt_subscriber")


class FloatTwinMQTTSubscriber:
    """
    Subscribes to FloatTwin MQTT topics, validates payloads with Pydantic,
    and dispatches parsed objects to registered callbacks.
    """

    def __init__(self, config: Optional[MQTTConfig] = None):
        self.config = config or load_mqtt_config()
        self.client_id = f"{self.config.broker.client_id_prefix}_sub_{int(time.time())}"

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
        self.client.on_message = self._on_message

        self.is_connected = False
        self.received_messages: List[Dict[str, Any]] = []
        self.callbacks: Dict[str, List[Callable[[Any], None]]] = {
            self.config.topics.environment: [],
            self.config.topics.electrical: [],
            self.config.topics.panels: [],
            self.config.topics.platforms: [],
            self.config.topics.inverters: [],
            self.config.topics.faults: [],
            self.config.topics.system_status: [],
            self.config.topics.status: [],
            self.config.topics.twin_state: [],
            self.config.topics.alerts: [],
            self.config.topics.decision: [],
        }

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code == 0:
            self.is_connected = True
            logger.info(f"MQTT Subscriber connected to {self.config.broker.host}:{self.config.broker.port}")
            # Auto-subscribe to all farm topics under prefix
            wildcard = f"{self.config.topics.prefix}/#"
            self.client.subscribe(wildcard, qos=1)
            logger.info(f"Subscribed to topic pattern: {wildcard}")
        else:
            self.is_connected = False
            logger.warning(f"MQTT Subscriber connection failed: reason {reason_code}")

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties=None):
        self.is_connected = False
        logger.warning(f"MQTT Subscriber disconnected: {reason_code}")

    def register_callback(self, topic: str, callback: Callable[[Any], None]):
        """Registers a handler callback for a specific topic."""
        if topic not in self.callbacks:
            self.callbacks[topic] = []
        self.callbacks[topic].append(callback)

    def _on_message(self, client, userdata, message):
        topic = message.topic
        try:
            payload_str = message.payload.decode("utf-8")
            raw_data = json.loads(payload_str)
            self.received_messages.append({"topic": topic, "data": raw_data, "time": time.time()})

            parsed_obj = self.validate_and_parse(topic, raw_data)

            # Dispatch to topic callbacks
            if topic in self.callbacks:
                for cb in self.callbacks[topic]:
                    try:
                        cb(parsed_obj)
                    except Exception as err:
                        logger.error(f"Callback error on {topic}: {err}")

        except Exception as e:
            logger.warning(f"Rejected unparseable or invalid MQTT payload on '{topic}': {e}")

    def validate_and_parse(self, topic: str, raw_data: Dict[str, Any]) -> Any:
        """Parses and validates payload against schema based on topic."""
        if topic == self.config.topics.environment:
            return EnvironmentalTelemetryMessage(**raw_data)
        elif topic == self.config.topics.electrical:
            return ElectricalTelemetryMessage(**raw_data)
        elif topic == self.config.topics.status:
            return FarmStatusMessage(**raw_data)
        elif topic == self.config.topics.twin_state:
            return TwinStateMessage(**raw_data)
        elif topic == self.config.topics.alerts:
            return AlertMessage(**raw_data)
        elif topic == self.config.topics.decision:
            return DecisionMessage(**raw_data)
        return raw_data

    def connect(self, timeout: float = 5.0) -> bool:
        """Connects subscriber to MQTT broker."""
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
            logger.warning(f"Subscriber connection failure ({self.config.broker.host}): {e}")
            self.is_connected = False
            return False

    def disconnect(self):
        try:
            self.client.loop_stop()
            self.client.disconnect()
            self.is_connected = False
        except Exception as e:
            logger.debug(f"Subscriber disconnect error: {e}")
