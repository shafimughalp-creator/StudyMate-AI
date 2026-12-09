"""Unit tests for Phase 2 session-state logic."""

from __future__ import annotations

from studymate.config.subjects import load_subjects
from studymate.state.session import (
    ERROR_KEY,
    MESSAGES_KEY,
    REQUEST_COUNT_KEY,
    STATUS_ERROR,
    STATUS_IDLE,
    STATUS_INVALID,
    STATUS_READY,
    STATUS_KEY,
    SUBJECT_KEY,
    TOPIC_KEY,
    clear_stale_error,
    init_state,
    reset_workspace,
    set_ai_error,
    set_assistant_response,
    submit_question,
)

SUBJECTS = load_subjects()


def test_init_state_sets_defaults() -> None:
    state = {}
    init_state(state, SUBJECTS)
    assert state[SUBJECT_KEY] == "Programming for AI"
    assert state[TOPIC_KEY] == ""
    assert state[MESSAGES_KEY] == []
    assert state[ERROR_KEY] is None
    assert state[STATUS_KEY] == STATUS_IDLE
    assert state[REQUEST_COUNT_KEY] == 0


def test_submit_question_appends_user_message_and_clears_input() -> None:
    state = {SUBJECT_KEY: "Data Structures", TOPIC_KEY: "  What is a BST?  "}
    init_state(state, SUBJECTS)
    result = submit_question(state, SUBJECTS)
    assert result.ok is True
    assert state[MESSAGES_KEY] == [{"role": "user", "content": "What is a BST?"}]
    assert state[TOPIC_KEY] == ""
    assert state[STATUS_KEY] == STATUS_READY
    assert state[REQUEST_COUNT_KEY] == 1


def test_submit_invalid_question_sets_error() -> None:
    state = {SUBJECT_KEY: "Data Structures", TOPIC_KEY: "   "}
    init_state(state, SUBJECTS)
    result = submit_question(state, SUBJECTS)
    assert result.ok is False
    assert state[MESSAGES_KEY] == []
    assert state[ERROR_KEY]
    assert state[STATUS_KEY] == STATUS_INVALID


def test_reset_preserves_subject_and_clears_conversation() -> None:
    state = {SUBJECT_KEY: "Civics and Economy", TOPIC_KEY: "Inflation"}
    init_state(state, SUBJECTS)
    submit_question(state, SUBJECTS)
    set_assistant_response(state, "Answer")
    reset_workspace(state)
    assert state[SUBJECT_KEY] == "Civics and Economy"
    assert state[TOPIC_KEY] == ""
    assert state[MESSAGES_KEY] == []
    assert state[ERROR_KEY] is None
    assert state[STATUS_KEY] == STATUS_IDLE
    assert state[REQUEST_COUNT_KEY] == 0


def test_follow_up_context_preserved_in_messages() -> None:
    state = {SUBJECT_KEY: "Data Structures", TOPIC_KEY: "What is a Binary Search Tree?"}
    init_state(state, SUBJECTS)
    submit_question(state, SUBJECTS)
    set_assistant_response(state, "A BST is ...")
    state[TOPIC_KEY] = "Explain insertion with an example."
    submit_question(state, SUBJECTS)
    assert state[MESSAGES_KEY][0]["content"] == "What is a Binary Search Tree?"
    assert state[MESSAGES_KEY][1]["role"] == "assistant"
    assert state[MESSAGES_KEY][2]["content"] == "Explain insertion with an example."


def test_clear_stale_validation_error() -> None:
    state = {SUBJECT_KEY: "Data Structures", TOPIC_KEY: "Stacks", ERROR_KEY: "old", STATUS_KEY: STATUS_INVALID}
    init_state(state, SUBJECTS)
    clear_stale_error(state)
    assert state[ERROR_KEY] is None
    assert state[STATUS_KEY] == STATUS_IDLE


def test_clear_stale_error_respects_configured_limit() -> None:
    long_topic = "x" * 300
    state = {SUBJECT_KEY: "Data Structures", TOPIC_KEY: long_topic, ERROR_KEY: "old", STATUS_KEY: STATUS_INVALID}
    init_state(state, SUBJECTS)

    clear_stale_error(state)
    assert state[ERROR_KEY] == "old"

    clear_stale_error(state, max_topic_length=2000)
    assert state[ERROR_KEY] is None
    assert state[STATUS_KEY] == STATUS_IDLE


def test_local_request_limit_blocks() -> None:
    state = {SUBJECT_KEY: "Data Structures", TOPIC_KEY: "BST"}
    init_state(state, SUBJECTS)
    result = submit_question(state, SUBJECTS, max_requests=0)
    assert result.ok is False
    assert state[STATUS_KEY] == STATUS_ERROR


def test_independent_sessions_do_not_share_state() -> None:
    a = {}
    b = {}
    init_state(a, SUBJECTS)
    init_state(b, SUBJECTS)
    a[SUBJECT_KEY] = "Data Structures"
    a[TOPIC_KEY] = "Graphs"
    submit_question(a, SUBJECTS)
    assert b[MESSAGES_KEY] == []
    assert b[SUBJECT_KEY] == "Programming for AI"


def test_subject_change_resets_conversation_context() -> None:
    state = {SUBJECT_KEY: "Data Structures", TOPIC_KEY: "BST"}
    init_state(state, SUBJECTS)
    submit_question(state, SUBJECTS)
    set_assistant_response(state, "Answer")
    state[SUBJECT_KEY] = "Civics and Economy"
    init_state(state, SUBJECTS)
    assert state[MESSAGES_KEY] == []
    assert state[TOPIC_KEY] == ""
    assert state[STATUS_KEY] == STATUS_IDLE
