from collections.abc import Iterator
from unittest.mock import MagicMock
import json
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request

import pytest

from bsbcontroller.http.logger import HttpLogHandler, MyHTTPServer, MyLogger


@pytest.fixture
def url() -> Iterator[str]:
    bsb = MagicMock(loggers=[])
    bsb.get_value.return_value = 42.0
    bsb.set_value.side_effect = ValueError("nonsense")
    server = MyHTTPServer(MyLogger(bsb), ("127.0.0.1", 0), HttpLogHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def get(url: str) -> str:
    with urllib.request.urlopen(url, timeout=5) as r:
        return str(r.read().decode())


def test_pages(url: str) -> None:
    assert json.loads(get(f"{url}/?get=boiler_temp")) == 42.0
    assert "/?get=boiler_temp" in get(f"{url}/list")
    assert set(json.loads(get(f"{url}/"))) == {"all", "inf", "unk", "nol"}


@pytest.mark.parametrize("path, code", [("/favicon.ico", 404), ("/?set=hc2_enabled&val=x", 400)])
def test_errors(url: str, path: str, code: int) -> None:
    with pytest.raises(urllib.error.HTTPError) as e:
        get(url + path)
    assert e.value.code == code


def test_idle_connection_does_not_block_others(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    with socket.create_connection((parsed.hostname, parsed.port)):
        assert json.loads(get(f"{url}/?get=boiler_temp")) == 42.0
