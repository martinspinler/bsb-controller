"""
Optional translations. Everything is in English unless the locale is selected in config.
Only the texts for humans are translated, values published over MQTT are always the same.
"""
from . import cs


locales = {
    "cs": cs,
}

_labels: dict[str, str] = {}
_texts: dict[str, str] = {}


def set_locale(name: str | None) -> None:
    global _labels, _texts
    _labels = locales[name].message_text if name else {}
    _texts = locales[name].texts if name else {}


def label(message: str, default: str) -> str:
    """ Description of the message """
    return _labels.get(message, default)


def translate(text: str) -> str:
    return _texts.get(text, text)
