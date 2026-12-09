"""Scope and input validation for StudyMate AI.

Phase 1 performs structural validation only:
- the selected subject must be one of the six approved subjects
- the topic must be present and within a safe length

It intentionally does NOT perform semantic topic relevance classification.
Advanced AI-powered relevance analysis is a later phase.
"""

from __future__ import annotations

from dataclasses import dataclass

from studymate.config.subjects import Subject, get_subject_by_name

MAX_TOPIC_LENGTH = 200


@dataclass(frozen=True, slots=True)
class ValidationResult:
    ok: bool
    message: str | None = None
    field: str | None = None
    normalized_topic: str | None = None
    subject: Subject | None = None


def _fail(message: str, field: str, *, normalized_topic: str | None = None, subject: Subject | None = None) -> ValidationResult:
    return ValidationResult(
        ok=False,
        message=message,
        field=field,
        normalized_topic=normalized_topic,
        subject=subject,
    )


def validate_subject_selection(subject_name: object, subjects: tuple[Subject, ...] | list[Subject]) -> ValidationResult:
    """Validate that the selected subject is one of the approved six."""
    if not isinstance(subject_name, str) or not subject_name.strip():
        return _fail("Please select a subject before generating study notes.", "subject")

    subject = get_subject_by_name(subject_name, subjects)
    if subject is None:
        return _fail(
            "The selected subject is not supported. Please choose one of the six approved StudyMate subjects.",
            "subject",
        )
    return ValidationResult(ok=True, subject=subject)


def normalize_topic(topic: object) -> str:
    """Normalize a topic input to a stripped string."""
    if topic is None:
        return ""
    if not isinstance(topic, str):
        return str(topic).strip()
    return topic.strip()


def validate_topic(topic: object, max_length: int = MAX_TOPIC_LENGTH) -> ValidationResult:
    """Validate topic input structurally (no topic whitelist)."""
    normalized = normalize_topic(topic)

    if not normalized:
        return _fail("Please enter a topic before generating study notes.", "topic", normalized_topic=normalized)
    if len(normalized) > max_length:
        return _fail(
            f"Please keep the topic under {max_length} characters. Shorten it slightly and try again.",
            "topic",
            normalized_topic=normalized,
        )
    return ValidationResult(ok=True, normalized_topic=normalized)


def validate_study_request(
    subject_name: object,
    topic: object,
    subjects: tuple[Subject, ...] | list[Subject],
    *,
    max_length: int = MAX_TOPIC_LENGTH,
) -> ValidationResult:
    """Validate a study request.

    Accepts any non-empty, reasonably sized topic for an approved subject.
    Semantic subject-topic relevance is deferred to the later AI phase.
    """
    subject_result = validate_subject_selection(subject_name, subjects)
    if not subject_result.ok:
        return subject_result

    topic_result = validate_topic(topic, max_length=max_length)
    if not topic_result.ok:
        return ValidationResult(
            ok=False,
            message=topic_result.message,
            field=topic_result.field,
            normalized_topic=topic_result.normalized_topic,
            subject=subject_result.subject,
        )

    return ValidationResult(
        ok=True,
        normalized_topic=topic_result.normalized_topic,
        subject=subject_result.subject,
    )
