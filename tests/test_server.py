from typing import Any
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo
import datetime
import sys

import pytest

from bsbcontroller import server
from bsbcontroller.utils.ntp import is_clock_synchronized


def test_exit_without_mqtt(monkeypatch: pytest.MonkeyPatch) -> None:
    bsb = MagicMock(loggers=[])
    monkeypatch.setattr(server, "Bsb", lambda port: bsb)
    monkeypatch.setattr(server, "ThreadHttpLogServer", MagicMock())
    monkeypatch.setattr(server.time, "sleep", MagicMock(side_effect=KeyboardInterrupt))

    with pytest.raises(KeyboardInterrupt):
        server.run({"bsbport": "TEST"}, {})
    bsb.stop.assert_called_once()


class FakeDatetime(datetime.datetime):
    utc = datetime.datetime(2026, 12, 28, 8, 49, tzinfo=datetime.UTC)

    @classmethod
    def now(cls, tz: datetime.tzinfo | None = None) -> datetime.datetime: # type: ignore
        return cls.utc.astimezone(tz)


@pytest.mark.parametrize("month, hour", [(12, 9), (7, 10)])
def test_datetime_sync(monkeypatch: pytest.MonkeyPatch, month: int, hour: int) -> None:
    monkeypatch.setattr(FakeDatetime, "utc", FakeDatetime.utc.replace(month=month))
    monkeypatch.setattr(server.datetime, "datetime", FakeDatetime)
    monkeypatch.setattr(server, "is_clock_synchronized", lambda: True)
    bsb = MagicMock()
    assert server.DatetimeSync(bsb, ZoneInfo("Europe/Prague")).sync() == server.DATETIME_SYNC_INTERVAL
    assert bsb.set_value.call_args.args[1].hour == hour


def test_datetime_is_not_set_without_ntp(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    ntp = MagicMock(side_effect=[False, False, OSError("not available"), True])
    monkeypatch.setattr(server, "is_clock_synchronized", ntp)
    bsb = MagicMock()
    sync = server.DatetimeSync(bsb, None)
    for _ in range(3):
        assert sync.sync() == server.DATETIME_RETRY_INTERVAL
    bsb.set_value.assert_not_called()
    assert len(caplog.records) == 2

    assert sync.sync() == server.DATETIME_SYNC_INTERVAL
    bsb.set_value.assert_called_once()


def test_datetime_sync_survives_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server, "is_clock_synchronized", lambda: True)
    bsb = MagicMock()
    bsb.set_value.side_effect = Exception("bus")
    assert server.DatetimeSync(bsb, None).sync() == server.DATETIME_RETRY_INTERVAL


@pytest.mark.skipif(sys.platform != "linux", reason="Linux only")
def test_kernel_clock_state() -> None:
    try:
        assert is_clock_synchronized() in [True, False]
    except OSError:
        pytest.skip("adjtimex is not permitted here")


@pytest.mark.parametrize("config, address", [
    ({}, ("127.0.0.1", 8008)),
    ({"http": {"addr": "0.0.0.0"}}, ("0.0.0.0", 8008)),
    ({"http": {"port": 8080}}, ("127.0.0.1", 8080)),
])
def test_http_address(monkeypatch: pytest.MonkeyPatch, config: dict[str, Any], address: tuple[str, int]) -> None:
    http = MagicMock()
    monkeypatch.setattr("bsbcontroller.http.logger.MyHTTPServer", http)
    monkeypatch.setattr(server, "Bsb", lambda port: MagicMock(loggers=[]))
    monkeypatch.setattr(server, "is_clock_synchronized", lambda: True)
    monkeypatch.setattr(server.time, "sleep", MagicMock(side_effect=KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        server.run({"bsbport": "TEST"} | config, {})
    assert http.call_args.args[1] == address
