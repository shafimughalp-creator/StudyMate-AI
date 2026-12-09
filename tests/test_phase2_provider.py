"""Unit tests for Groq provider HTTP behavior (mocked requests)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from studymate.ai.base import ChatMessage
from studymate.ai.errors import (
    AIAuthenticationError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIResponseError,
)
from studymate.ai.providers.groq_provider import GroqProvider


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


def test_missing_config():
    p = GroqProvider(api_key="", model="openai/gpt-oss-120b")
    assert p.is_configured() is False


def test_generate_success(monkeypatch):
    provider = GroqProvider(api_key="secret", model="openai/gpt-oss-120b")

    def fake_post(url, headers, json, timeout):
        assert url.endswith("/chat/completions")
        assert headers["Authorization"] == "Bearer secret"
        assert json["model"] == "openai/gpt-oss-120b"
        assert json["messages"][0]["role"] == "user"
        return FakeResponse(200, {"id": "x", "model": "openai/gpt-oss-120b", "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "Hello"}}], "usage": {"total_tokens": 5}})

    monkeypatch.setattr("studymate.ai.providers.groq_provider.requests.post", fake_post)
    resp = provider.generate([ChatMessage(role="user", content="Hi")])
    assert resp.text == "Hello"
    assert resp.provider == "groq"


def test_auth_error(monkeypatch):
    provider = GroqProvider(api_key="secret")
    monkeypatch.setattr("studymate.ai.providers.groq_provider.requests.post", lambda *a, **k: FakeResponse(401, {"error": {"message": "bad key"}}))
    with pytest.raises(AIAuthenticationError):
        provider.generate([ChatMessage(role="user", content="Hi")])


def test_rate_limit_error(monkeypatch):
    provider = GroqProvider(api_key="secret")
    monkeypatch.setattr("studymate.ai.providers.groq_provider.requests.post", lambda *a, **k: FakeResponse(429, {"error": {"message": "rate limit"}}))
    with pytest.raises(AIRateLimitError):
        provider.generate([ChatMessage(role="user", content="Hi")])


def test_server_error(monkeypatch):
    provider = GroqProvider(api_key="secret")
    monkeypatch.setattr("studymate.ai.providers.groq_provider.requests.post", lambda *a, **k: FakeResponse(503, {"error": {"message": "unavailable"}}))
    with pytest.raises(AIProviderUnavailableError):
        provider.generate([ChatMessage(role="user", content="Hi")])


def test_empty_response(monkeypatch):
    provider = GroqProvider(api_key="secret")
    monkeypatch.setattr("studymate.ai.providers.groq_provider.requests.post", lambda *a, **k: FakeResponse(200, {"choices": [{"message": {"content": "   "}}]}))
    with pytest.raises(AIResponseError):
        provider.generate([ChatMessage(role="user", content="Hi")])
