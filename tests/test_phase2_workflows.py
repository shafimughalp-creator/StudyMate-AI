"""Phase 2 end-to-end workflow tests with a mocked AI service.

These tests exercise the real Streamlit page wiring (callbacks, session state,
subject switching, reset, and error display) while replacing the provider layer
with a deterministic fake. No network access or real credentials are used.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from studymate.ai.base import ProviderResponse
from studymate.ai.errors import (
    AIConfigurationError,
    AINetworkError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIResponseError,
)
from studymate.config.settings import AISettings
from studymate.state.session import (
    ERROR_KEY,
    MESSAGES_KEY,
    STATUS_ERROR,
    STATUS_IDLE,
    STATUS_KEY,
)

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"
FAKE_KEY = "fake-unit-test-key"  # deliberately not a real-key pattern


def _settings(*, key: str = FAKE_KEY) -> AISettings:
    return AISettings(
        provider="groq",
        groq_api_key=key,
        groq_model="openai/gpt-oss-20b",
        request_timeout_seconds=5.0,
        max_input_chars=2000,
        max_history_messages=12,
        max_context_chars=18000,
        max_completion_tokens=1024,
        app_request_limit=40,
    )


class FakeAIService:
    """Minimal stand-in for ``AIService`` used by the UI."""

    calls: list[dict[str, Any]] = []
    error: Exception | None = None

    def __init__(self, provider=None, settings=None) -> None:
        self.settings = settings

    def generate_reply(self, *, subject, history, teaching_plan=None):
        type(self).calls.append(
            {"subject": subject.name, "history": list(history), "teaching_plan": teaching_plan}
        )
        if type(self).error is not None:
            raise type(self).error
        return ProviderResponse(
            text=f"Mock answer about {subject.name}.",
            model="fake-model",
            provider="fake",
            finish_reason="stop",
        )


@pytest.fixture
def fake_ai(monkeypatch):
    FakeAIService.calls = []
    FakeAIService.error = None
    monkeypatch.setattr("studymate.ui.layout.load_ai_settings", lambda: _settings())
    monkeypatch.setattr("studymate.ui.layout.AIService", FakeAIService)
    return FakeAIService


def _run() -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    return at


def _ask(at: AppTest, question: str) -> None:
    at.text_area(key="sm_topic").set_value(question)
    at.button(key="ask_btn").click().run()


def _contents(history) -> list[str]:
    return [str(item.get("content", "")) for item in history]


# ---------------------------------------------------------------------------
# Workflow A - first-time use
# ---------------------------------------------------------------------------


def test_workflow_a_first_question_gets_an_assistant_response(fake_ai) -> None:
    at = _run()
    assert not at.exception

    _ask(at, "What is a variable?")

    assert not at.exception
    messages = at.session_state[MESSAGES_KEY]
    assert messages[0] == {"role": "user", "content": "What is a variable?"}
    assert messages[1]["role"] == "assistant"
    assert "Programming for AI" in messages[1]["content"]
    assert at.session_state["sm_topic"] == ""
    assert at.session_state[ERROR_KEY] is None

    assert len(fake_ai.calls) == 1
    assert fake_ai.calls[0]["subject"] == "Programming for AI"


# ---------------------------------------------------------------------------
# Workflow B - conversation continuity
# ---------------------------------------------------------------------------


def test_workflow_b_follow_up_receives_previous_context(fake_ai) -> None:
    at = _run()
    _ask(at, "What is a Binary Search Tree?")
    _ask(at, "Explain insertion with an example.")

    assert not at.exception
    assert len(fake_ai.calls) == 2

    second_history = fake_ai.calls[1]["history"]
    assert _contents(second_history) == [
        "What is a Binary Search Tree?",
        "Mock answer about Programming for AI.",
        "Explain insertion with an example.",
    ]
    assert len(at.session_state[MESSAGES_KEY]) == 4


# ---------------------------------------------------------------------------
# Workflow C - subject switching
# ---------------------------------------------------------------------------


def test_workflow_c_subject_switch_clears_previous_context(fake_ai) -> None:
    at = _run()
    at.selectbox(key="sm_subject").select("Data Structures").run()
    _ask(at, "What is a stack?")
    assert len(at.session_state[MESSAGES_KEY]) == 2

    at.selectbox(key="sm_subject").select("Civics and Economy").run()
    assert at.session_state[MESSAGES_KEY] == []

    _ask(at, "What is inflation?")

    assert not at.exception
    assert fake_ai.calls[-1]["subject"] == "Civics and Economy"
    assert _contents(fake_ai.calls[-1]["history"]) == ["What is inflation?"]


# ---------------------------------------------------------------------------
# Workflow D - reset
# ---------------------------------------------------------------------------


def test_workflow_d_reset_clears_conversation_and_allows_new_question(fake_ai) -> None:
    at = _run()
    at.selectbox(key="sm_subject").select("Software Engineering").run()
    _ask(at, "What is Agile?")
    _ask(at, "What is Scrum?")
    assert len(at.session_state[MESSAGES_KEY]) == 4

    at.button(key="reset_btn").click().run()

    assert not at.exception
    assert at.session_state[MESSAGES_KEY] == []
    assert at.session_state["sm_subject"] == "Software Engineering"
    assert at.session_state[ERROR_KEY] is None

    _ask(at, "What is a sprint?")
    assert len(at.session_state[MESSAGES_KEY]) == 2
    assert fake_ai.calls[-1]["subject"] == "Software Engineering"


# ---------------------------------------------------------------------------
# Workflow E - validation and safe errors
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "expected_fragment"),
    [
        (AIConfigurationError(), "not configured"),
        (AIRateLimitError(), "quota"),
        (AINetworkError(), "could not reach"),
        (AIProviderUnavailableError(), "temporarily unavailable"),
        (AIResponseError(), "invalid or empty"),
    ],
)
def test_workflow_e_provider_errors_are_safe_and_keep_the_question(
    fake_ai, error, expected_fragment
) -> None:
    fake_ai.error = error
    at = _run()

    _ask(at, "Explain the topic.")

    assert not at.exception
    assert at.session_state[STATUS_KEY] == STATUS_ERROR
    assert at.session_state[ERROR_KEY] is not None
    assert expected_fragment in at.session_state[ERROR_KEY].lower()
    assert [m["role"] for m in at.session_state[MESSAGES_KEY]] == ["user"]


def test_workflow_e_empty_and_whitespace_input_never_call_the_provider(fake_ai) -> None:
    at = _run()

    at.button(key="ask_btn").click().run()
    assert at.session_state[ERROR_KEY] == (
        "Please enter a topic before generating study notes."
    )

    at.text_area(key="sm_topic").set_value("   ")
    at.button(key="ask_btn").click().run()
    assert at.session_state[ERROR_KEY]
    assert fake_ai.calls == []


def test_workflow_e_overlong_input_is_rejected_before_the_provider(fake_ai) -> None:
    at = _run()
    _ask(at, "x" * 2001)

    assert not at.exception
    assert at.session_state[ERROR_KEY] is not None
    assert "keep the topic under 2000 characters" in at.session_state[ERROR_KEY]
    assert fake_ai.calls == []


def test_workflow_e_long_but_valid_input_is_accepted_with_fake_service(fake_ai) -> None:
    """A 2000-character topic is within the configured limit and accepted."""
    at = _run()
    _ask(at, "x" * 2000)

    assert not at.exception
    assert at.session_state[STATUS_KEY] == STATUS_IDLE
    assert len(at.session_state[MESSAGES_KEY]) == 2
    assert len(fake_ai.calls) == 1


def test_workflow_e_missing_key_is_reported_without_a_provider_call(monkeypatch) -> None:
    FakeAIService.calls = []
    monkeypatch.setattr("studymate.ui.layout.load_ai_settings", lambda: _settings(key=""))
    monkeypatch.setattr("studymate.ui.layout.AIService", FakeAIService)
    at = _run()

    _ask(at, "What is a stack?")

    assert not at.exception
    assert "not configured" in at.session_state[ERROR_KEY].lower()
    assert FakeAIService.calls == []
    assert [m["role"] for m in at.session_state[MESSAGES_KEY]] == ["user"]


# ---------------------------------------------------------------------------
# Workflow F - display security
# ---------------------------------------------------------------------------


def test_workflow_f_configured_key_is_never_rendered(fake_ai) -> None:
    at = _run()

    all_html = " ".join(getattr(element, "body", str(element)) for element in at.html)

    assert FAKE_KEY not in all_html
    # Approved UI: the technical provider status label must not be rendered.
    assert "AI configured" not in all_html
    assert "AI not configured" not in all_html
    assert "openai/gpt-oss-20b" not in all_html
    assert "provider-status" not in all_html
    # Approved UI: the prominent privacy warning must not be rendered.
    assert "Privacy note" not in all_html
    assert "Do not share passwords" not in all_html
    assert "demo-note" not in all_html
