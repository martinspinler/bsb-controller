from pathlib import Path

import yaml

from bsbcontroller.config import parse_requests


def test_intervals() -> None:
    assert parse_requests(["hc2_enabled", {"boiler_temp": 60}]) == {"hc2_enabled": None, "boiler_temp": 60}


def test_later_item_replaces_previous() -> None:
    assert parse_requests([{"room1_temp": 600}, "room1_temp"]) == {"room1_temp": None}
    assert parse_requests(["room1_temp", {"room1_temp": 60}, {"room1_temp": 600}]) == {"room1_temp": 600}


def test_example() -> None:
    items = yaml.safe_load((Path(__file__).parent.parent / "example.yaml").read_text())["requests"]
    requests = parse_requests(items)
    assert len(requests) == len(items)
    assert requests["room1_temp"] == 600
