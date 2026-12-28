from collections.abc import Callable, Iterator
from typing import Any, Optional
import queue

import pytest

from bsbcontroller.controller import Bsb, BsbError, BsbRefusedError
from bsbcontroller.messages import messages_by_name
from bsbcontroller.telegram import Command, Telegram
from bsbcontroller.utils.testdriver import TestBsbDriver as Driver

from .helpers import receive


class FakeDriver(Driver):
    """ Records sent telegrams, reply() can override the default behavior """
    def __init__(self) -> None:
        super().__init__()
        self.sent: list[Telegram] = []
        self.reply: Optional[Callable[[Telegram], list[Telegram]]] = None

    def send_telegram(self, telegram: Telegram, retries: int = 10) -> bool:
        self.sent.append(telegram)
        if self.reply is None:
            return super().send_telegram(telegram, retries)
        for t in self.reply(telegram):
            self._ooo_queue.put_nowait(t)
        return True


def reply(request: Telegram, cmd: Command, data: bytes = b"", dst: int = Telegram.DEF_SRC) -> Telegram:
    return Telegram(request.msg, data, cmd, dst, 0, override=False)


@pytest.fixture
def bsb() -> Iterator[Bsb]:
    """ The monitor thread isn't started, requests are handled synchronously """
    b = Bsb("TEST")
    b._drv = FakeDriver()
    b.REPLY_TIMEOUT = 0.1 # type: ignore
    b.published = [] # type: ignore
    b.callbacks.append(lambda name, value: b.published.append((name, value))) # type: ignore
    yield b
    b._tpe.shutdown()


def request(bsb: Bsb, name: str, value: Any = None, do_set: bool = True) -> Any:
    q: queue.Queue[Any] = queue.Queue()
    bsb._requests.append((messages_by_name[name], value, do_set, {}, q))
    return q


def published(bsb: Bsb) -> list[tuple[str, Any]]:
    bsb._tpe.submit(lambda: None).result()
    return bsb.published # type: ignore


def test_set(bsb: Bsb) -> None:
    q = request(bsb, "room1_setpoint", 21)
    bsb._handle_requests()
    assert q.get_nowait() == 21
    assert ("room1_setpoint", 21) in published(bsb)


def test_set_invalid_value(bsb: Bsb) -> None:
    q = request(bsb, "hc1_operating_mode", "nonsense")
    bsb._handle_requests()
    assert isinstance(q.get_nowait(), ValueError)
    assert bsb._drv.sent == [] # type: ignore
    assert published(bsb) == []


@pytest.mark.parametrize("cmd, error", [
    (Command.NAK, BsbRefusedError),
    (Command.ERR, BsbRefusedError),
    (None, BsbError),
])
def test_set_not_confirmed(bsb: Bsb, cmd: Command | None, error: type[Exception]) -> None:
    bsb._drv.reply = lambda t: [reply(t, cmd, b"\x07")] if cmd else [] # type: ignore
    q = request(bsb, "room1_setpoint", 21)
    bsb._handle_requests()
    assert isinstance(q.get_nowait(), error)
    assert published(bsb) == []


def test_requests_keep_order(bsb: Bsb) -> None:
    for value in [19, 20, 21, 22]:
        request(bsb, "room1_setpoint", value)
    bsb._handle_requests()
    assert [t.value for t in bsb._drv.sent] == [19, 20, 21, 22] # type: ignore


def test_failed_request_does_not_block_others(bsb: Bsb) -> None:
    request(bsb, "hc1_operating_mode", "nonsense")
    q = request(bsb, "room1_setpoint", 21)
    bsb._handle_requests()
    assert q.get_nowait() == 21


def test_get_ignores_foreign_telegrams(bsb: Bsb) -> None:
    bsb._drv.reply = lambda t: [ # type: ignore
        Telegram(t.msg, cmd=Command.QUR, src=6), # The same question from thermostat...
        reply(t, Command.ANS, bytes([0, 0x05, 0x00]), dst=6), # ...and its answer
        reply(t, Command.ANS, bytes([0, 0x0c, 0x80])),
    ]
    assert bsb._get_value(messages_by_name["boiler_temp"]) == 50.0


def test_onetime_request_is_repeated_after_failure(bsb: Bsb, monkeypatch: pytest.MonkeyPatch) -> None:
    now = [1000.0]
    monkeypatch.setattr("bsbcontroller.controller.time.time", lambda: now[0])
    drv: Any = bsb._drv
    bsb.set_monitored({messages_by_name["hc2_enabled"]: None})

    drv.reply = lambda t: []
    bsb._refresh()
    bsb._refresh()
    assert len(drv.sent) == 1

    drv.reply = None
    now[0] += Bsb.RETRY_INTERVAL
    bsb._refresh()
    assert len(drv.sent) == 2
    assert ("hc2_enabled", True) in published(bsb)

    now[0] += 10 * Bsb.RETRY_INTERVAL
    bsb._refresh()
    assert len(drv.sent) == 2


def test_refused_onetime_request_is_not_repeated(bsb: Bsb, monkeypatch: pytest.MonkeyPatch) -> None:
    now = [1000.0]
    monkeypatch.setattr("bsbcontroller.controller.time.time", lambda: now[0])
    drv: Any = bsb._drv
    drv.reply = lambda t: [reply(t, Command.ERR, b"\x07")]
    bsb.set_monitored({messages_by_name["hot_water_push"]: None})
    bsb._refresh()
    now[0] += 10 * Bsb.RETRY_INTERVAL
    bsb._refresh()
    assert len(drv.sent) == 1


def test_public_api_raises() -> None:
    b = Bsb("TEST")
    b.start()
    try:
        assert b.get_value("hc2_enabled") is True
        with pytest.raises(ValueError):
            b.set_value("hc1_operating_mode", "nonsense")
    finally:
        b.stop()


def test_refused_get_clears_value(bsb: Bsb) -> None:
    """ Boiler refuses to read the setpoint when the circuit is in protection mode """
    bsb._drv.reply = lambda t: [reply(t, Command.ERR, b"\x06")] # type: ignore
    q = request(bsb, "room1_setpoint", do_set=False)
    bsb._handle_requests()
    assert isinstance(q.get_nowait(), BsbRefusedError)
    assert published(bsb) == [("room1_setpoint", None)]


def test_related_values_are_read_after_change(bsb: Bsb, monkeypatch: pytest.MonkeyPatch) -> None:
    now = [1000.0]
    monkeypatch.setattr("bsbcontroller.controller.time.time", lambda: now[0])
    drv: Any = bsb._drv
    drv.reply = lambda t: [reply(t, Command.ANS, bytes(5))]

    def sent_after(delay: float) -> list[str]:
        drv.sent.clear()
        now[0] += delay
        bsb._refresh()
        return [t.name for t in drv.sent]

    bsb.set_monitored({messages_by_name[k]: v for k, v in {
        "boiler_temp": 60, "outer_temp": 600, "burner_start_count": 300,
    }.items()})
    bsb._log(receive("status_burner", "00 00 00 5b", Command.INF))
    assert len(sent_after(0)) == 3

    bsb._log(receive("status_burner", "04 00 00 5b", Command.INF))
    assert sent_after(0) == []
    assert sent_after(Bsb.RELATED_DELAY) == ["boiler_temp", "burner_start_count"]
    assert sent_after(10) == [] # Only once

    bsb._log(receive("status_burner", "04 00 00 5b", Command.INF)) # Periodic broadcast, no change
    assert sent_after(10) == []
    assert sent_after(40) == ["boiler_temp"] # Back to the configured interval
