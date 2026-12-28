from pathlib import Path

import pytest
import yaml

from bsbcontroller.config import config_schema, parse_requests
from bsbcontroller.messages import messages_by_name
from bsbcontroller.mqtt.messages import boiler_requests


def test_intervals() -> None:
    assert parse_requests(["hc2_enabled", {"boiler_temp": 60}]) == {"hc2_enabled": None, "boiler_temp": 60}


def test_later_item_replaces_previous() -> None:
    assert parse_requests([{"room1_temp": 600}, "room1_temp"]) == {"room1_temp": None}
    assert parse_requests(["room1_temp", {"room1_temp": 60}, {"room1_temp": 600}]) == {"room1_temp": 600}


example = yaml.safe_load((Path(__file__).parent.parent / "example.yaml").read_text())


def test_example() -> None:
    items = example["requests"]
    requests = parse_requests(items)
    assert len(requests) == len(items)
    assert requests["room1_temp"] == 600
    assert {*requests, *example["mqtt"]["allow_set"], *example["mqtt"]["rename"]} <= set(messages_by_name)


def test_example_keeps_original_entities() -> None:
    names = {example["mqtt"]["rename"].get(name, name) for name in boiler_requests}
    assert {
        "outside_temperature", "boiler_heating_status", "hc1_mode", "hc2_mode", "room1_temp_req", "room2_temp_req",
        "boiler_water_temp", "hc1_rampup_max_temp", "hc2_rampup_max_temp", "hc1_rampup_min_temp", "hc2_rampup_min_temp",
    } <= names


def test_schema() -> None:
    config_schema.validate(example)
    for invalid in [{"timezone": "Europe/Nowhere"}, {"locale": "xx"}, {"requests": ["nonsense"]}]:
        with pytest.raises(Exception):
            config_schema.validate(example | invalid)
