import argparse
from .locale import set_locale
from .server import run
from .messages import messages_by_name
from .config import config_schema, parse_requests

import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='BSB controller')
    parser.add_argument("-c", "--config", help="Configuration file")

    args = parser.parse_args()

    return args


args = parse_args()

with open(args.config) as f:
    config = yaml.safe_load(f)
config_schema.validate(config)
set_locale(config.get("locale"))

requests = parse_requests(config['requests'])
monitored_messages = {messages_by_name[k]: v for k, v in requests.items()}

run(config, monitored_messages)
