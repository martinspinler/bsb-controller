import abc
import inspect
import re
from typing import Type, Optional, Any, ClassVar
from struct import pack, unpack
from dataclasses import dataclass

import datetime

from ..locale import translate


def clamp(n: int, smallest: int, largest: int) -> int:
    return max(smallest, min(n, largest))


class Field(abc.ABC):
    #In a ret telegram, flag 00 indicates a "normal" value, 01 a null value. In the latter case, the <value> byte should be ignored.
    #In a set telegram, the flag is set to:
    #01 when setting the value of a non-nullable field;
    #05 when setting a value for a nullable field;
    #06 when setting a nullable field to NULL (in this case, the <value> byte will be ignored).
    @classmethod
    def dec(cls, data: list[int]) -> Any:
        raise NotImplementedError(f"dec missing for {cls}")

    @classmethod
    def enc(cls, value: Any) -> list[int]:
        raise NotImplementedError(f"enc missing for {cls}")


class Temp(Field):
    @classmethod
    def dec(cls, data: list[int]) -> float:
        return int(unpack("!h", bytes(data[0:2]))[0]) / 64

    @classmethod
    def enc(cls, value: float | None) -> list[int]:
        return list(pack("!h", 0 if value is None else round(value * 64)))


class OnOff(Field):
    @classmethod
    def dec(cls, data: list[int]) -> bool:
        return data[0] > 0

    @classmethod
    def enc(cls, value: bool) -> list[int]:
        return [1 if value else 0]


class Enum(Field):
    values: dict[int, Any] = {}
    offset = 0
    unknown: str | Type[Exception] = "unknown"

    _values_rev = None

    @classmethod
    def dec(cls, data: list[int]) -> Any:
        raw = data[cls.offset]
        ret = cls.values.get(raw, cls.unknown)
        if inspect.isclass(ret) and issubclass(ret, Exception):
            raise ret
        # Keep the raw code visible, so the unknown values can be identified from logs
        return f"{ret}_0x{raw:02x}" if raw not in cls.values else ret

    @classmethod
    def enc(cls, value: Any) -> list[int]:
        if cls._values_rev is None:
            cls._values_rev = dict((v, k) for k, v in cls.values.items())
        return [cls._values_rev[value]]


class Enable(Enum):
    values: dict[int, bool] = {
        0xFF: True,
        0x00: False,
    }

    @classmethod
    def dec(cls, data: list[int]) -> bool:
        # Only the lowest bit is significant: both 0x01 and 0xFF are used for True
        return bool(data[0] & 0x01)


class HWaterMode(Enum):
    values: dict[int, bool | str] = {
        0: False,
        1: True,
        2: "eco",
    }


class CoolingCircuit(Enum):
    values: dict[int, bool | str] = {
        0: False,
        1: "4-pipe",
        2: "2-pipe",
    }


class Legionella(Enum):
    values = {
        0: "off",
        1: "periodic",
        2: "fixed_weekday",
    }


