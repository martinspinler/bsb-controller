from typing import Optional, Type

from .telegram import Flag, Message as M
from .telegram import fields as f


FB = Flag.FB
LB = Flag.LB
NN = Flag.NONE
SB = Flag.IF | Flag.BC
LI = Flag.IF | Flag.LB
QI = Flag.QI

i2d = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def HC(param: int, flags: Flag, fields: Optional[Type[f.Field]], name: str) -> list[M]:
    """ Create the message for all heating circuits, param is ID of the 1st one """
    return [M(param + (i << 24), flags, fields, name.format(hc=i + 1)) for i in range(3)]


#   0x10000000 # flag
#   0x20000000 # writable flag?
#   0x08000000 # indexable flag?
#   0x07000000 # index mask?
messages = [
    # Identification:
    # 0x008500DD ...: QAA75.910/349
    # 0x007B00E7 ...: Baxi Luna Platinum+ 1.24
    M(0x05000064, NN, None,         "identify"),
    #M(0x05050064, NN, None,         "identify"), # Request from T1
    M(0x0500009d, FB, f.DayMonth,   "summer_time_end"),
    M(0x0500009e, FB, f.DayMonth,   "summer_time_begin"),
    M(0x053d0248, NN, None,         "unknown1"),
    M(0x0500006c, SB, f.Date,       "datetime"),
    M(0x0500006b, NN, f.Error,      "error"),
    *HC(0x2d000211, NN, f.HCStat,       "hc{hc}_status"), # This is for INF K->B. For QUR and ANS is used 0x2d3d0211
    *HC(0x2d3d0211, NN, f.HCStat,       "hc{hc}_status_qa"),
    M(0x31000212, NN, f.HWater,     "hot_water_status"), # This is for INF. For QUR and ANS is used 0x313d0212
    M(0x313d0212, NN, f.HWater,     "hot_water_status_qa"),
    M(0x05000213, NN, f.StatB,      "status_burner"),
    M(0x053d0213, NN, f.StatB,      "status_burner"), # Request from T1
    M(0x3d2d0215, LI, f.Temp,       "room1_temp_status"), # This is for INF T->K
    M(0x3e2e0215, LI, f.Temp,       "room2_temp_status"),
    M(0x05000219, NN, f.StatHW,     "panel_info"),
    M(0x053d0219, NN, f.StatHW,     "panel_info_qa"), # Request from T1
    M(0x053d0236, FB, f.OnOff,      "standby"),
    *HC(0x053d04c0, FB, f.Enable,       "hc{hc}_enabled"),
    M(0x0d3d0519, FB, f.Temp,       "boiler_temp"),
    M(0x0d3d0923, FB, f.Temp,       "boiler_temp_setpoint"),
    M(0x113d051a, FB, f.Temp,       "boiler_return_temp"),
    M(0x053d051d, FB, f.Temp,       "flue_temp"),
    *HC(0x2d3d051e, FB, f.Temp,         "room{hc}_temp"),
    M(0x053d0521, FB, f.Temp,       "outer_temp"),
    M(0x313d052f, FB, f.Temp,       "hot_water_temp"),
    M(0x053d056f, FB, f.Temp,       "outer_temp_min"),
    M(0x053d056e, FB, f.Temp,       "outer_temp_max"),
    M(0x313d0571, FB, f.HWaterMode, "hot_water_operating_mode"),
    M(0x313d0573, FB, f.OnOff,      "hot_water_push"),
    *HC(0x2d3d0574, FB, f.OpMode,       "hc{hc}_operating_mode"),
    *HC(0x2d3d058e, FB, f.Temp,         "room{hc}_req_comfort_temp"),
    *HC(0x2d3d0590, FB, f.Temp,         "room{hc}_req_reduced_temp"),
    *HC(0x2d3d0592, FB, f.Temp,         "hc{hc}_temp_antifreeze"),
    *HC(0x2d3d0593, FB, f.Temp,         "room{hc}_setpoint_current"),
    *HC(0x2d3d05a5, FB, f.Temp,         "hc{hc}_temp_comfort_max"),
    *HC(0x2d3d05f6, FB, f.Float50,      "hc{hc}_curve_steep"),
    *HC(0x2d3d0603, FB, f.Int8,         "hc{hc}_room_influence_pct"),
    *HC(0x2d3d060b, FB, f.Enable,       "hc{hc}_curve_adaptation"),
    *HC(0x2d3d0610, FB, f.Temp,         "hc{hc}_curve_offset"),
    *HC(0x2d3d0614, FB, f.Temp,         "hc{hc}_room_temp_limitation"),
    *HC(0x213d17bb, FB, f.Float16,      "hc{hc}_heat_request_delay"), # seconds
    *HC(0x213d0518, FB, f.Temp,         "hc{hc}_flow_temp"),
    *HC(0x213d0667, FB, f.Temp,         "hc{hc}_flow_temp_setpoint"),
    *HC(0x213d0662, FB, f.Temp,         "hc{hc}_flow_max_temp"),
    *HC(0x213d0663, FB, f.Temp,         "hc{hc}_flow_min_temp"),
    M(0x313d06b9, FB, f.Temp,       "req_hot_water_nominal_temp"),
    M(0x313d06ba, FB, f.Temp,       "req_hot_water_reduced_temp"),
    M(0x053d06e8, NN, None,         "phone_number"), # 30 30 30 30 30 30 31 31 30 30 30 00 00 00 00 00
    M(0x313d074b, FB, f.Temp,       "req_hot_water_temp"),
    M(0x313d0759, FB, f.Legionella, "legionella_function"),
    M(0x053d07a1, FB, f.CStatus,    "hot_water_state"),
    M(0x053d07a2, FB, f.CStatus,    "hot_water_status_info"), # Information menu
    M(0x053d07a3, FB, f.CStatus,    "hc1_state"), # 8000 # State menu: state central heating
    M(0x053d07a4, FB, f.CStatus,    "hc1_state_central_heating"), # Information menu
    M(0x053d07a5, FB, f.CStatus,    "hc2_state"), # 8001 # state central heating
    M(0x053d07a6, FB, f.CStatus,    "hc2_state_central_heating"), # Information menu
    M(0x053d07a7, FB, f.CStatus,    "hc3_state"), # 8002 # state central heating
    M(0x053d07a8, FB, f.CStatus,    "hc3_state_central_heating"), # Information menu
    M(0x053d07a9, FB, f.CStatus,    "boiler_status"), # State menu
    M(0x053d07aa, FB, f.CStatus,    "boiler_status_info"), # Information menu
    M(0x053d0805, FB, f.Float10,    "water_pressure"),
    M(0x053d0826, FB, f.Int8,       "pump_modulation_pct"),
    M(0x053d0834, FB, f.Int8,       "burner_modulation_pct"),
    M(0x053d08a5, FB, f.Int32,      "burner_start_count"),
    M(0x0d3d093b, FB, f.Int32,      "burner_op_time"),
    M(0x113d0e08, FB, f.Temp,       "burner_switching_diff"),
    M(0x113d0e09, FB, f.Temp,       "burner_switching_diff_off_min"),
    M(0x113d0e0a, FB, f.Temp,       "burner_switching_diff_off_max"),
    M(0x093d2f9a, FB, f.Int16,      "burner_min_pause"), # seconds
    M(0x093d0f80, FB, f.Int16,      "heating_max_fan_rpm"),
    M(0x093d120f, FB, f.Float10,    "heating_max_power"), # kW
    M(0x113d3051, FB, f.Int8,       "pump_overrun_time"), # minutes
    M(0x053d03f1, FB, f.Int16,      "service_interval_burner_hours"),
    M(0x053d03f3, FB, f.Int16,      "burner_hours_since_service"),
    M(0x053d0c69, FB, f.Int16,      "service_interval_burner_starts"),
    M(0x053d05e0, FB, f.Int16,      "burner_starts_since_service"),
    M(0x053d05e1, FB, f.Int8,       "service_interval_months"),
    M(0x053d05e2, FB, f.Int8,       "months_since_service"),
    *[M(0x053d06d3 + i, FB, f.DateTime, f"error_history_{i + 1}_time") for i in range(10)],
    *[M(0x053d0814 + i, FB, f.ErrorCode, f"error_history_{i + 1}") for i in range(10)],
    M(0x053d09a3, FB, f.Enable,     "hw_pump"),
    M(0x053d09a5, FB, f.Enable,     "hc1_pump"),
    M(0x053d0a73, FB, f.CoolingCircuit, "cc1_enabled"), # cooling circuit
    *HC(0x213d0a88, FB, f.Temp,         "hc{hc}_flow_temp_setpoint_room_stat"), # FIXME
    *[M(0x053d0a8c + i, NN, f.Schedule, "hc1_time_prog_{0}".format(i2d[i])) for i in range(7)],
    *[M(0x053d0aa0 + i, NN, f.Schedule, "hot_water_time_prog_{0}".format(i2d[i])) for i in range(7)],
    M(0x093d0dfd, FB, f.BurnerPhase,"burner_current_phase"),
    M(0x093d0e00, FB, f.Float100,   "fan_modulation_pct"),
    M(0x093d0e16, FB, f.Float100,   "burner_ionisation_current"), # uA
    M(0x093d0e69, FB, f.Int16,      "fan_rpm"),
    M(0x093d0f62, FB, f.SithermPhase,"sitherm_operating_phase"),
    M(0x053d0f66, FB, f.CStatus,    "burner_state"),
    M(0x053d0f8e, FB, f.Float10,    "hot_water_flow"), # l/min
    M(0x053d1071, FB, f.Temp,       "primary_temp"), # FIXME
    *HC(0x2d3d1125, FB, f.Temp,         "room{hc}_setpoint"),
    #M(0x053d1771 |00 00 00 27 75| Switch to RoomThermo 2
    M(0x053d1289, FB, f.Enable,     "hc1_continuous_pump_operation"),
    M(0x053d1a7a, FB, f.Int32,      "gas_consumption_heating"),
    M(0x053d1a7b, FB, f.Int32,      "gas_consumption_hot_water"),
    M(0x053d1a7c, FB, f.Int32,      "gas_consumption"),
    M(0x053d1ac1, FB, f.CStatus,    "sitherm_pro_state"),
    M(0x053d1ac2, FB, None,         "sitherm_pro_status_info"), # data[1] is common status value
    M(0x053d2feb, FB, f.Int32,      "hc_op_time"),
    M(0x053d2fec, FB, f.Int32,      "hot_water_op_time"),
    M(0x053d3063, FB, f.Float1000,  "burner_water_pressure"), # bar
    M(0x053d3043, FB, f.SInt16,     "gas_quality"),
]

messages_by_name = {msg.name: msg for msg in messages}
#messages_by_id = {msg.param & 0xffff: msg for msg in messages}
messages_by_id = {msg.param: msg for msg in messages}
