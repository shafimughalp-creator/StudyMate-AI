"""Session-state helpers for the research workflow."""

from __future__ import annotations

from typing import Any, MutableMapping

from studymate.research.models import ResearchResult

RESEARCH_KEY = "sm_research"
RESEARCH_STATUS_KEY = "sm_research_status"
RESEARCH_ERROR_KEY = "sm_research_error"
RESEARCH_PENDING_KEY = "sm_research_pending"

RESEARCH_STATUS_IDLE = "idle"
RESEARCH_STATUS_RUNNING = "running"
RESEARCH_STATUS_COMPLETE = "complete"
RESEARCH_STATUS_ERROR = "error"

RESEARCH_KEYS: tuple[str, ...] = (
    RESEARCH_KEY,
    RESEARCH_STATUS_KEY,
    RESEARCH_ERROR_KEY,
    RESEARCH_PENDING_KEY,
)


def init_research_state(state: MutableMapping[str, Any]) -> None:
    state.setdefault(RESEARCH_KEY, None)
    state.setdefault(RESEARCH_STATUS_KEY, RESEARCH_STATUS_IDLE)
    state.setdefault(RESEARCH_ERROR_KEY, None)
    state.setdefault(RESEARCH_PENDING_KEY, None)


def clear_research(state: MutableMapping[str, Any]) -> None:
    for key in RESEARCH_KEYS:
        state.pop(key, None)
    state[RESEARCH_STATUS_KEY] = RESEARCH_STATUS_IDLE


def set_research(state: MutableMapping[str, Any], result: ResearchResult) -> None:
    state[RESEARCH_KEY] = result
    state[RESEARCH_ERROR_KEY] = None
    state[RESEARCH_PENDING_KEY] = None
    state[RESEARCH_STATUS_KEY] = RESEARCH_STATUS_COMPLETE


def set_research_error(state: MutableMapping[str, Any], message: str) -> None:
    state[RESEARCH_KEY] = None
    state[RESEARCH_ERROR_KEY] = str(message)
    state[RESEARCH_PENDING_KEY] = None
    state[RESEARCH_STATUS_KEY] = RESEARCH_STATUS_ERROR


def get_research(state: MutableMapping[str, Any]) -> ResearchResult | None:
    value = state.get(RESEARCH_KEY)
    return value if isinstance(value, ResearchResult) else None
