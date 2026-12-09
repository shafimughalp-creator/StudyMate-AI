"""Provider factory tests."""

from __future__ import annotations

import pytest

from studymate.ai.errors import AIConfigurationError
from studymate.ai.provider_factory import get_ai_provider
from studymate.config.settings import AISettings


def _settings(**overrides):
    base = dict(
        provider="groq",
        groq_api_key="",
        groq_model="openai/gpt-oss-20b",
        request_timeout_seconds=30.0,
        max_input_chars=2000,
        max_history_messages=12,
        max_context_chars=18000,
        max_completion_tokens=1024,
        app_request_limit=40,
    )
    base.update(overrides)
    return AISettings(**base)


def test_factory_requires_key() -> None:
    with pytest.raises(AIConfigurationError):
        get_ai_provider(_settings(groq_api_key=""))


def test_factory_rejects_unknown_provider() -> None:
    with pytest.raises(AIConfigurationError):
        get_ai_provider(_settings(provider="openai", groq_api_key="x"))


def test_factory_returns_groq_provider_when_configured() -> None:
    p = get_ai_provider(_settings(groq_api_key="secret"))
    assert p.name == "groq"
    assert p.model == "openai/gpt-oss-20b"
