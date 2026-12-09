"""Session-state tests for the Phase 3 analysis workflow."""

from __future__ import annotations

from _phase3_data import valid_ambiguous_payload, valid_in_scope_payload
from studymate.analysis.state import (
    ANALYSIS_ERROR_KEY,
    ANALYSIS_KEY,
    ANALYSIS_KEYS,
    ANALYSIS_STATUS_COMPLETE,
    ANALYSIS_STATUS_ERROR,
    ANALYSIS_STATUS_IDLE,
    ANALYSIS_STATUS_KEY,
    ANALYSIS_STATUS_NEEDS_CLARIFICATION,
    clear_analysis,
    get_analysis,
    init_analysis_state,
    needs_clarification,
    set_analysis,
    set_analysis_error,
)
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.state.session import SUBJECT_KEY, init_state, reset_workspace

SUBJECTS = load_subjects()
DS = get_subject_by_name("Data Structures", SUBJECTS)
assert DS is not None
PFA = get_subject_by_name("Programming for AI", SUBJECTS)
assert PFA is not None


def _in_scope():
    return validate_topic_analysis(
        valid_in_scope_payload(), subject=DS, original_topic="BST ordering"
    )


def _ambiguous():
    return validate_topic_analysis(
        valid_ambiguous_payload(), subject=PFA, original_topic="Machine learning"
    )


def test_init_analysis_state_sets_defaults() -> None:
    state: dict = {}
    init_analysis_state(state)
    assert state[ANALYSIS_KEY] is None
    assert state[ANALYSIS_STATUS_KEY] == "idle"
    assert state[ANALYSIS_ERROR_KEY] is None


def test_set_analysis_marks_complete_for_in_scope() -> None:
    state: dict = {}
    analysis = _in_scope()
    set_analysis(state, analysis, topic="BST ordering")
    assert get_analysis(state) is analysis
    assert state[ANALYSIS_STATUS_KEY] == ANALYSIS_STATUS_COMPLETE
    assert needs_clarification(state) is False


def test_set_analysis_marks_needs_clarification_for_ambiguous() -> None:
    state: dict = {}
    set_analysis(state, _ambiguous(), topic="Machine learning")
    assert state[ANALYSIS_STATUS_KEY] == ANALYSIS_STATUS_NEEDS_CLARIFICATION
    assert needs_clarification(state) is True


def test_set_analysis_error_clears_analysis() -> None:
    state: dict = {}
    set_analysis(state, _in_scope(), topic="BST ordering")
    set_analysis_error(state, "Provider failed safely.")
    assert state[ANALYSIS_KEY] is None
    assert state[ANALYSIS_ERROR_KEY] == "Provider failed safely."
    assert state[ANALYSIS_STATUS_KEY] == ANALYSIS_STATUS_ERROR


def test_clear_analysis_removes_all_analysis_keys() -> None:
    state: dict = {}
    set_analysis(state, _in_scope(), topic="BST ordering")
    clear_analysis(state)
    assert state.get(ANALYSIS_KEY) is None
    assert state.get(ANALYSIS_ERROR_KEY) is None
    assert state.get(ANALYSIS_STATUS_KEY) == ANALYSIS_STATUS_IDLE
    for key in ANALYSIS_KEYS:
        if key != ANALYSIS_STATUS_KEY:
            assert key not in state or state[key] is None


def test_subject_change_clears_analysis() -> None:
    state = {SUBJECT_KEY: "Data Structures"}
    init_state(state, SUBJECTS)
    set_analysis(state, _in_scope(), topic="BST ordering")
    state[SUBJECT_KEY] = "Civics and Economy"
    init_state(state, SUBJECTS)
    assert state.get(ANALYSIS_KEY) is None
    assert state.get(ANALYSIS_STATUS_KEY) is None


def test_reset_chat_preserves_analysis() -> None:
    state = {SUBJECT_KEY: "Data Structures"}
    init_state(state, SUBJECTS)
    set_analysis(state, _in_scope(), topic="BST ordering")
    reset_workspace(state)
    assert get_analysis(state) is not None


def test_get_analysis_ignores_wrong_types() -> None:
    state = {ANALYSIS_KEY: {"not": "a model"}}
    assert get_analysis(state) is None
