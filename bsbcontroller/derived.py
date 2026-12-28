from .telegram import Command, Telegram
from .telegram.fields import HWater, StatB


names = ["burner_on", "heating_for_hc", "heating_for_dhw"]


class DerivedState:
    """
    Simple states composed from more telegrams.

    Uses the status broadcasts for room units. The boiler sends them by itself on each change
    (and every 10 minutes), so the values are up to date without any polling.
    The same status can be also requested, which is needed only once after the start.
    """
    initial_requests = ["status_burner", "hot_water_status_qa"]

    def __init__(self) -> None:
        self._burner: StatB | None = None
        self._hot_water: HWater | None = None
        self.values: dict[str, bool] = {}

    def update(self, telegram: Telegram) -> dict[str, bool]:
        """ Returns changed values only """
        if telegram.cmd not in [Command.INF, Command.ANS]:
            return {}

        if telegram.name == "status_burner" and isinstance(telegram.value, StatB):
            self._burner = telegram.value
        elif telegram.name in ["hot_water_status", "hot_water_status_qa"] and isinstance(telegram.value, HWater):
            self._hot_water = telegram.value
        else:
            return {}

        values: dict[str, bool] = {}
        if self._burner:
            values["burner_on"] = self._burner.burner
            if self._hot_water:
                # The hot water has priority: HC request can last, but HC isn't heated meanwhile
                dhw = self._hot_water.charging
                values["heating_for_dhw"] = self._burner.burner and dhw
                values["heating_for_hc"] = self._burner.burner and self._burner.hc_demand and not dhw

        changed = {k: v for k, v in values.items() if self.values.get(k) != v}
        self.values.update(changed)
        return changed
