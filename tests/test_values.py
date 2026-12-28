from typing import Any
import datetime

import pytest

from bsbcontroller.messages import messages, messages_by_id, messages_by_name
from bsbcontroller.telegram import Command, CrcError, Telegram
from bsbcontroller.telegram.fields import Date, Enable, HWaterMode, Temp

from .helpers import decode


@pytest.mark.parametrize("name, payload, expected", [
    ("boiler_temp", "00 0c 80", 50.0),
    ("outer_temp", "00 ff 80", -2.0),
    ("hc1_curve_steep", "00 00 4b", 1.5),
    ("hc1_curve_offset", "00 ff c0", -1.0),
    ("water_pressure", "00 00 0a", 1.0),
    ("hc2_room_temp_limitation", "00 00 20", 0.5),
    ("hc1_heat_request_delay", "00 00 a0", 10.0),
    ("burner_water_pressure", "00 04 4c", 1.1),
    ("sitherm_pro_state", "00 00 d8", "off_stby"),
    ("sitherm_pro_status_info", "00 00 d8", "off_stby"),
    ("burner_min_pause", "00 00 05", 5),
    ("error_history_1", "00 00 85", "133: No flame within safety time"),
    ("error_history_2", "00 85", "133: No flame within safety time"),
    ("error_history_3", "00 00 00", "none"),
    ("error_history_1_time", "00 7e 0c 1b 07 09 08 07 00", "27.12.2026 09:08:07"),
    ("error_history_2_time", "01 00 00 00 00 00 00 00 00", None),
    ("burner_ionisation_current", "00 01 f4", 5.0),
    ("fan_modulation_pct", "00 13 88", 50.0),
    ("hot_water_flow", "00 00 55", 8.5),
    ("gas_quality", "00 ff ff", -1),
    ("hot_water_operating_mode", "00 00", False),
    ("hot_water_operating_mode", "00 01", True),
    ("hot_water_operating_mode", "00 02", "eco"),
    ("legionella_function", "00 01", "periodic"),
    ("cc1_enabled", "00 02", "2-pipe"),
    ("hc1_pump", "00 00", False),
    ("hc1_pump", "00 01", True),
    ("hc1_pump", "00 ff", True),
])
def test_value(name: str, payload: str, expected: Any) -> None:
    assert decode(name, payload) == expected


@pytest.mark.parametrize("flag", ["01", "05"])
def test_null(flag: str) -> None:
    assert decode("boiler_temp", f"{flag} 00 00") is None
    assert decode("hc1_state", f"{flag} 72") is None


def test_summer_time() -> None:
    assert decode("summer_time_begin", "00 ff 03 19 ff ff ff ff 16", Command.INF) == "25.03."
    assert decode("summer_time_end", "00 ff 0a 19 ff ff ff ff 16", Command.INF) == "25.10."


def test_encoding() -> None:
    assert Enable.enc(True) == [0xFF]
    assert HWaterMode.enc(True) == [1]
    assert HWaterMode.enc("eco") == [2]
    assert Temp.dec(Temp.enc(-1.5)) == -1.5


def test_unique_ids() -> None:
    assert len(messages_by_id) == len(messages)


def test_corrupted_telegram() -> None:
    raw = bytearray(Telegram(messages[0]).to_raw())
    raw[5] ^= 0x01
    with pytest.raises(CrcError):
        Telegram.from_raw(bytes(raw), messages_by_id)


@pytest.mark.parametrize("name, param", [
    ("room2_setpoint", 0x2e3d1125),
    ("hc2_status_qa", 0x2e3d0211),
])
def test_ids_of_other_circuits(name: str, param: int) -> None:
    assert messages_by_name[name].param == param


@pytest.mark.parametrize("value, payload", [
    (datetime.datetime(2026, 12, 27, 9, 8, 7), "00 7e 0c 1b 07 09 08 07 00"), # Sunday
    (datetime.datetime(2026, 12, 28, 8, 48, 7), "00 7e 0c 1c 01 08 30 07 00"), # Monday
])
def test_datetime(value: datetime.datetime, payload: str) -> None:
    assert bytes(Date.enc(value)) == bytes.fromhex(payload)
