"""Session-state tests for the Phase 4 research workflow."""

from __future__ import annotations

from _research_data import run_pipeline
from studymate.research.state import (
    RESEARCH_ERROR_KEY,
    RESEARCH_KEY,
    RESEARCH_STATUS_COMPLETE,
    RESEARCH_STATUS_ERROR,
    clear_research,
    get_research,
    init_research_state,
    set_research,
    set_research_error,
)
from studymate.state.session import SUBJECT_KEY, init_state, reset_workspace


def test_init_research_state_sets_defaults() -> None:
    state: dict = {}
    init_research_state(state)
    assert state[RESEARCH_KEY] is None
    assert state[RESEARCH_ERROR_KEY] is None


def test_set_and_get_research() -> None:
    state: dict = {}
    result = run_pipeline()
    set_research(state, result)
    assert get_research(state) is result
    assert state["sm_research_status"] == RESEARCH_STATUS_COMPLETE


def test_set_research_error_clears_result() -> None:
    state: dict = {}
    set_research(state, run_pipeline())
    set_research_error(state, "Provider unavailable.")
    assert state[RESEARCH_KEY] is None
    assert state[RESEARCH_ERROR_KEY] == "Provider unavailable."
    assert state["sm_research_status"] == RESEARCH_STATUS_ERROR


def test_clear_research_removes_state() -> None:
    state: dict = {}
    set_research(state, run_pipeline())
    clear_research(state)
    assert get_research(state) is None
    assert state.get(RESEARCH_ERROR_KEY) is None


def test_subject_change_clears_research() -> None:
    from studymate.config.subjects import load_subjects

    subjects = load_subjects()
    state = {SUBJECT_KEY: "Data Structures"}
    init_state(state, subjects)
    set_research(state, run_pipeline())
    state[SUBJECT_KEY] = "Civics and Economy"
    init_state(state, subjects)
    assert state.get(RESEARCH_KEY) is None


def test_chat_reset_preserves_research() -> None:
    from studymate.config.subjects import load_subjects

    state = {SUBJECT_KEY: "Data Structures"}
    init_state(state, load_subjects())
    set_research(state, run_pipeline())
    reset_workspace(state)
    assert get_research(state) is not None


def test_get_research_ignores_wrong_types() -> None:
    assert get_research({RESEARCH_KEY: "not a result"}) is None
