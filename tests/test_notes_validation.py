"""Tests for notes validation rules."""

from __future__ import annotations

from dataclasses import replace

import pytest

from _notes_data import blueprint, research, valid_notes
from studymate.notes.errors import NotesValidationError
from studymate.notes.models import FAQ, NotesReference
from studymate.notes.validation import count_sentences, split_sentences, validate_notes


def _corrupt(**changes):
    notes = replace(valid_notes(), **changes)
    with pytest.raises(NotesValidationError) as excinfo:
        validate_notes(notes, blueprint(), research())
    return str(excinfo.value)


def test_valid_notes_pass() -> None:
    summary = validate_notes(valid_notes(), blueprint(), research())
    assert summary.passed is True
    assert all(check.passed for check in summary.checks)


def test_six_faqs_are_rejected() -> None:
    notes = valid_notes()
    assert "exactly_seven_faqs" in _corrupt(faqs=notes.faqs[:6])


def test_one_sentence_faq_answer_is_rejected() -> None:
    notes = valid_notes()
    bad = replace(notes.faqs[0], answer="Only one sentence.")
    assert "faq_answers_have_two_sentences" in _corrupt(faqs=(bad,) + notes.faqs[1:])


def test_nine_viva_questions_are_rejected() -> None:
    notes = valid_notes()
    assert "exactly_ten_viva_questions" in _corrupt(viva_questions=notes.viva_questions[:9])


def test_duplicate_faq_questions_are_rejected() -> None:
    notes = valid_notes()
    duplicated = notes.faqs[:6] + (notes.faqs[0],)
    assert "faq_questions_unique" in _corrupt(faqs=duplicated)


def test_reference_not_in_research_is_rejected() -> None:
    notes = valid_notes()
    bogus = NotesReference(source_id="src-unknown", title="Invented", used_in=("sec-1",))
    assert "references_exist_in_research" in _corrupt(references=notes.references + (bogus,))


def test_non_verbatim_quotation_is_rejected() -> None:
    notes = valid_notes()
    section = notes.sections[0]
    quotation = replace(section.quotations[0], statement="A rewritten statement.")
    corrupted = replace(section, quotations=(quotation,))
    assert "quotations_are_verbatim" in _corrupt(sections=(corrupted,) + notes.sections[1:])


def test_request_budget_violation_is_rejected() -> None:
    notes = valid_notes()
    generation = replace(notes.generation, ai_requests=13)
    assert "ai_requests_within_budget" in _corrupt(generation=generation)


def test_subject_mismatch_is_rejected() -> None:
    assert "subject_matches_blueprint" in _corrupt(subject="Civics and Economy")


def test_missing_blueprint_coverage_is_rejected() -> None:
    notes = valid_notes()
    assert "complete_blueprint_coverage" in _corrupt(sections=notes.sections[:-1])


def test_tampered_diagram_is_rejected() -> None:
    notes = valid_notes()
    assert notes.diagrams
    tampered = replace(notes.diagrams[0], dot_source='digraph x { "Invented" -> "Edge"; }')
    assert "diagrams_valid" in _corrupt(diagrams=(tampered,) + notes.diagrams[1:])


def test_sentence_splitter_handles_abbreviations() -> None:
    assert count_sentences("Use e.g. this method. It works well.") == 2
    assert count_sentences("Dr. Smith wrote it. It is short.") == 2
    assert count_sentences("Compute 3.14 times r. Done.") == 2
    assert split_sentences("One. Two. Three.") == ["One.", "Two.", "Three."]
