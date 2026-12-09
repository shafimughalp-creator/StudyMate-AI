"""Tests for notes assembly: verbatim quotations and defensible attribution."""

from __future__ import annotations

from _notes_data import FakeNotesAIService, blueprint, research, run_notes, section_payload
from studymate.notes.digest import build_digest
from studymate.notes.outline import build_outline


def _notes_with_first_digest_finding():
    topic = blueprint()
    result = research()
    outline = build_outline(topic)
    digests = build_digest(topic, result, outline)
    first_section = outline.sections[0]
    finding_id = digests[first_section.section_id].finding_ids[0]
    payloads = [
        section_payload(finding_ids=(finding_id,) if index == 0 else ())
        for index in range(len(outline.sections))
    ]
    notes = run_notes(FakeNotesAIService(section_payloads=payloads), blueprint_in=topic, research_in=result)
    finding = next(item for item in result.findings if item.finding_id == finding_id)
    return notes, finding


def test_quotations_are_verbatim_research_statements() -> None:
    notes, finding = _notes_with_first_digest_finding()
    quotation = notes.sections[0].quotations[0]
    assert quotation.statement == finding.statement
    assert quotation.source_ids == finding.source_ids


def test_source_ids_come_only_from_declared_findings() -> None:
    notes, finding = _notes_with_first_digest_finding()
    assert set(notes.sections[0].source_ids) == set(finding.source_ids)


def test_undeclared_digest_sources_are_not_attached() -> None:
    topic = blueprint()
    result = research()
    outline = build_outline(topic)
    digests = build_digest(topic, result, outline)
    first = outline.sections[0]
    assert len(digests[first.section_id].source_ids) >= 1
    payloads = [section_payload(finding_ids=()) for _ in outline.sections]
    notes = run_notes(FakeNotesAIService(section_payloads=payloads), blueprint_in=topic, research_in=result)
    assert notes.sections[0].source_ids == ()
    assert notes.sections[0].limited_research_coverage is True


def test_references_contain_only_cited_sources() -> None:
    notes, finding = _notes_with_first_digest_finding()
    assert set(notes.research_source_ids) == set(finding.source_ids)
    assert {reference.source_id for reference in notes.references} == set(finding.source_ids)
    assert all(reference.used_in for reference in notes.references)


def test_code_example_is_syntax_checked_but_not_executed() -> None:
    topic = blueprint()
    result = research()
    outline = build_outline(topic)
    payloads = [
        section_payload(example_kind="code", code="def f(x):\n    return x + 1")
        for _ in outline.sections
    ]
    notes = run_notes(FakeNotesAIService(section_payloads=payloads), blueprint_in=topic, research_in=result)
    example = notes.sections[0].example
    assert example is not None
    assert example.verification == "syntax_checked"


def test_empty_example_kind_becomes_none() -> None:
    topic = blueprint()
    outline = build_outline(topic)
    payloads = [section_payload() for _ in outline.sections]
    notes = run_notes(FakeNotesAIService(section_payloads=payloads))
    assert all(section.example is None for section in notes.sections)
    assert all(section.formula is None for section in notes.sections)


def test_formula_is_kept_with_unverified_status() -> None:
    topic = blueprint()
    outline = build_outline(topic)
    payloads = [section_payload(formula_expression="T(n) = 2T(n/2) + n") for _ in outline.sections]
    notes = run_notes(FakeNotesAIService(section_payloads=payloads))
    formula = notes.sections[0].formula
    assert formula is not None
    assert formula.verification == "unverified"
    assert formula.variables == (("n", "input size"),)
