from unittest.mock import MagicMock
from zoneinfo import ZoneInfo
import datetime

import pytest

from bsbcontroller import server


def test_exit_without_mqtt(monkeypatch: pytest.MonkeyPatch) -> None:
    bsb = MagicMock(loggers=[])
    monkeypatch.setattr(server, "Bsb", lambda port: bsb)
    monkeypatch.setattr(server, "ThreadHttpLogServer", MagicMock())
    monkeypatch.setattr(server.time, "sleep", MagicMock(side_effect=KeyboardInterrupt))

    with pytest.raises(KeyboardInterrupt):
        server.run({"bsbport": "TEST"}, {})
    bsb.stop.assert_called_once()


def test_sync_datetime(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeDatetime(datetime.datetime):
        utc = datetime.datetime(2026, 12, 28, 8, 49, tzinfo=datetime.UTC)

        @classmethod
        def now(cls, tz: datetime.tzinfo | None = None) -> datetime.datetime: # type: ignore
            return cls.utc.astimezone(tz)

    monkeypatch.setattr(server.datetime, "datetime", FakeDatetime)
    bsb = MagicMock()
    server.sync_datetime(bsb, ZoneInfo("Europe/Prague"))
    assert bsb.set_value.call_args.args[1].hour == 9

    FakeDatetime.utc = datetime.datetime(2026, 7, 1, 8, 49, tzinfo=datetime.UTC)
    server.sync_datetime(bsb, ZoneInfo("Europe/Prague"))
    assert bsb.set_value.call_args.args[1].hour == 10

    bsb.set_value.side_effect = Exception
    server.sync_datetime(bsb, None)