class CStatus(Enum):
    """
    Common status codes, shared by status of heating circuits, hot water, boiler and burner.

    Codes for heat pumps, solar, cooling etc. are omitted.
    """
    values = {
        0x00: "disabled", # shown as ---
        0x01: "safety_limiter_tripped",
        0x02: "fault",
        0x03: "limiter_tripped",
        0x04: "manual_control",
        0x05: "chimney_sweep_full_load",
        0x06: "chimney_sweep_partial_load",
        0x07: "chimney_sweep",
        0x08: "locked_manual",
        0x09: "locked_automatic",
        0x0a: "locked",
        0x0b: "startup_relief",
        0x0c: "startup_relief_partial_load",
        0x0d: "return_limitation",
        0x0e: "return_limitation_partial_load",
        0x0f: "released",
        0x10: "released_partial_load",
        0x11: "finishing", # dobeh # overrun_active
        0x12: "in_operation",
        0x13: "released",
        0x14: "minimal_limitation",
        0x15: "minimal_limitation_partial_load",
        0x16: "minimal_limitation_active",
        0x17: "frost_protection_plant",
        0x18: "frost_protection",
        0x19: "off",
        0x1a: "emergency_operation",
        0x1b: "locked_external",
        0x33: "no_request",
        0x38: "overheat_protection",
        0x3a: "charging_hotwater",
        0x43: "charging_forced_active",
        0x44: "charging_partial",
        0x45: "charging_active",
        0x46: "charged_max_storage_temp",
        0x47: "charged_max_charging_temp",
        0x48: "charged_forced_temp",
        0x49: "charged_req_temp",
        0x4a: "charged_partially",
        0x4b: "charged", # Hot water status r.8009
        0x4c: "cold",
        0x4f: "discharge_protection",
        0x50: "charging_time_limitation",
        0x51: "charging_locked",
        0x52: "charging_lock_active",
        0x53: "forced_max_storage_temp",
        0x54: "forced_max_charging_temp",
        0x55: "forced_legionella_temp",
        0x56: "forced_nominal_temp",
        0x5c: "push_legionella_temp",
        0x5d: "charging_forced", # Push, zadana T
        0x5e: "push_active",
        0x5f: "charging_to_legionella_temp",
        0x60: "charging_to_req_temp", # Nabijeni, jmen. zadana teplota
        0x61: "charging_to_reduced_temp",
        0x62: "charged_legionella_temp",
        0x63: "charged_nominal_temp",
        0x64: "charged_reduced_temp",
        0x65: "room_frost_protection",
        0x66: "screed_drying",
        0x67: "limited_boiler_protection",
        0x68: "limited_hotwater_priority",
        0x69: "limited_buffer",
        0x6a: "heating_limited",
        0x6b: "forced_draw_buffer",
        0x6c: "forced_draw_hotwater",
        0x6d: "forced_draw_source",
        0x6e: "forced_draw",
        0x6f: "optimized_start_boost",
        0x70: "optimized_start",
        0x71: "boost_heating",
        0x72: "heat_comfort", # on_heating_mode! (Prelozeno jako Rezim vytapeni komfort)
        0x73: "optimized_stop",
        0x74: "heat_reduced", # reduced_heating_mode, Tlumeny provoz vytapeni
        0x75: "flow_frost_protection",
        0x76: "summer_operation",
        0x77: "daily_eco",
        0x78: "setback_reduced", # pokles redukovan
        0x79: "setback_frost_protection",
        0x7a: "room_temp_limitation",
        0x7b: "safety_limiter_test",
        0x7c: "charging_limited",
        0x89: "heating",
        0x8d: "boiler_frost_protection",
        0xa2: "heating_off",
        # In operation: the boiler works for the given consumer, but the burner may be off
        # (before ignition, pauses at partial load), see StatB for the burner state
        0xa6: "HC",
        0xa7: "partial HC",
        0xa8: "hotwater",
        0xa9: "partial hotwater",
        0xaa: "HC + hotwater",
        0xab: "partial HC + hotwater",
        # Released: the operation is requested / allowed
        0xad: "release HC + hotwater",
        0xae: "release hotwater",
        0xaf: "release HC",
        0xb0: "locked_outdoor_temp",
        0xc6: "locked_eco",
        0xc7: "hotwater_draw",
        0xc8: "ready",
        0xc9: "standby_charging",
        0xcb: "full_charging",
        0xd3: "fault_position",
        0xd4: "start_prevention",
        0xd5: "shutdown",
        0xd6: "safety_time",
        0xd7: "startup",
        0xd8: "off_stby",
        0xd9: "home_run",
        0xda: "prepurge",
        0xdb: "postpurge",
        0xdc: "controller_stop",
        0xdf: "frost_protection_instant_heater",
        0xe0: "ignition",
        0xe1: "settling_time",
        0xe2: "exotic_gas",
        0xe3: "drift_test",
        0xe4: "special_operation",
        0xe5: "adjustment",
        0xe7: "drift_test_manual",
        0xe8: "flue_temp_shutdown",
        0xe9: "flue_temp_power_limitation",
        0xea: "flue_temp_too_high",
        0xeb: "water_pressure_low",
        0xf5: "safety_limiter_power_limitation",
        0xf8: "pump_continuous",
        0xfd: "low_flow",
    }


class CStatus16(CStatus):
    """ The same codes in the 16b value """
    offset = 1


class BurnerPhase(Enum):
    """ Phase number of the burner control (line 8390), these are not the common status codes """
    values = {
        **{i: f"phase_{i}" for i in range(0x01, 0x19)},
        0x03: "TNN",
        0x04: "STY",
        0x0d: "TSA",
        0x10: "modulation",
    }


class SithermPhase(Enum):
    values = {
        0x00: "locked",
        0x01: "stepper_test",
        0x02: "drift_test_manual_start",
        0x03: "standby",
        0x04: "initialization",
        0x05: "ignition",
        0x06: "cold_start_detection",
        0x07: "pre_control",
        0x08: "stabilization",
        0x09: "control",
        0x0a: "exotic_gas",
        0x0b: "drift_test_active",
        0x0c: "drift_test_due",
        0x0d: "drift_test_overdue",
        0x12: "ada_interval_due",
    }


class OpMode(Enum):
    values = {
        0: 'protection',
        1: 'automatic',
        2: "reduced",
        3: "comfort",
    }


class Int(Field):
    size: int
    char: str

    @classmethod
    def dec(cls, data: list[int]) -> int:
        return int(unpack(f"!{cls.char}", bytes(data[0:cls.size]))[0])

    @classmethod
    def enc(cls, data: int) -> list[int]:
        return list(pack(f"!{cls.char}", data))


