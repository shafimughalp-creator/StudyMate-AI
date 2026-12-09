"""Session-state helpers for the Phase 5 notes workflow."""

from __future__ import annotations

from typing import Any, MutableMapping

from studymate.notes.models import StudyNotes

NOTES_KEY = "sm_notes"
NOTES_STATUS_KEY = "sm_notes_status"
NOTES_ERROR_KEY = "sm_notes_error"
NOTES_PENDING_KEY = "sm_notes_pending"

NOTES_STATUS_IDLE = "idle"
NOTES_STATUS_RUNNING = "running"
NOTES_STATUS_COMPLETE = "complete"
NOTES_STATUS_ERROR = "error"

NOTES_KEYS: tuple[str, ...] = (
    NOTES_KEY,
    NOTES_STATUS_KEY,
    NOTES_ERROR_KEY,
    NOTES_PENDING_KEY,
)


def init_notes_state(state: MutableMapping[str, Any]) -> None:
    state.setdefault(NOTES_KEY, None)
    state.setdefault(NOTES_STATUS_KEY, NOTES_STATUS_IDLE)
    state.setdefault(NOTES_ERROR_KEY, None)
    state.setdefault(NOTES_PENDING_KEY, None)


def clear_notes(state: MutableMapping[str, Any]) -> None:
    for key in NOTES_KEYS:
        state.pop(key, None)
    state[NOTES_STATUS_KEY] = NOTES_STATUS_IDLE


def set_notes(state: MutableMapping[str, Any], notes: StudyNotes) -> None:
    state[NOTES_KEY] = notes
    state[NOTES_ERROR_KEY] = None
    state[NOTES_PENDING_KEY] = None
    state[NOTES_STATUS_KEY] = NOTES_STATUS_COMPLETE


def set_notes_error(state: MutableMapping[str, Any], message: str) -> None:
    state[NOTES_KEY] = None
    state[NOTES_ERROR_KEY] = str(message)
    state[NOTES_PENDING_KEY] = None
    state[NOTES_STATUS_KEY] = NOTES_STATUS_ERROR


def get_notes(state: MutableMapping[str, Any]) -> StudyNotes | None:
    value = state.get(NOTES_KEY)
    return value if isinstance(value, StudyNotes) else None
