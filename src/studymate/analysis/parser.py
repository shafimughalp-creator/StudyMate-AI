"""Strict JSON parsing for untrusted model output.

No markdown stripping, no prose extraction, no repair: anything that is not
exactly one JSON object raises :class:`TopicAnalysisParseError`.
"""

from __future__ import annotations

import json
from typing import Any

from studymate.analysis.errors import TopicAnalysisParseError


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant is not allowed: {value}")


def parse_topic_analysis_json(text: object) -> dict[str, Any]:
    """Parse ``text`` as exactly one JSON object, or raise a safe error."""
    if not isinstance(text, str) or not text.strip():
        raise TopicAnalysisParseError("The model returned an empty analysis.")

    stripped = text.strip()
    if stripped.startswith("```"):
        raise TopicAnalysisParseError("The model wrapped its JSON in a markdown fence.")

    try:
        data = json.loads(stripped, parse_constant=_reject_constant)
    except ValueError as exc:
        raise TopicAnalysisParseError("The model returned malformed JSON.") from exc

    if not isinstance(data, dict):
        raise TopicAnalysisParseError("The model did not return a JSON object.")
    return data
