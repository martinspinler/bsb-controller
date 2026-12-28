import argparse
from . import derived
from .locale import locales, set_locale
from .server import run
from .messages import messages_by_name
from .config import parse_requests

from schema import Schema, Or, Optional
import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='BSB controller')
    parser.add_argument("-c", "--config", help="Configuration file")

    args = parser.parse_args()

    return args


config_schema = Schema(
    {
        'bsbport': str,
        Optional('locale'): Or(*locales.keys()),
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

args = parse_args()

with open(args.config) as f:
    config = yaml.safe_load(f)
config_schema.validate(config)
set_locale(config.get("locale"))

requests = parse_requests(config['requests'])
monitored_messages = {messages_by_name[k]: v for k, v in requests.items()}

run(config, monitored_messages)
