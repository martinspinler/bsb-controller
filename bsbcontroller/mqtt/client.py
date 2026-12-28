import time
import threading
import json
import logging
from typing import Callable, Any

import paho.mqtt.client as mqtt_client

from .. import Bsb, derived
from ..locale import label
from ..telegram import Telegram, Command
from .templates import Template
from . import messages


logger = logging.getLogger("BSB")


class MqttBsbClient(threading.Thread):
    items = messages.boiler_requests
    enabled_requests: list[str]
    translations: dict[str, str]
    corrections: dict[str, Callable[[Any], Any]] = {}

    def __init__(self, bsb: Bsb, config: Any):
        threading.Thread.__init__(self)

        client = self._client = mqtt_client.Client(client_id="bsb")

        client.on_connect = self._on_connect
        client.on_message = self._on_message

        self._bsb = bsb

        self._values: dict[str, Any] = {}
        self._prefix = "home/boiler"
        self._enabled_topics: list[str] = []

        self._config = config
        self.translations = self._config.get("rename", {})
        self._requests_by_topic = {v: k for k, v in self.translations.items()}
        self.enabled_requests = self._config.get("allow_set", [])

        # Nothing is published until the topics are enabled in _on_connect
        self._bsb.callbacks.append(self._bsb_callback)
        self._bsb.loggers.append(self._bsb_log)

    def start(self) -> None:
        while True:
            try:
                connection = self._config.get("connection", {})
                addr = connection.get("addr", "127.0.0.1")
                port = connection.get("port", 1883)
                self._client.connect(addr, port, 60)
            except ConnectionRefusedError:
                time.sleep(5)
                continue
            else:
                break

        self._client.loop_start()

    def stop(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()

    def _on_connect(self, client: mqtt_client.Client, userdata: Any, flags: dict[str, Any], rc: Any) -> None:
        self._client.subscribe("#")

        # This is called on every reconnect: publish all values again, some changes could be lost
        self._values.clear()
        self.setup_mqtt_ha_discovery()
        for name, value in self._bsb.derived.values.items():
            self._bsb_callback(name, value)

        for name in self.items.keys():
            if name in derived.names:
                continue
            try:
                self._bsb.get_value(name)
            except Exception as e:
                # An exception in callback would stop the MQTT thread
                logger.warning(f"Can't get {name}: {e}")

    def _on_message(self, client: mqtt_client.Client, userdata: Any, msg: mqtt_client.MQTTMessage) -> None:
        topic = msg.topic

        if topic.startswith(f"{self._prefix}/") and topic.endswith("/set"):
            request = topic.removeprefix(f"{self._prefix}/").removesuffix("/set")
            request = self._requests_by_topic.get(request, request)

            if request in self.enabled_requests:
                val = msg.payload.decode()
                try:
                    val = json.loads(val)
                except Exception:
                    pass

                try:
                    if self._is_change(request, val):
                        self._bsb.set_value(request, val)
                except Exception as e:
                    logger.warning(f"Can't set {request} to {val}: {e}")

    def _is_change(self, request: str, value: Any) -> bool:
        """
        Compare with the current value in the boiler to avoid useless writes.

        Typical source is an automation synchronizing the value in both directions: each change made on
        the room unit would be written back. The automation can also round the value to 0.1.
        """
        template = self.items.get(request)
        if template is None or template.component == "button":
            return True

        try:
            current = self._bsb.get_value(request)
        except Exception:
            return True

        if isinstance(current, float) and isinstance(value, (int, float)) and not isinstance(value, bool):
            return abs(current - value) > 0.051
        return bool(current != value)

    def _bsb_callback(self, request: str, value: Any) -> None:
        if request in self._enabled_topics:
            added = False
            if request not in self._values:
                self._values[request] = None
                added = True

            if request in self.corrections:
                value = self.corrections[request](value)

            if value != self._values[request] or added:
                self._values[request] = value

                name = self.translations.get(request, request)
                self._client.publish(f"{self._prefix}/{name}/state", value, retain=True)

    def _bsb_log(self, telegram: Telegram) -> None:
        if telegram.cmd in [Command.INF]:
            self._bsb_callback(telegram.name, telegram.value)
        elif telegram.cmd == Command.ANS and telegram.dst != Telegram.DEF_SRC:
            self._bsb_callback(telegram.name, telegram.value)

    def _publish_config(self, request: str, template: Template) -> None:
        component = template.component
        name = self.translations.get(request, request)
        payload = template.payload | {
            "~": f"{self._prefix}/{name}",
            "name": label(request, name),
            "uniq_id": name,
        }

        topic = f"homeassistant/{component}/boiler/{name}/config"
        self._client.publish(topic=topic, payload=json.dumps(payload), qos=0, retain=True)
        if request not in self._enabled_topics:
            self._enabled_topics.append(request)

    def setup_mqtt_ha_discovery(self) -> None:
        for name, template in self.items.items():
            self._publish_config(name, template)
