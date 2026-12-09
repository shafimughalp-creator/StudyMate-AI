"""Session-state helpers for the topic analysis workflow.

The functions accept any mutable mapping so they can be unit-tested without
Streamlit. In the app, ``st.session_state`` is passed in.
"""

from __future__ import annotations

from typing import Any, MutableMapping

from studymate.analysis.models import TopicAnalysis

ANALYSIS_KEY = "sm_analysis"
ANALYSIS_STATUS_KEY = "sm_analysis_status"
ANALYSIS_ERROR_KEY = "sm_analysis_error"
ANALYSIS_TOPIC_KEY = "sm_analysis_topic"
ANALYSIS_CLARIFICATION_KEY = "sm_analysis_clarification"
ANALYSIS_PENDING_KEY = "sm_analysis_pending"

ANALYSIS_STATUS_IDLE = "idle"
ANALYSIS_STATUS_RUNNING = "running"
ANALYSIS_STATUS_NEEDS_CLARIFICATION = "needs_clarification"
ANALYSIS_STATUS_COMPLETE = "complete"
ANALYSIS_STATUS_ERROR = "error"

ANALYSIS_KEYS: tuple[str, ...] = (
    ANALYSIS_KEY,
    ANALYSIS_STATUS_KEY,
    ANALYSIS_ERROR_KEY,
    ANALYSIS_TOPIC_KEY,
    ANALYSIS_CLARIFICATION_KEY,
    ANALYSIS_PENDING_KEY,
)


def clear_analysis(state: MutableMapping[str, Any]) -> None:
    """Remove every analysis key (chat history is untouched)."""
    for key in ANALYSIS_KEYS:
        state.pop(key, None)
    state[ANALYSIS_STATUS_KEY] = ANALYSIS_STATUS_IDLE


def init_analysis_state(state: MutableMapping[str, Any]) -> None:
    """Ensure the analysis keys exist without disturbing an existing analysis."""
    state.setdefault(ANALYSIS_KEY, None)
    state.setdefault(ANALYSIS_STATUS_KEY, ANALYSIS_STATUS_IDLE)
    state.setdefault(ANALYSIS_ERROR_KEY, None)
    state.setdefault(ANALYSIS_TOPIC_KEY, "")
    state.setdefault(ANALYSIS_CLARIFICATION_KEY, None)
    state.setdefault(ANALYSIS_PENDING_KEY, None)


def set_analysis(state: MutableMapping[str, Any], analysis: TopicAnalysis, *, topic: str) -> None:
    """Store a validated analysis and derive its workflow status."""
    state[ANALYSIS_KEY] = analysis
    state[ANALYSIS_TOPIC_KEY] = topic
    state[ANALYSIS_ERROR_KEY] = None
    state[ANALYSIS_PENDING_KEY] = None
    state[ANALYSIS_STATUS_KEY] = (
        ANALYSIS_STATUS_NEEDS_CLARIFICATION if analysis.is_ambiguous else ANALYSIS_STATUS_COMPLETE
    )


def set_analysis_error(state: MutableMapping[str, Any], message: str) -> None:
    """Record a safe analysis failure."""
    state[ANALYSIS_KEY] = None
    state[ANALYSIS_ERROR_KEY] = str(message)
    state[ANALYSIS_PENDING_KEY] = None
    state[ANALYSIS_STATUS_KEY] = ANALYSIS_STATUS_ERROR


def get_analysis(state: MutableMapping[str, Any]) -> TopicAnalysis | None:
    value = state.get(ANALYSIS_KEY)
    return value if isinstance(value, TopicAnalysis) else None


def needs_clarification(state: MutableMapping[str, Any]) -> bool:
    return state.get(ANALYSIS_STATUS_KEY) == ANALYSIS_STATUS_NEEDS_CLARIFICATION
