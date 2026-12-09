"""Streamlit session-state helpers.

The functions accept any mutable mapping so they can be unit-tested without
Streamlit. In the app, ``st.session_state`` is passed in.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, MutableMapping

from studymate.analysis.state import ANALYSIS_KEYS
from studymate.config.subjects import Subject, subject_names
from studymate.notes.state import NOTES_KEYS
from studymate.research.state import RESEARCH_KEYS
from studymate.validation.scope_guard import MAX_TOPIC_LENGTH, validate_study_request

SUBJECT_KEY = "sm_subject"
TOPIC_KEY = "sm_topic"
MESSAGES_KEY = "sm_messages"
PENDING_SUBJECT_KEY = "sm_pending_subject"
ERROR_KEY = "sm_error"
STATUS_KEY = "sm_status"
REQUEST_COUNT_KEY = "sm_request_count"
LAST_SUBJECT_KEY = "sm_last_subject"
# Phase 7 Stage 2: deterministic visual plans keyed by assistant-message index.
VISUALS_KEY = "sm_chat_visuals"

STATUS_IDLE = "idle"
STATUS_INVALID = "invalid"
STATUS_READY = "ready"
STATUS_THINKING = "thinking"
STATUS_ERROR = "error"


@dataclass(frozen=True, slots=True)
class Submission:
    subject: str
    topic: str


def _default_subject(subjects: tuple[Subject, ...] | list[Subject]) -> str:
    names = subject_names(subjects)
    return names[0] if names else ""


def init_state(state: MutableMapping[str, Any], subjects: tuple[Subject, ...] | list[Subject]) -> None:
    """Ensure required session keys exist."""
    default_subject = _default_subject(subjects)
    names = set(subject_names(subjects))

    if SUBJECT_KEY not in state or state.get(SUBJECT_KEY) not in names:
        state[SUBJECT_KEY] = default_subject
    if TOPIC_KEY not in state or not isinstance(state.get(TOPIC_KEY), str):
        state[TOPIC_KEY] = ""
    if MESSAGES_KEY not in state or not isinstance(state.get(MESSAGES_KEY), list):
        state[MESSAGES_KEY] = []
    else:
        # normalize shape
        cleaned: list[dict[str, str]] = []
        for item in state.get(MESSAGES_KEY, []):
            if isinstance(item, dict):
                role = str(item.get("role", "")).strip()
                content = str(item.get("content", ""))
                if role in {"user", "assistant"} and content.strip():
                    cleaned.append({"role": role, "content": content})
        state[MESSAGES_KEY] = cleaned
    if PENDING_SUBJECT_KEY not in state:
        state[PENDING_SUBJECT_KEY] = None
    if ERROR_KEY not in state:
        state[ERROR_KEY] = None
    if STATUS_KEY not in state:
        state[STATUS_KEY] = STATUS_IDLE
    if REQUEST_COUNT_KEY not in state or not isinstance(state.get(REQUEST_COUNT_KEY), int):
        state[REQUEST_COUNT_KEY] = 0
    if LAST_SUBJECT_KEY not in state or state.get(LAST_SUBJECT_KEY) not in names:
        state[LAST_SUBJECT_KEY] = state[SUBJECT_KEY]
    if VISUALS_KEY not in state or not isinstance(state.get(VISUALS_KEY), dict):
        state[VISUALS_KEY] = {}
    else:
        # Drop plans whose assistant message no longer exists.
        message_count = len(state.get(MESSAGES_KEY, []))
        state[VISUALS_KEY] = {
            key: value
            for key, value in state[VISUALS_KEY].items()
            if isinstance(key, int) and 0 <= key < message_count
        }

    # If subject changed, reset conversation to avoid mixing subject contexts.
    if state.get(LAST_SUBJECT_KEY) != state.get(SUBJECT_KEY):
        state[LAST_SUBJECT_KEY] = state[SUBJECT_KEY]
        state[MESSAGES_KEY] = []
        state[TOPIC_KEY] = ""
        state[PENDING_SUBJECT_KEY] = None
        state[ERROR_KEY] = None
        state[STATUS_KEY] = STATUS_IDLE
        state[REQUEST_COUNT_KEY] = 0
        # Phase 7 Stage 2: visuals belong to the cleared conversation.
        state[VISUALS_KEY] = {}
        # Phase 3: a topic analysis belongs to one subject and must not leak
        # into the context of another subject.
        for analysis_key in ANALYSIS_KEYS:
            state.pop(analysis_key, None)
        # Phase 4: research is tied to the blueprint of one subject.
        for research_key in RESEARCH_KEYS:
            state.pop(research_key, None)
        # Phase 5: notes are tied to that research.
        for notes_key in NOTES_KEYS:
            state.pop(notes_key, None)


def clear_stale_error(
    state: MutableMapping[str, Any],
    *,
    max_topic_length: int = MAX_TOPIC_LENGTH,
) -> None:
    """Clear a validation error once the topic is no longer invalid."""
    err = state.get(ERROR_KEY)
    topic = state.get(TOPIC_KEY)
    if not err or not isinstance(topic, str):
        return
    stripped = topic.strip()
    if not stripped:
        return
    if len(stripped) <= max_topic_length:
        # Only clear validation-style errors automatically.
        if state.get(STATUS_KEY) == STATUS_INVALID:
            state[ERROR_KEY] = None
            state[STATUS_KEY] = STATUS_IDLE


def reset_workspace(state: MutableMapping[str, Any]) -> None:
    """Clear conversation/topic/error state but keep the selected subject."""
    state[TOPIC_KEY] = ""
    state[MESSAGES_KEY] = []
    state[PENDING_SUBJECT_KEY] = None
    state[ERROR_KEY] = None
    state[STATUS_KEY] = STATUS_IDLE
    state[REQUEST_COUNT_KEY] = 0
    state[VISUALS_KEY] = {}
    # keep selected subject and last subject


def add_message(state: MutableMapping[str, Any], *, role: str, content: str) -> None:
    if role not in {"user", "assistant"}:
        raise ValueError("role must be user or assistant")
    text = str(content).strip()
    if not text:
        return
    messages = state.get(MESSAGES_KEY)
    if not isinstance(messages, list):
        messages = []
        state[MESSAGES_KEY] = messages
    messages.append({"role": role, "content": text})


def submit_question(
    state: MutableMapping[str, Any],
    subjects: tuple[Subject, ...] | list[Subject],
    *,
    max_topic_length: int = MAX_TOPIC_LENGTH,
    max_requests: int = 40,
) -> ValidationResultLike:
    """Validate the current question for AI submission.

    Does not call the provider. On success it appends the user message and
    clears the topic input.
    """
    from studymate.validation.scope_guard import ValidationResult

    if int(state.get(REQUEST_COUNT_KEY, 0)) >= max_requests:
        state[ERROR_KEY] = (
            f"This session reached the local safety limit of {max_requests} AI requests. "
            "Reset the conversation to continue. This limit is an app safeguard and does not replace "
            "the provider's own free-tier limits."
        )
        state[STATUS_KEY] = STATUS_ERROR
        return ValidationResult(ok=False, message=state[ERROR_KEY], field="limit")

    result = validate_study_request(
        state.get(SUBJECT_KEY),
        state.get(TOPIC_KEY),
        subjects,
        max_length=max_topic_length,
    )
    if not result.ok:
        state[ERROR_KEY] = result.message
        state[STATUS_KEY] = STATUS_INVALID
        return result

    assert result.subject is not None
    assert result.normalized_topic is not None
    add_message(state, role="user", content=result.normalized_topic)
    state[TOPIC_KEY] = ""
    state[ERROR_KEY] = None
    state[STATUS_KEY] = STATUS_READY
    state[REQUEST_COUNT_KEY] = int(state.get(REQUEST_COUNT_KEY, 0)) + 1
    return result


def set_assistant_response(state: MutableMapping[str, Any], content: str) -> None:
    add_message(state, role="assistant", content=content)
    state[ERROR_KEY] = None
    state[STATUS_KEY] = STATUS_IDLE


def set_ai_error(state: MutableMapping[str, Any], message: str) -> None:
    state[ERROR_KEY] = str(message)
    state[STATUS_KEY] = STATUS_ERROR


def get_visual_plans(state: MutableMapping[str, Any]) -> dict[int, Any]:
    """Return the assistant-index -> visual-plan mapping, repairing bad state."""
    plans = state.get(VISUALS_KEY)
    if not isinstance(plans, dict):
        plans = {}
        state[VISUALS_KEY] = plans
    return plans


def set_assistant_visual(state: MutableMapping[str, Any], assistant_index: int, plan: Any) -> None:
    """Attach one visual plan to one assistant message.

    Keying by the assistant-message index makes chat-history replay stable: a
    rerun renders each stored plan once and never duplicates it.
    """
    index = int(assistant_index)
    if index < 0:
        return
    get_visual_plans(state)[index] = plan


def get_assistant_visual(state: MutableMapping[str, Any], assistant_index: int) -> Any:
    return get_visual_plans(state).get(int(assistant_index))


def latest_visual_before(state: MutableMapping[str, Any], message_index: int) -> Any:
    """Return the newest diagram plan attached to a message before ``message_index``."""
    plans = get_visual_plans(state)
    for index in sorted((key for key in plans if isinstance(key, int) and key < message_index), reverse=True):
        plan = plans.get(index)
        if getattr(plan, "has_diagram", False):
            return plan
    return None


def clear_visuals(state: MutableMapping[str, Any]) -> None:
    state[VISUALS_KEY] = {}


# A small alias for readable annotations without importing ValidationResult at module import time.
ValidationResultLike = Any
