"""Phase 3 Gate 1 - Live Groq strict structured-output compatibility probe.

This is a controlled live check (NOT part of pytest). It makes exactly one small
request through the existing AIService with a strict JSON Schema response format
targeting ``openai/gpt-oss-20b`` on Groq.

Safety rules:
- Never print or expose the API key, tokens, or raw model content.
- Print safe metadata only (provider, model, finish reason, validation booleans).
- No retries, no fallback, no additional provider usage beyond this single request.

Usage:
    python scripts/phase3_structured_probe.py          # dry run: no network
    python scripts/phase3_structured_probe.py --live   # exactly one live request
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from studymate.ai.base import ChatMessage  # noqa: E402
from studymate.ai.errors import StudyMateAIError  # noqa: E402
from studymate.ai.prompts import build_analysis_messages, build_analysis_system_prompt  # noqa: E402
from studymate.ai.service import AIService  # noqa: E402
from studymate.config.settings import load_ai_settings, masked_secret_status  # noqa: E402
from studymate.config.subjects import get_subject_by_name, load_subjects, subject_names  # noqa: E402
from studymate.utils.live_guard import live_requested, print_mode_banner  # noqa: E402

SCHEMA_VERSION = "1.0.0"
SCOPE_STATUSES = ("in_scope", "ambiguous", "out_of_scope")
ACADEMIC_DEPTH_LEVELS = ("foundational", "intermediate", "advanced")
PROBE_SUBJECT_NAME = "Data Structures"
PROBE_TOPIC = "How does a binary search tree maintain order?"


def _string() -> dict[str, Any]:
    return {"type": "string"}


def _string_enum(values: tuple[str, ...] | list[str]) -> dict[str, Any]:
    return {"type": "string", "enum": list(values)}


def _bool() -> dict[str, Any]:
    return {"type": "boolean"}


def _string_array() -> dict[str, Any]:
    return {"type": "array", "items": {"type": "string"}}


def _strict_object(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def build_topic_analysis_schema() -> dict[str, Any]:
    """Build the strict JSON Schema for the topic analysis output."""
    core_concept = _strict_object(
        {
            "name": _string(),
            "description": _string(),
            "importance": _string(),
        },
        ["name", "description", "importance"],
    )
    subtopic = _strict_object(
        {
            "title": _string(),
            "description": _string(),
            "learning_goal": _string(),
        },
        ["title", "description", "learning_goal"],
    )
    prerequisite = _strict_object(
        {
            "concept": _string(),
            "why_needed": _string(),
        },
        ["concept", "why_needed"],
    )
    learning_step = _strict_object(
        {
            "concept": _string(),
            "rationale": _string(),
        },
        ["concept", "rationale"],
    )
    technical_content = _strict_object(
        {
            "mathematical": _string_array(),
            "algorithmic": _string_array(),
            "programming": _string_array(),
        },
        ["mathematical", "algorithmic", "programming"],
    )
    ambiguity_record = _strict_object(
        {
            "is_ambiguous": _bool(),
            "notes": _string(),
            "alternative_interpretations": _string_array(),
        },
        ["is_ambiguous", "notes", "alternative_interpretations"],
    )
    academic_depth = _strict_object(
        {
            "level": _string_enum(list(ACADEMIC_DEPTH_LEVELS)),
            "rationale": _string(),
            "exam_focus": _string_array(),
        },
        ["level", "rationale", "exam_focus"],
    )
    relevant_example = _strict_object(
        {
            "kind": _string(),
            "description": _string(),
        },
        ["kind", "description"],
    )

    properties: dict[str, Any] = {
        "schema_version": _string_enum([SCHEMA_VERSION]),
        "subject": _string_enum(subject_names(load_subjects())),
        "original_topic": _string(),
        "interpreted_topic": _string(),
        "scope_status": _string_enum(list(SCOPE_STATUSES)),
        "scope_notes": _string(),
        "topic_summary": _string(),
        "academic_scope": _string(),
        "learning_objectives": _string_array(),
        "core_concepts": {"type": "array", "items": core_concept},
        "learning_sequence": {"type": "array", "items": learning_step},
        "academic_depth": academic_depth,
        "boundaries": _string_array(),
        "assumptions": _string_array(),
        "ambiguity": ambiguity_record,
        "subtopics": {"type": "array", "items": subtopic},
        "prerequisites": {"type": "array", "items": prerequisite},
        "relevant_examples": {"type": "array", "items": relevant_example},
        "recommended_visualisations": _string_array(),
        "technical_content": technical_content,
        "exam_focus": _string_array(),
    }

    return {
        "type": "object",
        "properties": properties,
        "required": [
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
        ],
        "additionalProperties": False,
    }


def build_topic_analysis_response_format() -> dict[str, Any]:
    """Build the approved strict response_format wrapper for Groq structured outputs."""
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "topic_analysis",
            "strict": True,
            "schema": build_topic_analysis_schema(),
        },
    }


def _reject_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")


def _validate_probe_content(data: Any) -> dict[str, bool]:
    """Perform local strict checks on the parsed payload (no content printed)."""
    result: dict[str, bool] = {
        "is_object": isinstance(data, dict),
        "required_fields_present": True,
        "no_additional_properties": True,
        "enums_valid": True,
        "no_placeholders": True,
    }
    if not isinstance(data, dict):
        result["required_fields_present"] = False
        return result

    schema = build_topic_analysis_schema()
    properties = schema.get("properties", {})
    required = list(schema.get("required", []))
    keys = set(data.keys())
    result["required_fields_present"] = all(key in keys for key in required)
    result["no_additional_properties"] = keys.issubset(set(properties.keys()))

    scope_status = data.get("scope_status")
    if isinstance(scope_status, str) and scope_status in SCOPE_STATUSES:
        result["enums_valid"] = True
        if scope_status == "in_scope":
            objectives = data.get("learning_objectives")
            result["no_placeholders"] = isinstance(objectives, list) and len(objectives) > 0
    else:
        result["enums_valid"] = False

    return result


def main() -> int:
    settings = load_ai_settings()
    print(f"provider={settings.provider}")
    print(f"model={settings.groq_model}")
    print(f"key_status={masked_secret_status(settings.groq_api_key)}")

    if not live_requested():
        print_mode_banner(
            script="scripts/phase3_structured_probe.py",
            live=False,
            provider=settings.provider,
            model=settings.groq_model,
            purpose="One strict json_schema structured-output compatibility probe.",
            scenarios=[f"{PROBE_SUBJECT_NAME}: {PROBE_TOPIC}"],
        )
        return 0

    if not settings.has_groq_key:
        print("RESULT=BLOCKED no_api_key_configured")
        return 0

    subjects = load_subjects()
    subject = get_subject_by_name(PROBE_SUBJECT_NAME, subjects)
    if subject is None:
        print("RESULT=FAIL subject_lookup_failed")
        return 1

    service = AIService(settings=settings)
    print(f"service_provider={service.provider_name}")
    print(f"service_model={service.model_name}")

    response_format = build_topic_analysis_response_format()
    messages: list[ChatMessage] = build_analysis_messages(subject, PROBE_TOPIC)

    try:
        response = service.generate_reply(
            subject=subject,
            history=[{"role": "user", "content": PROBE_TOPIC}],
            response_format=response_format,
            max_completion_tokens=settings.analysis_max_completion_tokens,
            system_prompt=build_analysis_system_prompt(subject),
        )
    except StudyMateAIError as exc:
        print(f"RESULT=FAIL {type(exc).__name__}")
        print("LIVE_REQUESTS_MADE=1")
        print(f"error={exc}")
        print(f"user_message={exc.user_message}")
        return 1
    except Exception as exc:  # never expose a traceback or secret
        print(f"RESULT=FAIL {type(exc).__name__}")
        print("LIVE_REQUESTS_MADE=1")
        return 1

    print("LIVE_REQUESTS_MADE=1")

    finish_reason = response.finish_reason
    valid = finish_reason == "stop"
    parse_ok = False
    checks: dict[str, bool] = {
        "is_object": False,
        "required_fields_present": False,
        "no_additional_properties": False,
        "enums_valid": False,
        "no_placeholders": False,
    }
    content: Any = None
    if valid and isinstance(response.text, str):
        try:
            content = json.loads(response.text, parse_constant=_reject_constant)
            parse_ok = isinstance(content, dict)
            checks = _validate_probe_content(content)
        except Exception:
            parse_ok = False

    local_ok = bool(
        checks.get("is_object")
        and checks.get("required_fields_present")
        and checks.get("no_additional_properties")
        and checks.get("enums_valid")
        and checks.get("no_placeholders")
    )

    if valid and parse_ok and local_ok:
        print("RESULT=SUCCESS")
        print(f"finish_reason={finish_reason}")
        print(f"response_model={response.model}")
        print("json_parse=PASS")
        print("strict_shape=PASS")
        print("local_validation=PASS")
    else:
        print("RESULT=FAIL")
        print(f"finish_reason={finish_reason}")
        print(f"json_parse={'PASS' if parse_ok else 'FAIL'}")
        print(f"strict_shape={'PASS' if checks.get('is_object') else 'FAIL'}")
        print(f"required_fields_present={'PASS' if checks.get('required_fields_present') else 'FAIL'}")
        print(f"no_additional_properties={'PASS' if checks.get('no_additional_properties') else 'FAIL'}")
        print(f"enums_valid={'PASS' if checks.get('enums_valid') else 'FAIL'}")
        print(f"local_validation={'PASS' if local_ok else 'FAIL'}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
