"""Phase 5 UI workflow tests (AppTest with mocked services)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from _notes_data import settings, valid_notes
from _phase3_data import TOPIC, valid_in_scope_payload
from _research_data import run_pipeline
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.notes.errors import NotesGenerationError
from studymate.notes.state import NOTES_KEY

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"
SUBJECTS = load_subjects()
DS = get_subject_by_name("Data Structures", SUBJECTS)
assert DS is not None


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


class FakeNotesService:
    calls: list[dict[str, Any]] = []
    result: Any = None
    error: Exception | None = None

    def __init__(self, ai_service=None, settings=None, clock=None, progress=None) -> None:
        self.progress = progress

    def run(self, blueprint, research):
        type(self).calls.append({"subject": blueprint.subject, "topic": blueprint.original_topic})
        if type(self).error is not None:
            raise type(self).error
        if self.progress is not None:
            self.progress(1, 1, "done")
        return type(self).result


@pytest.fixture
def fake_stacks(monkeypatch):
    in_scope = validate_topic_analysis(valid_in_scope_payload(), subject=DS, original_topic=TOPIC)
    FakeTopicAnalysisService.calls = []
    FakeTopicAnalysisService.queue = [in_scope]
    FakeResearchService.calls = []
    FakeResearchService.result = run_pipeline()
    FakeResearchService.error = None
    FakeNotesService.calls = []
    FakeNotesService.result = valid_notes()
    FakeNotesService.error = None
    monkeypatch.setattr("studymate.ui.layout.load_ai_settings", lambda: settings())
    monkeypatch.setattr("studymate.ui.analysis_section.TopicAnalysisService", FakeTopicAnalysisService)
    monkeypatch.setattr("studymate.ui.research_section.ResearchService", FakeResearchService)
    monkeypatch.setattr("studymate.ui.notes_section.NotesService", FakeNotesService)
    return FakeNotesService


def _run() -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    return at


def _has_button(at: AppTest, key: str) -> bool:
    return any(button.key == key for button in at.button)


def _html(at: AppTest) -> str:
    return " ".join(getattr(element, "body", str(element)) for element in at.html)


def _analyze(at: AppTest) -> None:
    at.selectbox(key="sm_subject").select("Data Structures").run()
    at.text_area(key="sm_topic").set_value(TOPIC)
    at.button(key="analyze_btn").click().run()


def _prepare(at: AppTest) -> None:
    _analyze(at)
    at.button(key="research_btn").click().run()


def test_notes_button_requires_research(fake_stacks) -> None:
    at = _run()
    _analyze(at)
    assert not _has_button(at, "notes_btn")


def test_notes_button_appears_after_research(fake_stacks) -> None:
    at = _run()
    _prepare(at)
    assert _has_button(at, "notes_btn")
    assert _has_button(at, "clear_notes_btn")


def test_generate_renders_notes_with_disclosure(fake_stacks) -> None:
    at = _run()
    _prepare(at)
    at.button(key="notes_btn").click().run()
    assert not at.exception
    assert at.session_state[NOTES_KEY] is not None
    html = _html(at)
    assert "Study notes" in html
    assert "kept only in this browser session" in html
    assert "FAQs" in html
    assert "Viva questions" in html
    assert len(fake_stacks.calls) == 1


def test_clear_notes_removes_the_card(fake_stacks) -> None:
    at = _run()
    _prepare(at)
    at.button(key="notes_btn").click().run()
    at.button(key="clear_notes_btn").click().run()
    assert at.session_state[NOTES_KEY] is None
    assert "Study notes" not in _html(at)


def test_generation_error_is_shown_safely(fake_stacks) -> None:
    fake_stacks.error = NotesGenerationError()
    at = _run()
    _prepare(at)
    at.button(key="notes_btn").click().run()
    assert not at.exception
    html = _html(at)
    assert "could not be generated completely" in html
    assert "Traceback" not in html


def test_subject_switch_clears_notes(fake_stacks) -> None:
    at = _run()
    _prepare(at)
    at.button(key="notes_btn").click().run()
    assert at.session_state[NOTES_KEY] is not None
    at.selectbox(key="sm_subject").select("Civics and Economy").run()
    assert at.session_state[NOTES_KEY] is None


def test_chat_reset_preserves_notes(fake_stacks) -> None:
    at = _run()
    _prepare(at)
    at.button(key="notes_btn").click().run()
    at.button(key="reset_btn").click().run()
    assert at.session_state[NOTES_KEY] is not None


def test_mismatched_notes_are_never_rendered(fake_stacks) -> None:
    fake_stacks.result = replace(valid_notes(), topic="A different topic")
    at = _run()
    _prepare(at)
    at.button(key="notes_btn").click().run()
    assert "Study notes" not in _html(at)


def test_chat_controls_remain_after_notes(fake_stacks) -> None:
    at = _run()
    _prepare(at)
    at.button(key="notes_btn").click().run()
    assert _has_button(at, "ask_btn")
    assert len(at.selectbox(key="sm_subject").options) == 6


def test_provider_error_shows_its_safe_message(fake_stacks) -> None:
    from studymate.ai.errors import AIRequestTooLargeError

    fake_stacks.error = AIRequestTooLargeError()
    at = _run()
    _prepare(at)
    at.button(key="notes_btn").click().run()
    html = _html(at)
    assert "too large for the current free-provider limit" in html
    assert "Something went wrong while generating study notes" not in html
