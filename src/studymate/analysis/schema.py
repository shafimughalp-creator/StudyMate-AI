"""Strict JSON Schema for the ``topic_analysis`` structured output.

Groq strict mode requires that every property is listed in ``required`` and
that every object sets ``additionalProperties: false``. Optional content is
therefore represented as arrays that may be empty instead of absent keys.
"""

from __future__ import annotations

from typing import Any, Sequence

from studymate.analysis.models import (
    ACADEMIC_DEPTH_LEVELS,
    SCHEMA_VERSION,
    SCOPE_STATUSES,
)
from studymate.config.subjects import load_subjects, subject_names

RESPONSE_FORMAT_NAME = "topic_analysis"


def _string() -> dict[str, Any]:
    return {"type": "string"}


def _string_enum(values: Sequence[str]) -> dict[str, Any]:
    return {"type": "string", "enum": list(values)}


def _boolean() -> dict[str, Any]:
    return {"type": "boolean"}


def _string_array() -> dict[str, Any]:
    return {"type": "array", "items": {"type": "string"}}


def _strict_object(properties: dict[str, Any], required: Sequence[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(required),
        "additionalProperties": False,
    }


def _array_of(item_schema: dict[str, Any]) -> dict[str, Any]:
    return {"type": "array", "items": item_schema}


TOPIC_ANALYSIS_FIELDS: tuple[str, ...] = (
    "schema_version",
    "subject",
    "original_topic",
    "interpreted_topic",
    "scope_status",
    "scope_notes",
    "topic_summary",
    "academic_scope",
    "learning_objectives",
    "core_concepts",
    "learning_sequence",
    "academic_depth",
    "boundaries",
    "assumptions",
    "ambiguity",
    "subtopics",
    "prerequisites",
    "relevant_examples",
    "recommended_visualisations",
    "technical_content",
    "exam_focus",
)


def build_topic_analysis_schema(
    subject_names_in: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Build the strict JSON Schema for a topic analysis response."""
    names = list(subject_names_in) if subject_names_in is not None else subject_names(load_subjects())

    core_concept = _strict_object(
        {"name": _string(), "description": _string(), "importance": _string()},
        ["name", "description", "importance"],
    )
    subtopic = _strict_object(
        {"title": _string(), "description": _string(), "learning_goal": _string()},
        ["title", "description", "learning_goal"],
    )
    prerequisite = _strict_object(
        {"concept": _string(), "why_needed": _string()},
        ["concept", "why_needed"],
    )
    learning_step = _strict_object(
        {"concept": _string(), "rationale": _string()},
        ["concept", "rationale"],
    )
    academic_depth = _strict_object(
        {
            "level": _string_enum(ACADEMIC_DEPTH_LEVELS),
            "rationale": _string(),
            "exam_focus": _string_array(),
        },
        ["level", "rationale", "exam_focus"],
    )
    learning_example = _strict_object(
        {"kind": _string(), "description": _string()},
        ["kind", "description"],
    )
    technical_content = _strict_object(
        {
            "mathematical": _string_array(),
            "algorithmic": _string_array(),
            "programming": _string_array(),
        },
        ["mathematical", "algorithmic", "programming"],
    )
    ambiguity = _strict_object(
        {
            "is_ambiguous": _boolean(),
            "notes": _string(),
            "alternative_interpretations": _string_array(),
        },
        ["is_ambiguous", "notes", "alternative_interpretations"],
    )

    properties: dict[str, Any] = {
        "schema_version": _string_enum([SCHEMA_VERSION]),
        "subject": _string_enum(names),
        "original_topic": _string(),
        "interpreted_topic": _string(),
        "scope_status": _string_enum(SCOPE_STATUSES),
        "scope_notes": _string(),
        "topic_summary": _string(),
        "academic_scope": _string(),
        "learning_objectives": _string_array(),
        "core_concepts": _array_of(core_concept),
        "learning_sequence": _array_of(learning_step),
        "academic_depth": academic_depth,
        "boundaries": _string_array(),
        "assumptions": _string_array(),
        "ambiguity": ambiguity,
        "subtopics": _array_of(subtopic),
        "prerequisites": _array_of(prerequisite),
        "relevant_examples": _array_of(learning_example),
        "recommended_visualisations": _string_array(),
        "technical_content": technical_content,
        "exam_focus": _string_array(),
    }

    return _strict_object(properties, TOPIC_ANALYSIS_FIELDS)


def build_response_format(subject_names_in: Sequence[str] | None = None) -> dict[str, Any]:
    """Build the approved Groq ``response_format`` wrapper for strict output."""
    return {
        "type": "json_schema",
        "json_schema": {
            "name": RESPONSE_FORMAT_NAME,
            "strict": True,
            "schema": build_topic_analysis_schema(subject_names_in),
        },
    }
