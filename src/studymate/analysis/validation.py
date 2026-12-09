"""Local semantic and business-rule validation for topic analysis output.

Schema shape is enforced by the strict JSON Schema at the provider, but model
output is still untrusted: this module re-checks types, enums, bounds,
placeholders, duplicates, subject preservation, and the conditional rules for
the three classification outcomes.
"""

from __future__ import annotations

import re
from typing import Any, Sequence

from studymate.analysis.errors import TopicAnalysisValidationError
from studymate.analysis.models import (
    ACADEMIC_DEPTH_LEVELS,
    SCHEMA_VERSION,
    SCOPE_AMBIGUOUS,
    SCOPE_IN_SCOPE,
    SCOPE_OUT_OF_SCOPE,
    SCOPE_STATUSES,
    AcademicDepth,
    Ambiguity,
    CoreConcept,
    LearningExample,
    LearningStep,
    Prerequisite,
    Subtopic,
    TechnicalContent,
    TopicAnalysis,
)
from studymate.config.subjects import Subject

MAX_LIST_ITEMS = 12
MAX_STRING_CHARS = 2000
MAX_ALTERNATIVE_INTERPRETATIONS = 3

_PLACEHOLDER_PATTERN = re.compile(
    r"^(?:n/?a|none|null|nil|tbd|todo|unknown|placeholder|\.{3}|-+)$",
    re.IGNORECASE,
)

_TOP_LEVEL_KEYS = frozenset(
    {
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
    }
)


def _fail(message: str) -> None:
    raise TopicAnalysisValidationError(message)


def _require(condition: bool, message: str) -> None:
    if not condition:
        _fail(message)


def _normalize(value: str) -> str:
    return " ".join(value.casefold().split())


def _require_text(value: object, field: str, *, required: bool = True) -> str:
    _require(isinstance(value, str), f"{field} must be a string.")
    text = value.strip()
    if required:
        _require(bool(text), f"{field} must not be empty.")
    _require(len(text) <= MAX_STRING_CHARS, f"{field} is too long.")
    if text:
        _require(not _PLACEHOLDER_PATTERN.match(text), f"{field} contains placeholder text.")
    return text


def _require_string_list(value: object, field: str, *, max_items: int = MAX_LIST_ITEMS) -> tuple[str, ...]:
    _require(isinstance(value, list), f"{field} must be a list.")
    _require(len(value) <= max_items, f"{field} has too many items.")
    cleaned: list[str] = []
    for index, item in enumerate(value):
        cleaned.append(_require_text(item, f"{field}[{index}]"))
    normalized = [_normalize(item) for item in cleaned]
    _require(len(normalized) == len(set(normalized)), f"{field} contains duplicates.")
    return tuple(cleaned)


def _require_object(value: object, field: str, keys: Sequence[str]) -> dict[str, Any]:
    _require(isinstance(value, dict), f"{field} must be an object.")
    data = dict(value)  # type: ignore[arg-type]
    _require(set(data.keys()) == set(keys), f"{field} has unexpected or missing fields.")
    return data


def _require_record_list(
    value: object,
    field: str,
    keys: Sequence[str],
    *,
    unique_key: str,
    max_items: int = MAX_LIST_ITEMS,
) -> list[dict[str, Any]]:
    _require(isinstance(value, list), f"{field} must be a list.")
    _require(len(value) <= max_items, f"{field} has too many items.")
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(value):
        record = _require_object(item, f"{field}[{index}]", keys)
        normalized = _normalize(_require_text(record[unique_key], f"{field}[{index}].{unique_key}"))
        _require(normalized not in seen, f"{field} contains duplicates.")
        seen.add(normalized)
        for key in keys:
            _require_text(record[key], f"{field}[{index}].{key}")
        records.append(record)
    return records


def _blueprint_is_empty(data: dict[str, Any]) -> bool:
    technical = data.get("technical_content") or {}
    depth = data.get("academic_depth") or {}
    return not (
        data.get("learning_objectives")
        or data.get("core_concepts")
        or data.get("learning_sequence")
        or data.get("boundaries")
        or data.get("subtopics")
        or data.get("prerequisites")
        or data.get("relevant_examples")
        or data.get("recommended_visualisations")
        or data.get("exam_focus")
        or depth.get("exam_focus")
        or technical.get("mathematical")
        or technical.get("algorithmic")
        or technical.get("programming")
    )


