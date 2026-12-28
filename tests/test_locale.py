import pytest

from bsbcontroller import derived, locale
from bsbcontroller.locale.cs import message_text, texts
from bsbcontroller.messages import messages_by_name
from bsbcontroller.telegram.fields import Error


def test_all_messages_have_label() -> None:
    assert set(message_text) == {*messages_by_name, *derived.names}


def test_labels_are_unique() -> None:
    assert len(set(message_text.values())) == len(message_text)


def test_all_errors_are_translated() -> None:
    assert {*Error.texts.values(), *Error.maintenance_texts.values(), "Unknown error"} == set(texts)


def test_english_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    error = Error(105, 5)
    assert str(error) == "105/5: Low water pressure"
    try:
        locale.set_locale("cs")
        assert str(error) == "105/5: Nízký tlak vody"
    finally:
        locale.set_locale(None)
    assert str(error) == "105/5: Low water pressure"
