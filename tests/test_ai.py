"""تست‌های موتور هوش مصنوعی (با completer تزریقی — بدون شبکه/کتابخانه)."""

from __future__ import annotations

import pytest

from woochin.core.ai import AIEngine, AIError


def test_library_available_returns_bool():
    assert isinstance(AIEngine.library_available(), bool)


def test_completer_is_used_when_injected():
    engine = AIEngine("key", completer=lambda messages, model: "متن بازنویسی‌شده")
    assert engine.rewrite_description("کفش", "متن قبلی", short=True) == "متن بازنویسی‌شده"


def test_messages_include_system_content_and_context():
    captured: dict = {}

    def completer(messages, model):
        captured["messages"] = messages
        captured["model"] = model
        return "ok"

    engine = AIEngine("key", model="m1", system_prompt="سیستمی", completer=completer)
    engine.complete("دستور", content="محتوا", context="زمینه")

    messages = captured["messages"]
    assert messages[0] == {"role": "system", "content": "سیستمی"}
    user = messages[1]["content"]
    assert "دستور" in user and "محتوا" in user and "زمینه" in user
    assert captured["model"] == "m1"


def test_no_key_and_no_completer_raises():
    with pytest.raises(AIError):
        AIEngine("").complete("هرچیز")