class Int8(Int):
    size = 1
    char = 'B'


class Int16(Int):
    size = 2
    char = 'H'


class SInt16(Int):
    size = 2
    char = 'h'


class Int32(Int):
    size = 4
    char = 'L'


class Fixed(Field):
    """ Unsigned 16b value with fixed divisor """
    divisor: int

    @classmethod
    def dec(cls, data: list[int]) -> float:
        return int(unpack("!H", bytes(data[0:2]))[0]) / cls.divisor

    @classmethod
    def enc(cls, value: float) -> list[int]:
        return list(pack("!H", round(value * cls.divisor)))


class Float10(Fixed):
    divisor = 10


class Float16(Fixed):
    divisor = 16


class Float50(Fixed):
    divisor = 50


class Float100(Fixed):
    divisor = 100


class Float1000(Fixed):
    divisor = 1000


class DayMonth(Field):
    """ Used for beginning / end of the summer time """
    @classmethod
    def dec(cls, data: list[int]) -> str:
        return f"{data[2]:02}.{data[1]:02}."


class Date(Field):
    @classmethod
    def dec(cls, data: list[int]) -> str:
        _, Y, M, D, d, h, m, s, _ = data
        return f"{D:02}.{M:02}.{Y + 1900:02} {h:02}:{m:02}:{s:02}"

    @classmethod
    def enc(cls, value: Any) -> list[int]:
        v = value
        if isinstance(value, str):
            date_format = '%Y-%m-%d %H:%M:%S'
            v = datetime.datetime.strptime(value, date_format)

        if isinstance(v, datetime.datetime):
            return [0, v.year - 1900, v.month, v.day, v.isoweekday(), v.hour, v.minute, v.second, 0]

        return []


class DateTime(Field):
    """ Read-only value with the null flag """
    @classmethod
    def dec(cls, data: list[int]) -> str:
        return Date.dec([0, *data])


@dataclass
class Error(Field):
    """ Error code + subcode; for the maintenance message (105) the subcode holds the maintenance code """
    code: int
    subcode: int

    texts: ClassVar[dict[int, str]] = {
        10: "Outdoor temperature sensor",
        20: "Boiler temperature sensor",
        26: "Common flow temperature sensor",
        28: "Flue gas temperature sensor",
        40: "Return temperature sensor",
        50: "Hot water temperature sensor",
        60: "Room temperature sensor 1",
        61: "Room unit 1",
        65: "Room temperature sensor 2",
        83: "BSB short circuit",
        84: "BSB address collision",
        95: "Invalid time",
        105: "Maintenance message",
        109: "Boiler temperature supervision",
        110: "Safety temperature limiter lockout",
        111: "Temperature limiter shutdown",
        118: "Water pressure critically low",
        119: "Pressure switch error",
        121: "Flow temperature supervision, HC1",
        122: "Flow temperature supervision, HC2",
        127: "Legionella temperature not reached",
        128: "Loss of flame during operation",
        129: "Fan speed limit violated",
        130: "Flue gas temperature too high",
        131: "Burner fault",
        132: "Gas or air pressure switch",
        133: "No flame within safety time",
        151: "Internal boiler error",
        152: "Parameterization error",
        153: "Reset button pressed",
        160: "Fan fault",
        161: "Maximum fan speed exceeded",
        164: "Flow switch doesn't respond",
        169: "Sitherm Pro system error",
    }
    maintenance_texts: ClassVar[dict[int, str]] = {
        1: "Burner operating hours exceeded",
        2: "Number of burner starts exceeded",
        3: "Service interval exceeded",
        5: "Low water pressure",
        10: "Replace battery of outdoor sensor",
        18: "Low water pressure 2",
        21: "Maximum flue gas temperature exceeded",
        22: "Low water pressure 3",
    }

    def __str__(self) -> str:
        text = self.texts.get(self.code, "Unknown error")
        if self.code == 105:
            text = self.maintenance_texts.get(self.subcode, text)
        return f"{self.code}/{self.subcode}: {translate(text)}"

    @classmethod
    def dec(cls, data: list[int]) -> "Error":
        return cls(data[0], data[1])


class ErrorCode(Field):
    """ Error code in the error history """
    @classmethod
    def dec(cls, data: list[int]) -> str:
        code = int.from_bytes(bytes(data), "big")
        return f"{code}: {translate(Error.texts.get(code, 'Unknown error'))}" if code else "none"


