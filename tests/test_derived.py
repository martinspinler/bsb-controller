from bsbcontroller.messages import messages_by_name
from bsbcontroller.derived import DerivedState, _related
from bsbcontroller.telegram import Command

from .helpers import receive


def feed(state: DerivedState, name: str, payload: str) -> dict[str, bool]:
    return state.update(receive(name, payload, Command.INF))


def active(state: DerivedState) -> set[str]:
    return {k for k, v in state.values.items() if v}


def test_heating_interrupted_by_hot_water() -> None:
    s = DerivedState()
    feed(s, "hot_water_status", "01 00 45")
    feed(s, "status_burner", "00 00 00 5b") # Request for HC, not ignited yet
    assert active(s) == set()
    feed(s, "status_burner", "04 00 00 5b")
    assert active(s) == {"burner_on", "heating_for_hc"}
    feed(s, "hot_water_status", "01 01 4d")
    assert active(s) == {"burner_on", "heating_for_dhw"}
    feed(s, "status_burner", "14 00 00 5b")
    assert active(s) == {"burner_on", "heating_for_dhw"}
    feed(s, "hot_water_status", "01 00 45")
    feed(s, "status_burner", "00 00 00 5b")
    assert active(s) == set()


def test_hot_water_only() -> None:
    s = DerivedState()
    feed(s, "hot_water_status", "01 01 4f")
    feed(s, "status_burner", "04 00 00 59")
    assert active(s) == {"burner_on", "heating_for_dhw"}


def test_unknown_until_received() -> None:
    s = DerivedState()
    assert feed(s, "status_burner", "04 00 00 5b") == {"burner_on": True}
    assert "heating_for_hc" not in s.values


def test_only_changes_are_reported() -> None:
    s = DerivedState()
    assert feed(s, "status_burner", "00 00 00 59") == {"burner_on": False}
    assert feed(s, "status_burner", "00 00 00 59") == {}


def test_initial_requests() -> None:
    s = DerivedState()
    s.update(receive("status_burner", "04 00 00 5b"))
    s.update(receive("hot_water_status_qa", "01 00 45"))
    assert active(s) == {"burner_on", "heating_for_hc"}


def test_outdated_messages() -> None:
    s = DerivedState()
    feed(s, "hot_water_status", "01 00 45")
    feed(s, "status_burner", "00 00 00 59")
    assert s.take_outdated() == set() # Only the first known values

    feed(s, "status_burner", "00 00 00 5b") # Request for HC
    outdated = s.take_outdated()
    assert "hc2_state" in outdated and "burner_modulation_pct" not in outdated
    assert s.take_outdated() == set()

    feed(s, "status_burner", "04 00 00 5b")
    assert {"burner_modulation_pct", "boiler_temp"} <= s.take_outdated()
    feed(s, "status_burner", "14 00 00 5b") # Only higher power
    feed(s, "status_burner", "14 00 00 5b")
    assert s.take_outdated() == set()

    feed(s, "hot_water_status", "01 01 4d")
    assert "hot_water_temp" in s.take_outdated()


def test_outdated_messages_exist() -> None:
    assert {name for related in _related.values() for name in related} <= set(messages_by_name)
