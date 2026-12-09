"""Strict JSON Schemas for Phase 5 AI calls.

Every object lists all properties as required and sets
``additionalProperties: false``, matching the strict-mode contract already used
by the Phase 3 analysis engine.
"""

from __future__ import annotations

from typing import Any, Sequence


def _string() -> dict[str, Any]:
    return {"type": "string"}


def _string_array() -> dict[str, Any]:
    return {"type": "array", "items": {"type": "string"}}


def _strict_object(properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def build_section_schema(finding_ids: Sequence[str]) -> dict[str, Any]:
    """Strict schema for one notes section payload."""
    allowed = list(finding_ids) or [""]
    example = _strict_object(
        {
            "kind": {"type": "string", "enum": ["", "code", "numerical", "practical"]},
            "description": _string(),
            "code": _string(),
            "expected_output": _string(),
        }
    )
    formula = _strict_object(
        {
            "expression": _string(),
            "explanation": _string(),
            "variables": {
                "type": "array",
                "items": _strict_object({"symbol": _string(), "meaning": _string()}),
            },
        }
    )
    return _strict_object(
        {
            "title": _string(),
            "explanation": _string_array(),
            "key_points": _string_array(),
            "finding_ids": {"type": "array", "items": {"type": "string", "enum": allowed}},
            "complexity_note": _string(),
            "example": example,
            "formula": formula,
        }
    )


def build_synthesis_schema() -> dict[str, Any]:
    """Strict schema for the introduction + FAQs + viva questions call."""
    faq = _strict_object({"question": _string(), "answer": _string()})
    return _strict_object(
        {
            "introduction": _string(),
            "faqs": {"type": "array", "items": faq},
            "viva_questions": _string_array(),
        }
    )


def _response_format(name: str, schema: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "json_schema",
        "json_schema": {"name": name, "strict": True, "schema": schema},
    }


def build_section_response_format(finding_ids: Sequence[str]) -> dict[str, Any]:
    """Approved Groq wrapper for one notes section."""
    return _response_format("notes_section", build_section_schema(finding_ids))


def build_synthesis_response_format() -> dict[str, Any]:
    """Approved Groq wrapper for the synthesis call."""
    return _response_format("notes_synthesis", build_synthesis_schema())
