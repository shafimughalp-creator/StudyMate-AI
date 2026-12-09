"""Integration tests for the Phase 5 notes service."""

from __future__ import annotations

from dataclasses import replace

import pytest

from _notes_data import (
    DS,
    FakeNotesAIService,
    blueprint,
    research,
    run_notes,
    section_payload,
    settings,
)
from _phase3_data import valid_ambiguous_payload
from _research_data import FakeProvider, run_pipeline
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.notes.errors import NotesInputError, NotesValidationError
from studymate.notes.service import NotesService


def test_happy_path_returns_validated_notes() -> None:
    notes = run_notes(FakeNotesAIService())
    assert notes.validation.passed is True
    assert notes.subject == blueprint().subject
    assert notes.topic == blueprint().original_topic
    assert notes.generation.ai_requests <= 6
    assert notes.generation.sections_generated == len(notes.sections)


def test_missing_research_is_rejected() -> None:
    service = NotesService(ai_service=FakeNotesAIService(), settings=settings())
    with pytest.raises(NotesInputError):
        service.run(blueprint(), None)  # type: ignore[arg-type]


def test_mismatched_research_is_rejected() -> None:
    service = NotesService(ai_service=FakeNotesAIService(), settings=settings())
    with pytest.raises(NotesInputError):
        service.run(blueprint(), replace(research(), topic="A different topic"))


def test_ambiguous_blueprint_is_rejected() -> None:
    subject = get_subject_by_name("Programming for AI", load_subjects())
    ambiguous = validate_topic_analysis(
        valid_ambiguous_payload(), subject=subject, original_topic="Machine learning"
    )
    service = NotesService(ai_service=FakeNotesAIService(), settings=settings())
    with pytest.raises(NotesInputError):
        service.run(ambiguous, research())


def test_research_without_evidence_is_rejected() -> None:
    empty_research = run_pipeline(providers=[FakeProvider("openalex", sources=[])])
    service = NotesService(ai_service=FakeNotesAIService(), settings=settings())
    with pytest.raises(NotesInputError):
        service.run(blueprint(), empty_research)


def test_corrective_recovery_end_to_end() -> None:
    ai = FakeNotesAIService(override={1: "not json"})
    notes = run_notes(ai)
    assert notes.validation.passed is True
    assert notes.generation.corrective_attempts == 1
    assert len(ai.calls) >= 2


def test_persistent_invalid_output_fails_safely() -> None:
    invalid = section_payload(explanation=())
    ai = FakeNotesAIService(override={1: invalid, 2: invalid})
    with pytest.raises(NotesValidationError):
        run_notes(ai)


def test_progress_callback_reports_steps() -> None:
    steps: list[tuple[int, int, str]] = []
    ai = FakeNotesAIService()
    service = NotesService(ai_service=ai, settings=settings(), progress=lambda s, t, label: steps.append((s, t, label)))
    service.run(blueprint(), research())
    assert steps
    assert steps[0][0] == 0
    assert steps[-1][0] == steps[-1][1]
    assert all(total == steps[0][1] for _step, total, _label in steps)
