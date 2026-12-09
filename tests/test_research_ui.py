"""Phase 4 UI workflow tests (AppTest with mocked services)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from _phase3_data import TOPIC, valid_ambiguous_payload, valid_in_scope_payload
from _research_data import run_pipeline
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.settings import AISettings
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.research.errors import ResearchUnavailableError
from studymate.research.state import RESEARCH_KEY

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


class FakeTopicAnalysisService:
    calls: list[dict[str, Any]] = []
    queue: list[Any] = []

    def __init__(self, ai_service=None, settings=None) -> None:
        pass

    def analyze(self, subject, topic, *, clarification=None):
        type(self).calls.append({"subject": subject.name, "topic": topic})
        result = type(self).queue.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


class FakeResearchService:
    calls: list[str] = []
    result: Any = None
    error: Exception | None = None

    def __init__(self, providers=None, settings=None, clock=None) -> None:
        pass

    def run(self, blueprint):
        type(self).calls.append(blueprint.original_topic)
        if type(self).error is not None:
            raise type(self).error
        return type(self).result


@pytest.fixture
def fake_services(monkeypatch):
    in_scope = validate_topic_analysis(valid_in_scope_payload(), subject=DS, original_topic=TOPIC)
    FakeTopicAnalysisService.calls = []
    FakeTopicAnalysisService.queue = [in_scope]
    FakeResearchService.calls = []
    FakeResearchService.result = run_pipeline()
    FakeResearchService.error = None
    monkeypatch.setattr("studymate.ui.layout.load_ai_settings", lambda: _settings())
    monkeypatch.setattr("studymate.ui.analysis_section.TopicAnalysisService", FakeTopicAnalysisService)
    monkeypatch.setattr("studymate.ui.research_section.ResearchService", FakeResearchService)
    return FakeResearchService


def _run() -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    return at


def _has_button(at: AppTest, key: str) -> bool:
    return any(button.key == key for button in at.button)


def _analyze(at: AppTest, topic: str = TOPIC) -> None:
    at.selectbox(key="sm_subject").select("Data Structures").run()
    at.text_area(key="sm_topic").set_value(topic)
    at.button(key="analyze_btn").click().run()


def _html(at: AppTest) -> str:
    return " ".join(getattr(element, "body", str(element)) for element in at.html)


def test_research_button_requires_an_analysis(fake_services) -> None:
    at = _run()
    assert not _has_button(at, "research_btn")


def test_research_button_appears_after_in_scope_analysis(fake_services) -> None:
    at = _run()
    _analyze(at)
    assert _has_button(at, "research_btn")


def test_no_research_button_for_ambiguous_analysis(fake_services, monkeypatch) -> None:
    ambiguous = validate_topic_analysis(
        valid_ambiguous_payload(), subject=PFA, original_topic="Machine learning"
    )
    FakeTopicAnalysisService.queue = [ambiguous]
    at = _run()
    at.selectbox(key="sm_subject").select("Programming for AI").run()
    at.text_area(key="sm_topic").set_value("Machine learning")
    at.button(key="analyze_btn").click().run()
    assert not _has_button(at, "research_btn")


def test_research_runs_once_and_renders_the_result(fake_services) -> None:
    at = _run()
    _analyze(at)
    at.button(key="research_btn").click().run()
    assert not at.exception
    assert at.session_state[RESEARCH_KEY] is not None
    assert fake_services.calls == [TOPIC]
    assert "Academic research" in _html(at)


def test_clear_research_removes_the_result(fake_services) -> None:
    at = _run()
    _analyze(at)
    at.button(key="research_btn").click().run()
    at.button(key="clear_research_btn").click().run()
    assert at.session_state[RESEARCH_KEY] is None
    assert "Academic research" not in _html(at)


def test_research_error_is_shown_safely(fake_services) -> None:
    fake_services.error = ResearchUnavailableError()
    at = _run()
    _analyze(at)
    at.button(key="research_btn").click().run()
    assert not at.exception
    html = _html(at)
    assert "No academic source service could be reached" in html
    assert "Traceback" not in html


def test_subject_switch_clears_research(fake_services) -> None:
    at = _run()
    _analyze(at)
    at.button(key="research_btn").click().run()
    assert at.session_state[RESEARCH_KEY] is not None
    at.selectbox(key="sm_subject").select("Civics and Economy").run()
    assert at.session_state[RESEARCH_KEY] is None


def test_existing_chat_controls_remain_after_research(fake_services) -> None:
    at = _run()
    _analyze(at)
    at.button(key="research_btn").click().run()
    assert _has_button(at, "ask_btn")
    assert at.text_area(key="sm_topic") is not None
    assert len(at.selectbox(key="sm_subject").options) == 6


def test_ui_displays_extraction_quality() -> None:
    from dataclasses import replace

    from _research_data import run_pipeline
    from studymate.ui.research_section import _source_html

    base = run_pipeline().sources[0]
    html_source = replace(
        base, access_level="full_text_reviewed", full_text_format="html", extraction_quality="complete"
    )
    pdf_partial = replace(
        base, access_level="full_text_reviewed", full_text_format="pdf", extraction_quality="partial"
    )
    assert "Full text reviewed (html, complete)" in _source_html(html_source)
    assert "Full text reviewed (pdf, partial)" in _source_html(pdf_partial)
