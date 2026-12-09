"""Session-state tests for the Phase 5 notes workflow."""

from __future__ import annotations

from _notes_data import valid_notes
from studymate.config.subjects import load_subjects
from studymate.notes.state import (
    NOTES_ERROR_KEY,
    NOTES_KEY,
    NOTES_STATUS_COMPLETE,
    NOTES_STATUS_ERROR,
    clear_notes,
    get_notes,
    init_notes_state,
    set_notes,
    set_notes_error,
)
from studymate.state.session import SUBJECT_KEY, init_state, reset_workspace


def test_init_notes_state_sets_defaults() -> None:
    state: dict = {}
    init_notes_state(state)
    assert state[NOTES_KEY] is None
    assert state[NOTES_ERROR_KEY] is None


def test_set_and_get_notes() -> None:
    state: dict = {}
    notes = valid_notes()
    set_notes(state, notes)
    assert get_notes(state) is notes
    assert state["sm_notes_status"] == NOTES_STATUS_COMPLETE


def test_set_notes_error_clears_result() -> None:
    state: dict = {}
    set_notes(state, valid_notes())
    set_notes_error(state, "Generation failed safely.")
    assert state[NOTES_KEY] is None
    assert state[NOTES_ERROR_KEY] == "Generation failed safely."
    assert state["sm_notes_status"] == NOTES_STATUS_ERROR


def test_clear_notes_removes_state() -> None:
    state: dict = {}
    set_notes(state, valid_notes())
    clear_notes(state)
    assert get_notes(state) is None


def test_subject_change_clears_notes() -> None:
    subjects = load_subjects()
    state = {SUBJECT_KEY: "Data Structures"}
    init_state(state, subjects)
    set_notes(state, valid_notes())
    state[SUBJECT_KEY] = "Civics and Economy"
    init_state(state, subjects)
    assert state.get(NOTES_KEY) is None


def test_chat_reset_preserves_notes() -> None:
    state = {SUBJECT_KEY: "Data Structures"}
    init_state(state, load_subjects())
    set_notes(state, valid_notes())
    reset_workspace(state)
    assert get_notes(state) is not None


def test_get_notes_ignores_wrong_types() -> None:
    assert get_notes({NOTES_KEY: {"not": "notes"}}) is None
