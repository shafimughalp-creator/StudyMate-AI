"""Streamlit AppTest checks for the Phase 2 application shell."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"


def _run() -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    return at


def test_app_loads_and_has_six_subjects() -> None:
    at = _run()
    assert not at.exception
    select = at.selectbox(key="sm_subject")
    assert select.options == [
        "Programming for AI",
        "Software Engineering",
        "Computer Assembly",
        "Professional Practices",
        "Civics and Economy",
        "Data Structures",
    ]


def test_empty_question_shows_validation() -> None:
    at = _run()
    at.button(key="ask_btn").click().run()
    assert not at.exception
    assert at.session_state["sm_error"] == "Please enter a topic before generating study notes."
    assert at.session_state["sm_messages"] == []


def test_reset_clears_conversation_but_keeps_subject(monkeypatch) -> None:
    at = _run()
    at.selectbox(key="sm_subject").select("Software Engineering").run()
    at.session_state["sm_messages"] = [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"}]
    at.session_state["sm_topic"] = "Agile"
    at.run()
    at.button(key="reset_btn").click().run()
    assert not at.exception
    assert at.session_state["sm_subject"] == "Software Engineering"
    assert at.session_state["sm_topic"] == ""
    assert at.session_state["sm_messages"] == []
    assert at.session_state["sm_error"] is None


def test_no_static_demo_result_rendered() -> None:
    at = _run()
    all_html = " ".join(getattr(e, "body", str(e)) for e in at.html)
    assert "Static demonstration content" not in all_html
    assert "DEMONSTRATION ONLY" not in all_html
    assert "Sample preview" not in all_html


def test_footer_copyright_symbol_is_rendered_correctly() -> None:
    at = _run()
    all_html = " ".join(getattr(e, "body", str(e)) for e in at.html)
    assert "© 2026 StudyMate AI" in all_html
    assert "c 2026 StudyMate AI" not in all_html


def test_valid_question_does_not_raise_widget_state_exception() -> None:
    at = _run()
    at.text_area(key="sm_topic").set_value("In one sentence, what is a stack?")
    at.button(key="ask_btn").click().run()
    assert not at.exception
    assert at.session_state["sm_messages"] == [
        {"role": "user", "content": "In one sentence, what is a stack?"}
    ]
    assert at.session_state["sm_topic"] == ""
    assert "not configured" in at.session_state["sm_error"].lower()
