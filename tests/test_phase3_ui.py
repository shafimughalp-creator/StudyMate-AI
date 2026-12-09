"""Phase 3 UI workflow tests (AppTest with a mocked analysis service)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from _phase3_data import valid_ambiguous_payload, valid_in_scope_payload
from studymate.ai.errors import AIRateLimitError
from studymate.analysis.models import TopicAnalysis
from studymate.analysis.state import (
    ANALYSIS_ERROR_KEY,
    ANALYSIS_KEY,
    ANALYSIS_STATUS_KEY,
    ANALYSIS_STATUS_NEEDS_CLARIFICATION,
)
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.settings import AISettings
from studymate.config.subjects import get_subject_by_name, load_subjects

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"
SUBJECTS = load_subjects()
DS = get_subject_by_name("Data Structures", SUBJECTS)
PFA = get_subject_by_name("Programming for AI", SUBJECTS)
assert DS is not None and PFA is not None


def _settings() -> AISettings:
    return AISettings(
        provider="groq",
        groq_api_key="fake-unit-test-key",
        groq_model="openai/gpt-oss-20b",
        request_timeout_seconds=5.0,
        max_input_chars=2000,
        max_history_messages=12,
        max_context_chars=18000,
        max_completion_tokens=1024,
        app_request_limit=40,
    )


def _in_scope(topic: str = "BST ordering", *, summary: str | None = None, subject=DS) -> TopicAnalysis:
    payload = valid_in_scope_payload(subject=subject.name, topic=topic)
    if summary is not None:
        payload["topic_summary"] = summary
    return validate_topic_analysis(payload, subject=subject, original_topic=topic)


def _ambiguous(topic: str = "ML") -> TopicAnalysis:
    return validate_topic_analysis(valid_ambiguous_payload(), subject=PFA, original_topic=topic)


class FakeTopicAnalysisService:
    calls: list[dict[str, Any]] = []
    queue: list[Any] = []

    def __init__(self, ai_service=None, settings=None) -> None:
        self.ai_service = ai_service

    def analyze(self, subject, topic, *, clarification=None):
        type(self).calls.append(
            {"subject": subject.name, "topic": topic, "clarification": clarification}
        )
        result = type(self).queue.pop(0) if type(self).queue else _in_scope(str(topic))
        if isinstance(result, Exception):
            raise result
        return result


@pytest.fixture
def fake_analysis(monkeypatch):
    FakeTopicAnalysisService.calls = []
    FakeTopicAnalysisService.queue = []
    monkeypatch.setattr("studymate.ui.layout.load_ai_settings", lambda: _settings())
    monkeypatch.setattr(
        "studymate.ui.analysis_section.TopicAnalysisService", FakeTopicAnalysisService
    )
    return FakeTopicAnalysisService


def _run() -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    return at


def _html(at: AppTest) -> str:
    return " ".join(getattr(element, "body", str(element)) for element in at.html)


def _analyze(at: AppTest, topic: str) -> None:
    at.text_area(key="sm_topic").set_value(topic)
    at.button(key="analyze_btn").click().run()


def test_empty_topic_shows_analysis_validation_without_provider_call(fake_analysis) -> None:
    at = _run()
    at.button(key="analyze_btn").click().run()
    assert not at.exception
    assert "Please enter a topic before analysing it." in str(at.session_state[ANALYSIS_ERROR_KEY])
    assert fake_analysis.calls == []


def test_valid_topic_renders_the_blueprint(fake_analysis) -> None:
    at = _run()
    at.selectbox(key="sm_subject").select("Data Structures").run()
    _analyze(at, "BST ordering")
    assert not at.exception
    assert at.session_state[ANALYSIS_KEY] is not None
    html = _html(at)
    assert "Topic analysis" in html
    assert "Binary search tree ordering invariants" in html
    assert "Learning objectives" in html
    assert len(fake_analysis.calls) == 1


def test_ambiguous_topic_renders_clarification_not_a_blueprint(fake_analysis) -> None:
    fake_analysis.queue = [_ambiguous("Machine learning")]
    at = _run()
    at.selectbox(key="sm_subject").select("Programming for AI").run()
    _analyze(at, "Machine learning")
    assert not at.exception
    assert at.session_state[ANALYSIS_STATUS_KEY] == ANALYSIS_STATUS_NEEDS_CLARIFICATION
    assert at.selectbox(key="sm_clarify_choice") is not None
    html = _html(at)
    assert "Needs clarification" in html
    assert "Learning sequence" not in html


def test_clarification_continues_the_analysis(fake_analysis) -> None:
    fake_analysis.queue = [_ambiguous("Machine learning"), _in_scope(topic="Machine learning")]
    at = _run()
    at.selectbox(key="sm_subject").select("Programming for AI").run()
    _analyze(at, "Machine learning")
    at.text_input(key="sm_clarify_text").set_value("Focus on supervised learning")
    at.button(key="clarify_btn").click().run()
    assert not at.exception
    assert len(fake_analysis.calls) == 2
    assert fake_analysis.calls[1]["clarification"] == "Focus on supervised learning"


def test_clarification_without_text_uses_the_selected_interpretation(fake_analysis) -> None:
    fake_analysis.queue = [_ambiguous("Machine learning"), _in_scope(topic="Machine learning")]
    at = _run()
    at.selectbox(key="sm_subject").select("Programming for AI").run()
    _analyze(at, "Machine learning")
    at.button(key="clarify_btn").click().run()
    assert not at.exception
    assert len(fake_analysis.calls) == 2
    assert fake_analysis.calls[1]["clarification"] == "ML fundamentals (supervised learning)"


def test_clear_analysis_removes_the_blueprint(fake_analysis) -> None:
    at = _run()
    at.selectbox(key="sm_subject").select("Data Structures").run()
    _analyze(at, "BST ordering")
    assert "Topic analysis" in _html(at)
    at.button(key="clear_analysis_btn").click().run()
    assert not at.exception
    assert at.session_state[ANALYSIS_KEY] is None
    assert "Topic analysis" not in _html(at)


def test_subject_switch_clears_the_analysis(fake_analysis) -> None:
    at = _run()
    _analyze(at, "BST ordering")
    assert at.session_state[ANALYSIS_KEY] is not None
    at.selectbox(key="sm_subject").select("Civics and Economy").run()
    assert at.session_state[ANALYSIS_KEY] is None


def test_reset_chat_preserves_the_analysis(fake_analysis) -> None:
    at = _run()
    _analyze(at, "BST ordering")
    at.button(key="reset_btn").click().run()
    assert not at.exception
    assert at.session_state[ANALYSIS_KEY] is not None


def test_provider_error_is_shown_safely(fake_analysis) -> None:
    fake_analysis.queue = [AIRateLimitError()]
    at = _run()
    _analyze(at, "BST ordering")
    assert not at.exception
    html = _html(at)
    assert "free AI quota/rate limit was reached" in html
    assert "Traceback" not in html


def test_model_html_is_escaped(fake_analysis) -> None:
    fake_analysis.queue = [_in_scope(summary='<script>alert("x")</script>')]
    at = _run()
    at.selectbox(key="sm_subject").select("Data Structures").run()
    _analyze(at, "BST ordering")
    html = _html(at)
    assert "<script>alert" not in html
    assert "&lt;script&gt;" in html


def test_six_subjects_remain_available_after_analysis(fake_analysis) -> None:
    at = _run()
    _analyze(at, "BST ordering")
    assert len(at.selectbox(key="sm_subject").options) == 6
    assert at.text_area(key="sm_topic") is not None
    assert at.button(key="ask_btn") is not None


def test_changing_the_topic_hides_stale_analysis(fake_analysis) -> None:
    at = _run()
    at.selectbox(key="sm_subject").select("Data Structures").run()
    _analyze(at, "BST ordering")
    assert "Topic analysis" in _html(at)
    at.text_area(key="sm_topic").set_value("A completely different topic").run()
    assert "Topic analysis" not in _html(at)
    captions = " ".join(str(element.value) for element in at.caption)
    assert "topic field changed" in captions.lower()


# ---------------------------------------------------------------------------
# Clarification option count and DOM cleanup (observations 2 and 3)
# ---------------------------------------------------------------------------


def _ambiguous_three(topic: str = "Machine learning") -> TopicAnalysis:
    payload = valid_ambiguous_payload()
    payload["ambiguity"]["alternative_interpretations"] = ["Alpha", "Beta", "Gamma"]
    return validate_topic_analysis(payload, subject=PFA, original_topic=topic)


def test_clarification_selectbox_exposes_every_interpretation(fake_analysis) -> None:
    fake_analysis.queue = [_ambiguous_three()]
    at = _run()
    at.selectbox(key="sm_subject").select("Programming for AI").run()
    _analyze(at, "Machine learning")
    assert at.selectbox(key="sm_clarify_choice").options == ["Alpha", "Beta", "Gamma"]


def test_each_clarification_choice_can_be_selected(fake_analysis) -> None:
    fake_analysis.queue = [_ambiguous_three()]
    at = _run()
    at.selectbox(key="sm_subject").select("Programming for AI").run()
    _analyze(at, "Machine learning")
    for option in ["Alpha", "Beta", "Gamma"]:
        at.selectbox(key="sm_clarify_choice").select(option).run()
        assert at.session_state["sm_clarify_choice"] == option


def test_custom_clarification_input_remains_available(fake_analysis) -> None:
    fake_analysis.queue = [_ambiguous_three()]
    at = _run()
    at.selectbox(key="sm_subject").select("Programming for AI").run()
    _analyze(at, "Machine learning")
    assert at.text_input(key="sm_clarify_text") is not None


def test_clarification_widgets_disappear_after_the_blueprint(fake_analysis) -> None:
    fake_analysis.queue = [
        _ambiguous("Machine learning"),
        _in_scope(topic="Machine learning", subject=PFA),
    ]
    at = _run()
    at.selectbox(key="sm_subject").select("Programming for AI").run()
    _analyze(at, "Machine learning")
    assert len(at.text_input) == 1
    at.text_input(key="sm_clarify_text").set_value("focus on supervised learning")
    at.button(key="clarify_btn").click().run()
    assert not at.exception
    assert len(at.text_input) == 0
    assert not any(button.key == "clarify_btn" for button in at.button)
    assert "Learning sequence" in _html(at)


def test_error_does_not_leave_the_analysis_controls_stuck(fake_analysis) -> None:
    fake_analysis.queue = [AIRateLimitError(), _in_scope(topic="BST ordering")]
    at = _run()
    at.selectbox(key="sm_subject").select("Data Structures").run()
    _analyze(at, "BST ordering")
    assert "quota/rate limit" in _html(at)
    _analyze(at, "BST ordering")
    assert at.session_state[ANALYSIS_KEY] is not None
    assert "Learning sequence" in _html(at)
