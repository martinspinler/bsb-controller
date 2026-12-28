from unittest.mock import MagicMock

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
