from typing import Any

from bsbcontroller.messages import messages_by_id, messages_by_name
from bsbcontroller.telegram import Command, Telegram


def receive(name: str, payload: str, cmd: Command = Command.ANS) -> Telegram:
    """ Pass the raw payload (including flag byte) through the complete encoding and decoding """
    dst = 0x7F if cmd == Command.INF else Telegram.DEF_SRC
    msg = messages_by_name[name]
    raw = Telegram(msg, bytes.fromhex(payload), cmd, dst, 0, override=False).to_raw()
    return Telegram.from_raw(raw, messages_by_id)


def decode(name: str, payload: str, cmd: Command = Command.ANS) -> Any:
    return receive(name, payload, cmd).value
