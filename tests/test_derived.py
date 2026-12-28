from bsbcontroller.derived import DerivedState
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
