"""Citation-presentation regression tests (internal IDs must stay internal)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from _notes_data import (
    FakeNotesAIService,
    blueprint,
    research,
    run_notes,
    section_payload,
    synthesis_payload,
    valid_notes,
)
from studymate.notes.errors import NotesValidationError
from studymate.notes.validation import validate_notes
from studymate.ui.notes_section import _notes_html

LEAKED_FINDING = "fnd-4d6b726c5fb0"


def test_finding_ids_are_removed_from_faq_answers() -> None:
    synthesis = synthesis_payload()
    synthesis["faqs"][0]["answer"] = (
        f"Research findings such as [{LEAKED_FINDING}] explain the concept. "
        "A second sentence keeps the answer complete."
    )
    notes = run_notes(FakeNotesAIService(synthesis=synthesis))
    assert LEAKED_FINDING not in notes.faqs[0].answer
    assert "Research findings such as" in notes.faqs[0].answer
    assert "explain the concept" in notes.faqs[0].answer
    assert notes.faqs[0].answer.count(". ") >= 1


def test_finding_ids_are_removed_from_section_content() -> None:
    payload = section_payload(
        explanation=(
            f"The aggregate method sums costs [{LEAKED_FINDING}] over the sequence.",
            "A second paragraph remains intact.",
        ),
        key_points=(f"Key point [{LEAKED_FINDING}].",),
    )
    notes = run_notes(FakeNotesAIService(section_payloads=[payload]))
    section = notes.sections[0]
    assert LEAKED_FINDING not in " ".join(section.explanation)
    assert "The aggregate method sums costs" in section.explanation[0]
    assert LEAKED_FINDING not in " ".join(section.key_points)


def test_source_ids_are_not_displayed_in_notes_html() -> None:
    html = _notes_html(valid_notes())
    assert "src-" not in html
    assert LEAKED_FINDING not in html


def test_numbered_citations_resolve_to_the_correct_source() -> None:
    notes = valid_notes()
    html = _notes_html(notes)
    numbers = {reference.source_id: reference.citation_number for reference in notes.references}
    assert numbers
    for section in notes.sections:
        for quotation in section.quotations:
            expected = ", ".join(f"[{numbers[source_id]}]" for source_id in quotation.source_ids)
            assert expected in html
    for reference in notes.references:
        assert f'[{reference.citation_number}]</span> ' in html
        assert reference.title in html


def test_citation_numbers_are_unique_and_contiguous() -> None:
    notes = valid_notes()
    numbers = [reference.citation_number for reference in notes.references]
    assert numbers == list(range(1, len(numbers) + 1))


def test_duplicate_references_are_rejected_not_renumbered() -> None:
    notes = valid_notes()
    duplicated = notes.references + (notes.references[0],)
    with pytest.raises(NotesValidationError) as excinfo:
        validate_notes(replace(notes, references=duplicated), blueprint(), research())
    assert "unique_references" in str(excinfo.value)


def test_missing_source_mapping_fails_honestly() -> None:
    notes = valid_notes()
    with pytest.raises(NotesValidationError) as excinfo:
        validate_notes(replace(notes, references=notes.references[:-1]), blueprint(), research())
    message = str(excinfo.value)
    assert "references_are_cited" in message or "section_sources_have_references" in message


def test_leaked_finding_id_in_a_faq_is_rejected_by_validation() -> None:
    notes = valid_notes()
    faq = replace(notes.faqs[0], answer=f"Leaked [{LEAKED_FINDING}] here. Second sentence.")
    with pytest.raises(NotesValidationError) as excinfo:
        validate_notes(
            replace(notes, faqs=(faq,) + notes.faqs[1:]), blueprint(), research()
        )
    assert "no_internal_finding_ids_in_student_text" in str(excinfo.value)


def test_internal_provenance_survives_in_structured_metadata() -> None:
    notes = valid_notes()
    data = notes.to_dict()
    reference = data["references"][0]
    assert reference["source_id"].startswith("src-")
    assert reference["citation_number"] == 1
    assert reference["url"] or reference["doi"] or reference["title"]
    assert any(section["source_ids"] for section in data["sections"])
    assert all(
        set(section["finding_ids"]) == {quote["finding_id"] for quote in section["quotations"]}
        for section in data["sections"]
    )


def test_reference_links_remain_intact() -> None:
    notes = valid_notes()
    html = _notes_html(notes)
    linked = [reference for reference in notes.references if reference.url.startswith("http")]
    assert linked
    for reference in linked:
        assert f'href="{reference.url}"' in html