def validate_topic_analysis(
    data: object,
    *,
    subject: Subject,
    original_topic: str,
) -> TopicAnalysis:
    """Validate untrusted model output and return a typed analysis."""
    _require(isinstance(data, dict), "The analysis must be a JSON object.")
    payload: dict[str, Any] = dict(data)  # type: ignore[arg-type]
    _require(set(payload.keys()) == _TOP_LEVEL_KEYS, "The analysis has unexpected or missing fields.")

    _require(payload.get("schema_version") == SCHEMA_VERSION, "Unsupported schema version.")
    _require(payload.get("subject") == subject.name, "The analysis subject does not match the selected subject.")
    _require_text(payload.get("original_topic"), "original_topic")

    interpreted_topic = _require_text(payload.get("interpreted_topic"), "interpreted_topic")
    scope_status = payload.get("scope_status")
    _require(scope_status in SCOPE_STATUSES, "Invalid scope status.")
    scope_notes = _require_text(payload.get("scope_notes"), "scope_notes")
    topic_summary = _require_text(payload.get("topic_summary"), "topic_summary")
    academic_scope = _require_text(payload.get("academic_scope"), "academic_scope")

    learning_objectives = _require_string_list(payload.get("learning_objectives"), "learning_objectives")
    core_concepts = _require_record_list(
        payload.get("core_concepts"), "core_concepts", ("name", "description", "importance"), unique_key="name"
    )
    learning_sequence = _require_record_list(
        payload.get("learning_sequence"), "learning_sequence", ("concept", "rationale"), unique_key="concept"
    )

    depth_raw = _require_object(payload.get("academic_depth"), "academic_depth", ("level", "rationale", "exam_focus"))
    depth_level = depth_raw.get("level")
    _require(depth_level in ACADEMIC_DEPTH_LEVELS, "Invalid academic depth level.")
    depth_rationale = _require_text(depth_raw.get("rationale"), "academic_depth.rationale")
    depth_exam_focus = _require_string_list(depth_raw.get("exam_focus"), "academic_depth.exam_focus")

    boundaries = _require_string_list(payload.get("boundaries"), "boundaries")
    assumptions = _require_string_list(payload.get("assumptions"), "assumptions")
    recommended_visualisations = _require_string_list(
        payload.get("recommended_visualisations"), "recommended_visualisations"
    )
    exam_focus = _require_string_list(payload.get("exam_focus"), "exam_focus")

    ambiguity_raw = _require_object(
        payload.get("ambiguity"), "ambiguity", ("is_ambiguous", "notes", "alternative_interpretations")
    )
    is_ambiguous = ambiguity_raw.get("is_ambiguous")
    _require(isinstance(is_ambiguous, bool), "ambiguity.is_ambiguous must be a boolean.")
    ambiguity_notes = _require_text(ambiguity_raw.get("notes"), "ambiguity.notes", required=False)
    alternative_interpretations = _require_string_list(
        ambiguity_raw.get("alternative_interpretations"),
        "ambiguity.alternative_interpretations",
        max_items=MAX_ALTERNATIVE_INTERPRETATIONS,
    )

    subtopics = _require_record_list(
        payload.get("subtopics"), "subtopics", ("title", "description", "learning_goal"), unique_key="title"
    )
    prerequisites = _require_record_list(
        payload.get("prerequisites"), "prerequisites", ("concept", "why_needed"), unique_key="concept"
    )
    relevant_examples = _require_record_list(
        payload.get("relevant_examples"), "relevant_examples", ("kind", "description"), unique_key="description"
    )

    technical_raw = _require_object(
        payload.get("technical_content"),
        "technical_content",
        ("mathematical", "algorithmic", "programming"),
    )
    technical_content = TechnicalContent(
        mathematical=_require_string_list(technical_raw.get("mathematical"), "technical_content.mathematical"),
        algorithmic=_require_string_list(technical_raw.get("algorithmic"), "technical_content.algorithmic"),
        programming=_require_string_list(technical_raw.get("programming"), "technical_content.programming"),
    )

    if scope_status == SCOPE_IN_SCOPE:
        _require(is_ambiguous is False, "An in-scope analysis cannot be marked ambiguous.")
        _require(not alternative_interpretations, "An in-scope analysis cannot list alternative interpretations.")
        _require(len(learning_objectives) >= 1, "An in-scope analysis needs at least one learning objective.")
        _require(len(core_concepts) >= 1, "An in-scope analysis needs at least one core concept.")
        _require(len(learning_sequence) >= 1, "An in-scope analysis needs an ordered learning sequence.")
        _require(len(boundaries) >= 1, "An in-scope analysis needs at least one boundary.")
    elif scope_status == SCOPE_AMBIGUOUS:
        _require(is_ambiguous is True, "An ambiguous analysis needs an ambiguity record.")
        _require(bool(ambiguity_notes), "An ambiguous analysis needs ambiguity notes.")
        _require(len(alternative_interpretations) >= 1, "An ambiguous analysis needs clarification choices.")
        _require(_blueprint_is_empty(payload), "An ambiguous analysis must not include a definitive blueprint.")
    elif scope_status == SCOPE_OUT_OF_SCOPE:
        _require(is_ambiguous is False, "An out-of-scope analysis cannot be marked ambiguous.")
        _require(not alternative_interpretations, "An out-of-scope analysis cannot list interpretations.")
        _require(_blueprint_is_empty(payload), "An out-of-scope analysis must not fabricate a blueprint.")
        _require(bool(scope_notes), "An out-of-scope analysis needs an explanation.")

    return TopicAnalysis(
        schema_version=SCHEMA_VERSION,
        subject=subject.name,
        original_topic=original_topic.strip(),
        interpreted_topic=interpreted_topic,
        scope_status=str(scope_status),
        scope_notes=scope_notes,
        topic_summary=topic_summary,
        academic_scope=academic_scope,
        learning_objectives=learning_objectives,
        core_concepts=tuple(
            CoreConcept(name=item["name"], description=item["description"], importance=item["importance"])
            for item in core_concepts
        ),
        learning_sequence=tuple(
            LearningStep(concept=item["concept"], rationale=item["rationale"]) for item in learning_sequence
        ),
        academic_depth=AcademicDepth(
            level=str(depth_level), rationale=depth_rationale, exam_focus=depth_exam_focus
        ),
        boundaries=boundaries,
        assumptions=assumptions,
        ambiguity=Ambiguity(
            is_ambiguous=bool(is_ambiguous),
            notes=ambiguity_notes,
            alternative_interpretations=alternative_interpretations,
        ),
        subtopics=tuple(
            Subtopic(title=item["title"], description=item["description"], learning_goal=item["learning_goal"])
            for item in subtopics
        ),
        prerequisites=tuple(
            Prerequisite(concept=item["concept"], why_needed=item["why_needed"]) for item in prerequisites
        ),
        relevant_examples=tuple(
            LearningExample(kind=item["kind"], description=item["description"]) for item in relevant_examples
        ),
        recommended_visualisations=recommended_visualisations,
        technical_content=technical_content,
        exam_focus=exam_focus,
    )
