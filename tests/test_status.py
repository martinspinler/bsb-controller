import pytest

from .helpers import decode


@pytest.mark.parametrize("code, expected", [
    ("02", "fault"),
    ("11", "finishing"),
    ("18", "frost_protection"),
    ("19", "off"),
    ("a6", "HC"),
    ("a7", "partial HC"),
    ("a8", "hotwater"),
    ("a9", "partial hotwater"),
    ("aa", "HC + hotwater"),
    ("ab", "partial HC + hotwater"),
    ("ad", "release HC + hotwater"),
    ("ae", "release hotwater"),
    ("af", "release HC"),
])
def test_boiler_status(code: str, expected: str) -> None:
    assert decode("boiler_status_info", f"00 {code}") == expected


def test_circuit_status() -> None:
    assert decode("hc1_state", "00 72") == "heat_comfort"
    assert decode("hc1_state", "00 76") == "summer_operation"


def test_unknown_code_is_visible() -> None:
    assert decode("hc1_state", "00 ff") == "unknown_0xff"


def test_burner_phase_has_own_codes() -> None:
    assert decode("burner_current_phase", "00 04") == "STY"
    assert decode("burner_current_phase", "00 05") == "phase_5"
    assert decode("burner_current_phase", "00 10") == "modulation"
    assert decode("boiler_status_info", "00 10") == "released_partial_load"


def test_sitherm() -> None:
    assert decode("sitherm_operating_phase", "00 03") == "standby"
    assert decode("sitherm_pro_state", "00 00 12") == "in_operation"
