from .telegram import Command, Telegram
from .telegram.fields import HWater, StatB


names = ["burner_on", "heating_for_hc", "heating_for_dhw"]

_common = [
    "boiler_status", "boiler_status_info", "hc1_state", "hc2_state", "hc3_state",
    "hot_water_state", "hot_water_status_info", "pump_modulation_pct",
]

# Messages, which are likely to change together with the state
_related = {
    "burner": _common + [
        "burner_state", "burner_current_phase", "burner_modulation_pct", "fan_modulation_pct", "fan_rpm",
        "burner_start_count", "burner_op_time", "boiler_temp", "boiler_return_temp", "flue_temp",
        "gas_consumption", "gas_consumption_heating", "gas_consumption_hot_water",
    ],
    "hc_demand": _common,
    "dhw_charging": _common + ["hot_water_temp", "boiler_temp", "boiler_return_temp"],
}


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
        self._inputs: dict[str, bool] = {}
        self._outdated: set[str] = set()

    def take_outdated(self) -> set[str]:
        """ Returns names of messages related to the states changed since the last call """
        outdated, self._outdated = self._outdated, set()
        return outdated

    def _update_inputs(self) -> None:
        inputs: dict[str, bool] = {}
        if self._burner:
            inputs["burner"] = self._burner.burner
            inputs["hc_demand"] = self._burner.hc_demand
        if self._hot_water:
            inputs["dhw_charging"] = self._hot_water.charging

        for name, value in inputs.items():
            # The first known value isn't a change
            if self._inputs.get(name, value) != value:
                self._outdated.update(_related[name])
        self._inputs = inputs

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
        self._update_inputs()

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
