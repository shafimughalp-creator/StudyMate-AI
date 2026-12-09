"""Unit tests for AI service behavior (mocked provider)."""

from __future__ import annotations

from dataclasses import dataclass

from studymate.ai.base import ChatMessage, ProviderResponse
from studymate.ai.service import AIService, _trim_history
from studymate.config.settings import AISettings
from studymate.config.subjects import load_subjects


SUBJECTS = load_subjects()
DS = [s for s in SUBJECTS if s.name == "Data Structures"][0]


@dataclass
class FakeProvider:
    name: str = "fake"
    model: str = "fake-model"
    last_messages: list[ChatMessage] | None = None

    def is_configured(self) -> bool:
        return True

    def generate(self, messages, *, response_format=None, max_completion_tokens=None):
        self.last_messages = list(messages)
        return ProviderResponse(text="A BST is a sorted binary tree.", model=self.model, provider=self.name)


def _settings() -> AISettings:
    return AISettings(
        provider="groq",
        groq_api_key="test-key",
        groq_model="openai/gpt-oss-120b",
        request_timeout_seconds=5,
        max_input_chars=500,
        max_history_messages=4,
        max_context_chars=5000,
        max_completion_tokens=256,
        app_request_limit=10,
    )


def test_build_messages_includes_system_and_history() -> None:
    svc = AIService(provider=FakeProvider(), settings=_settings())
    msgs = svc.build_messages(subject=DS, history=[{"role": "user", "content": "What is a BST?"}, {"role": "assistant", "content": "A tree."}, {"role": "user", "content": "Explain insertion."}])
    assert msgs[0].role == "system"
    assert "Data Structures" in msgs[0].content
    assert msgs[-1].content == "Explain insertion."
    assert [m.role for m in msgs] == ["system", "user", "assistant", "user"]


def test_trim_history_keeps_system_and_recent_messages() -> None:
    msgs = [ChatMessage("system", "sys")] + [ChatMessage("user", f"m{i}") for i in range(10)]
    trimmed = _trim_history(msgs, max_messages=4, max_chars=9999)
    assert trimmed[0].role == "system"
    assert [m.content for m in trimmed[1:]] == ["m6", "m7", "m8", "m9"]


def test_generate_reply_uses_provider() -> None:
    provider = FakeProvider()
    svc = AIService(provider=provider, settings=_settings())
    resp = svc.generate_reply(subject=DS, history=[{"role": "user", "content": "What is a BST?"}])
    assert resp.text == "A BST is a sorted binary tree."
    assert provider.last_messages is not None
    assert provider.last_messages[0].role == "system"
