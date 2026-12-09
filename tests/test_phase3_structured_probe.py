"""Offline Phase 3 Gate 1 tests - structured-output request construction.

These tests mock the provider HTTP transport and therefore never call Groq and
never touch the network. They verify that the approved strict structured-output
request shape is serialised correctly, that the chat path is unchanged, and that
the service forwards the structured request as designed.

No live API request is made here.
"""

from __future__ import annotations

import json as _json

from studymate.ai.base import ChatMessage, ProviderResponse
from studymate.ai.providers.groq_provider import GroqProvider
from studymate.ai.service import AIService
from studymate.config.settings import AISettings
from studymate.config.subjects import load_subjects


class _FakeResponse:
    def __init__(self, status_code: int = 200, payload: object | None = None) -> None:
        self.status_code = status_code
        self._payload = payload
        self.text = ""

    def json(self) -> object:
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


def _strict_schema() -> dict[str, object]:
    return {
        "type": "object",
        "properties": {
            "scope_status": {
                "type": "string",
                "enum": ["in_scope", "ambiguous", "out_of_scope"],
            },
            "topic_summary": {"type": "string"},
        },
        "required": ["scope_status", "topic_summary"],
        "additionalProperties": False,
    }


def _approved_response_format() -> dict[str, object]:
    """Mirror of the corrected probe wrapper construction (approved shape)."""
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "topic_analysis",
            "strict": True,
            "schema": _strict_schema(),
        },
    }


def _capture_provider_post(monkeypatch) -> dict[str, object]:
    captured: dict[str, object] = {}

    def fake_post(url, headers, json, timeout):  # noqa: A002
        captured["url"] = url
        captured["headers"] = headers
        captured["payload"] = json
        captured["timeout"] = timeout
        return _FakeResponse(
            200,
            {
                "id": "probe-fake",
                "model": "openai/gpt-oss-20b",
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "{}"},
                    }
                ],
                "usage": {"total_tokens": 5, "prompt_tokens": 3, "completion_tokens": 2},
            },
        )

    monkeypatch.setattr("studymate.ai.providers.groq_provider.requests.post", fake_post)
    return captured


def test_structured_provider_payload_uses_approved_response_format_wrapper(monkeypatch) -> None:
    captured = _capture_provider_post(monkeypatch)
    provider = GroqProvider(
        api_key="secret",
        model="openai/gpt-oss-20b",
        response_format=_approved_response_format(),
    )
    response = provider.generate([ChatMessage(role="user", content="Analyze topic")])

    assert captured["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert captured["payload"]["response_format"] == _approved_response_format()
    assert captured["payload"]["response_format"]["type"] == "json_schema"
    assert captured["payload"]["response_format"]["json_schema"]["name"] == "topic_analysis"
    assert captured["payload"]["response_format"]["json_schema"]["strict"] is True
    assert captured["payload"]["response_format"]["json_schema"]["schema"] == _strict_schema()
    assert captured["payload"]["stream"] is False
    assert captured["payload"]["model"] == "openai/gpt-oss-20b"
    assert response.finish_reason == "stop"
    # The API key must never travel in the JSON body.
    assert "secret" not in _json.dumps(captured["payload"])


def test_chat_provider_payload_has_no_response_format_and_preserves_defaults(monkeypatch) -> None:
    captured = _capture_provider_post(monkeypatch)
    provider = GroqProvider(api_key="secret", model="openai/gpt-oss-20b")
    provider.generate([ChatMessage(role="user", content="Hi")])

    assert "response_format" not in captured["payload"]
    assert captured["payload"]["temperature"] == 0.3
    assert captured["payload"]["stream"] is False
    assert captured["payload"]["max_completion_tokens"] == 1024
    assert captured["payload"]["model"] == "openai/gpt-oss-20b"


def test_ai_service_forwards_approved_response_format_to_provider() -> None:
    captured: dict[str, object] = {}

    class FakeProvider:
        name = "fake"
        model = "fake-model"

        def is_configured(self) -> bool:
            return True

        def generate(
            self,
            messages,
            *,
            response_format=None,
            max_completion_tokens=None,
        ):
            captured["response_format"] = response_format
            captured["max_completion_tokens"] = max_completion_tokens
            return ProviderResponse(
                text="{}",
                model=self.model,
                provider=self.name,
                finish_reason="stop",
            )

    settings = AISettings(
        provider="groq",
        groq_api_key="test-key",
        groq_model="openai/gpt-oss-20b",
        request_timeout_seconds=5.0,
        max_input_chars=2000,
        max_history_messages=12,
        max_context_chars=18000,
        max_completion_tokens=1024,
        app_request_limit=40,
    )
    service = AIService(provider=FakeProvider(), settings=settings)
    subject = load_subjects()[0]
    response = service.generate_reply(
        subject=subject,
        history=[{"role": "user", "content": "How does a binary search tree maintain order?"}],
        response_format=_approved_response_format(),
        max_completion_tokens=2200,
        system_prompt="You are StudyMate AI.",
    )

    assert captured["response_format"] == _approved_response_format()
    assert captured["max_completion_tokens"] == 2200
    assert response.finish_reason == "stop"


def test_approved_response_format_schema_is_strict() -> None:
    wrapper = _approved_response_format()
    assert wrapper == {
        "type": "json_schema",
        "json_schema": {
            "name": "topic_analysis",
            "strict": True,
            "schema": _strict_schema(),
        },
    }
    schema = wrapper["json_schema"]["schema"]
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert set(schema["properties"]) == set(schema["required"])