@dataclass
class HWater(Field):
    """
    Hot water status for the room unit.
    data[0] and data[1] are not decoded; data[0] is not a null flag.
    """
    enabled: bool
    push: bool
    charging: bool

    def __str__(self) -> str:
        s = "charging" if self.charging else "ready"
        s += ", push" if self.push else ""
        s += "" if self.enabled else ", stby"
        return s

    @classmethod
    def dec(cls, data: list[int]) -> "HWater":
        return cls(
            enabled=bool(data[2] & 0x04),
            push=bool(data[2] & 0x02),
            charging=bool(data[2] & 0x08),
        )


@dataclass
class StatB(Field):
    """
    Burner status for the room unit. The boiler broadcasts it on each change and every 10 minutes.

    burner: the burner is running
    stage2: 2nd stage of the burner; modulating boiler sets it while running at higher power,
            always together with the first bit
    hc_demand: some heating circuit requests heat; it is set before the ignition and
            stays set also when the hot water charging has priority.
    """
    burner: bool
    stage2: bool
    hc_demand: bool

    def __str__(self) -> str:
        return f"Burner: {'on' if self.burner else 'off'}{' (2)' if self.stage2 else ''}, HC demand: {self.hc_demand}"

    @classmethod
    def dec(cls, data: list[int]) -> "StatB":
        return cls(
            burner=bool(data[0] & 0x14),
            stage2=bool(data[0] & 0x10),
            hc_demand=bool(data[3] & 0x02),
        )


@dataclass
class Plan(Field):
    plan: list[Optional[tuple[str, str]]]

    def __str__(self) -> str:
        return " ".join(["{0}-{1}".format(*p) if p is not None else "" for p in self.plan])

    @staticmethod
    def _time(value: int) -> str:
        # Unit is 10 minutes, end of the day is 24:00 (can't be represented by datetime.time)
        return f"{value // 6:02}:{value % 6 * 10:02}"

    @classmethod
    def dec(cls, data: list[int]) -> "Plan":
        plan: list[Optional[tuple[str, str]]] = []
        for i in [0, 2, 4]:
            if data[i] == 0xFF:
                plan.append(None)
            else:
                plan.append((cls._time(data[i]), cls._time(data[i + 1])))
        return cls(plan)


@dataclass
class StatHW(Field):
    stby: bool
    outdoor_temp: float
    water_pressure: float
    plan: Plan

    def __str__(self) -> str:
        return f"OT: {self.outdoor_temp:5.1f}, WP: {self.water_pressure:.1f} Stby: {self.stby} Plan: {self.plan}"

    @classmethod
    def dec(cls, data: list[int]) -> "StatHW":
        return cls(
            bool(data[10] & 0x08),
            Temp.dec(data[0:2]),
            Float10.dec(data[2:4]),
            Plan.dec(data[4:10]),
        )


@dataclass
class HCStat(Field):
    mode: str
    current: str
    plan: Plan
    running: bool

    current_values: ClassVar[dict[int, str]] = {
        0: 'protection',
        1: 'reduced',
        2: 'comfort',
        3: 'comfort, pushed to reduced', # by presence button on the room unit
        4: 'reduced, pushed to comfort',
    }

    def __str__(self) -> str:
        return f"mode: {self.mode} cur: {self.current} run: {self.running} plan: {self.plan}"

    @classmethod
    def dec(cls, data: list[int]) -> "HCStat":
        return cls(
            OpMode.dec(data[0:1]),                    # Currently selected mode
            HCStat.current_values.get(data[1], f'unknown_0x{data[1]:02x}'), # Mode applied by schedule
            Plan.dec(data[2:8]),
            # The boiler works for some HC, i.e. not suppressed by hot water charging. The value is common:
            # it is set also for HC which doesn't heat at all (see hcX_state for state of the single HC).
            # It is not a state of burner: the ignition comes up to minutes later.
            data[8] == 0x02
        )
        #unknown2 = data[9]


class Schedule(Field):
    @classmethod
    def dec(cls, data: list[int]) -> str:
        groups = [data[(i * 4):(i * 4 + 4)] for i in range(3)]
        return " ".join(["{0:02}:{1:02}-{2:02}:{3:02}".format(*time[0:4]) for time in groups if not (time[0] & 0x80)])

    @classmethod
    def enc(cls, value: Any) -> list[int]:
        ret = []
        match = re.findall(r'(\d+):(\d+)-(\d+):(\d+)', value)
        if not match:
            raise Exception("Can't parse time from schedule")
        for i in range(3):
            if len(match) > i:
                h1, m1, h2, m2 = [int(x) for x in match[i]]
                for h, m in [(h1, m1), (h2, m2)]:
                    if (clamp(h, 0, 23) != h or clamp(m, 0, 59) != m) and (h, m) != (24, 0):
                        raise Exception("Can't parse time from schedule")
                if h1 * 60 + m1 > h2 * 60 + m2:
                    raise Exception("Can't parse time from schedule")
                ret += [h1, m1, h2, m2]
            else:
                ret += [0x80, 0, 0, 0]
        return ret
