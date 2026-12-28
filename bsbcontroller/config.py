from zoneinfo import ZoneInfo

from schema import Schema, And, Or, Optional

from . import derived
from .locale import locales
from .messages import messages_by_name


config_schema = Schema(
    {
        'bsbport': str,
        Optional('timezone'): And(str, lambda name: ZoneInfo(name) is not None),
        Optional('locale'): Or(*locales.keys()),
        Optional('http'): {
            Optional('addr'): str,
            Optional('port'): int,
        },
        Optional('mqtt'): {
            'connection': {
                'addr': str,
                'port': int,
            },
            Optional('allow_set'): [
                *messages_by_name.keys(),
            ],
            Optional('rename'): {
                Or(*messages_by_name.keys(), *derived.names): str,
            }
        },
        'requests': [
            Or(
                *messages_by_name.keys(),
                {Or(*messages_by_name.keys(), only_one=True): int},
            )
        ],
    }
)


def parse_requests(items: list[str | dict[str, int]]) -> dict[str, int | None]:
    """
    Convert list of requests from config to dict: name -> refresh interval (None for one-time read).

    A later item replaces the previous one with the same name.
    """
    requests: dict[str, int | None] = {}
    for item in items:
        for name, interval in (item.items() if isinstance(item, dict) else [(item, None)]):
            requests[name] = interval
    return requests
