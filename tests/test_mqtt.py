import json
from typing import Any
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from bsbcontroller.derived import DerivedState
from bsbcontroller.locale import set_locale
from bsbcontroller.mqtt.client import MqttBsbClient


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> MqttBsbClient:
    monkeypatch.setattr("bsbcontroller.mqtt.client.mqtt_client.Client", MagicMock())
    config = {
        "connection": {"addr": "10.1.2.3", "port": 1884},
        "allow_set": ["room1_setpoint", "hc2_enabled"],
        "rename": {"room1_setpoint": "living_room", "outer_temp": "outside"},
    }
    return MqttBsbClient(MagicMock(callbacks=[], loggers=[], derived=DerivedState()), config)


def receive(client: Any, topic: str, payload: bytes) -> None:
    client._on_message(None, None, SimpleNamespace(topic=topic, payload=payload))


def test_broker_address(client: Any) -> None:
    client.start()
    assert client._client.connect.call_args.args[:2] == ("10.1.2.3", 1884)


def test_set_renamed(client: Any) -> None:
    receive(client, "home/boiler/living_room/set", b"21.5")
    client._bsb.set_value.assert_called_once_with("room1_setpoint", 21.5)


def test_set_not_renamed(client: Any) -> None:
    receive(client, "home/boiler/hc2_enabled/set", b"true")
    client._bsb.set_value.assert_called_once_with("hc2_enabled", True)


def test_set_not_allowed(client: Any) -> None:
    receive(client, "home/boiler/outside/set", b"1")
    client._bsb.set_value.assert_not_called()


def test_failed_set_does_not_stop_client(client: Any) -> None:
    client._bsb.set_value.side_effect = ValueError
    receive(client, "home/boiler/hc2_enabled/set", b"nonsense")


def test_reconnect(client: Any) -> None:
    for _ in range(2):
        client._on_connect(None, None, {}, 0)
        client._client.publish.reset_mock()
        client._bsb_callback("outer_temp", 5.0)
        client._client.publish.assert_called_once_with("home/boiler/outside/state", 5.0, retain=True)

    assert len(client._bsb.callbacks) == 1
    assert len(client._bsb.loggers) == 1
    assert len(client._enabled_topics) == len(client.items)


def test_derived_state(client: Any) -> None:
    client._bsb.derived.values["burner_on"] = True
    client._on_connect(None, None, {}, 0)
    client._client.publish.assert_any_call("home/boiler/burner_on/state", True, retain=True)
    assert "burner_on" not in [c.args[0] for c in client._bsb.get_value.call_args_list]


def test_locale(client: Any) -> None:
    def config() -> Any:
        client._client.publish.reset_mock()
        client._publish_config("outer_temp", client.items["outer_temp"])
        return json.loads(client._client.publish.call_args.kwargs["payload"])

    assert config()["name"] == "outside"
    try:
        set_locale("cs")
        assert config()["name"] == "Venkovní teplota"
        assert config()["uniq_id"] == "outside"
    finally:
        set_locale(None)


@pytest.mark.parametrize("topic, current, payload, written", [
    ("living_room", 20.0, b"20.0", False),
    ("living_room", 20.6875, b"20.7", False),
    ("living_room", 20.0, b"20.5", True),
    ("living_room", 20.0, b"20.1", True),
    ("living_room", None, b"20.0", True),
    ("hc2_enabled", True, b"true", False),
    ("hc2_enabled", False, b"true", True),
])
def test_set_only_changes(client: Any, topic: str, current: Any, payload: bytes, written: bool) -> None:
    client._bsb.get_value.return_value = current
    receive(client, f"home/boiler/{topic}/set", payload)
    assert client._bsb.set_value.called == written


def test_set_when_current_value_is_not_available(client: Any) -> None:
    client._bsb.get_value.side_effect = Exception
    receive(client, "home/boiler/living_room/set", b"20.0")
    client._bsb.set_value.assert_called_once()


def test_button_is_always_written(client: Any) -> None:
    client.enabled_requests.append("hot_water_push")
    client._bsb.get_value.return_value = True
    receive(client, "home/boiler/hot_water_push/set", b"true")
    client._bsb.set_value.assert_called_once_with("hot_water_push", True)
