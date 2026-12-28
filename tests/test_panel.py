""" Composite status values for the room unit """
import pytest

from bsbcontroller.telegram import Command
from bsbcontroller.telegram.fields import HWater, Schedule, StatB

from .helpers import decode

INF = Command.INF


@pytest.mark.parametrize("payload, expected", [
    ("00 00 00 59", StatB(burner=False, stage2=False, hc_demand=False)),
    ("00 00 00 5b", StatB(burner=False, stage2=False, hc_demand=True)),
    ("04 00 00 5b", StatB(burner=True, stage2=False, hc_demand=True)),
    ("14 00 00 5b", StatB(burner=True, stage2=True, hc_demand=True)),
    ("04 00 00 59", StatB(burner=True, stage2=False, hc_demand=False)),
])
def test_burner(payload: str, expected: StatB) -> None:
    assert decode("status_burner", payload, INF) == expected


@pytest.mark.parametrize("payload, expected, text", [
    ("01 00 45", HWater(enabled=True, push=False, charging=False), "ready"),
    ("01 01 4d", HWater(enabled=True, push=False, charging=True), "charging"),
    ("01 01 4f", HWater(enabled=True, push=True, charging=True), "charging, push"),
    ("01 00 47", HWater(enabled=True, push=True, charging=False), "ready, push"),
    ("01 00 41", HWater(enabled=False, push=False, charging=False), "ready, stby"),
])
def test_hot_water(payload: str, expected: HWater, text: str) -> None:
    value = decode("hot_water_status", payload, INF)
    assert value == expected
    assert str(value) == text


def test_heating_circuit() -> None:
    value = decode("hc1_status", "00 00 1e 27 60 84 ff ff 02 01", INF)
    assert (value.mode, value.current, value.running) == ("protection", "protection", True)
    assert str(value.plan).strip() == "05:00-06:30 16:00-22:00"
    assert not decode("hc1_status", "00 00 1e 27 60 84 ff ff 00 01", INF).running


@pytest.mark.parametrize("code, expected", [
    ("02", "comfort"),
    ("03", "comfort, pushed to reduced"),
    ("04", "reduced, pushed to comfort"),
    ("09", "unknown_0x09"),
])
def test_heating_circuit_presence_button(code: str, expected: str) -> None:
    assert decode("hc1_status", f"01 {code} ff ff ff ff ff ff 00 01", INF).current == expected


def test_dhw_info() -> None:
    value = decode("panel_info", "01 25 00 0a 20 27 60 87 ff ff 00 00", INF)
    assert value.outdoor_temp == pytest.approx(4.6, abs=0.05)
    assert value.water_pressure == 1.0
    assert str(value.plan).strip() == "05:20-06:30 16:00-22:30"


def test_plan_until_midnight() -> None:
    value = decode("hc1_status", "01 02 24 90 ff ff ff ff 00 01", INF)
    assert str(value.plan).strip() == "06:00-24:00"


def test_schedule_until_midnight() -> None:
    assert Schedule.enc("06:00-24:00")[:4] == [6, 0, 24, 0]
    for invalid in ["06:00-24:10", "06:00-25:00", "24:00-06:00", "06:60-07:00"]:
        with pytest.raises(Exception):
            Schedule.enc(invalid)


@pytest.mark.parametrize("payload, expected", [
    ("7f 06", "127/6: Legionella temperature not reached"),
    ("69 05", "105/5: Low water pressure"),
    ("69 63", "105/99: Maintenance message"),
    ("ff 00", "255/0: Unknown error"),
])
def test_error(payload: str, expected: str) -> None:
    assert str(decode("error", payload, INF)) == expected


def test_answers_for_room_unit() -> None:
    """ Answers have the same format as broadcasts """
    assert decode("hot_water_status_qa", "01 00 45") == HWater(enabled=True, push=False, charging=False)
    assert decode("status_burner", "04 00 00 5b") == StatB(burner=True, stage2=False, hc_demand=True)
