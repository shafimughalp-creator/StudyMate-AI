"""Unit tests for Phase 5 notes models."""

from __future__ import annotations

from _notes_data import valid_notes
from studymate.notes.models import NOTES_SCHEMA_VERSION


def test_to_dict_exposes_every_required_block() -> None:
    notes = valid_notes()
    data = notes.to_dict()
    assert data["schema_version"] == NOTES_SCHEMA_VERSION
    assert data["introduction"]
    assert data["sections"]
    assert data["faqs"]
    assert data["viva_questions"]
    assert data["references"]
    assert data["validation"]["passed"] is True
    assert data["generation"]["ai_requests"] >= 1


def test_covered_refs_include_sections_and_summaries() -> None:
    notes = valid_notes()
    covered = notes.covered_blueprint_refs()
    assert covered
    assert len(covered) == len(set(covered))


def test_section_ids_are_unique() -> None:
    notes = valid_notes()
    assert len(notes.section_ids) == len(set(notes.section_ids))


def test_exactly_seven_faqs_and_ten_viva() -> None:
    notes = valid_notes()
    assert len(notes.faqs) == 7
    assert len(notes.viva_questions) == 10
