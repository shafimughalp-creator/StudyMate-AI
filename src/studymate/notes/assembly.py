"""Assemble an immutable :class:`StudyNotes` object from generated payloads.

Quotations are taken verbatim from the Phase 4 findings; source IDs come only
from model-declared finding IDs, never from the whole digest.
"""

from __future__ import annotations

import re
from dataclasses import replace

from studymate.analysis.models import TopicAnalysis
from studymate.notes.digest import SectionDigest
from studymate.notes.models import (
    FAQ,
    NOTES_SCHEMA_VERSION,
    ConceptSummary,
    FormulaNote,
    GenerationMeta,
    NoteSection,
    NotesReference,
    NotesValidationSummary,
    ResearchQuotation,
    StudyNotes,
    WorkedExample,
)
from studymate.notes.diagrams import build_diagrams
from studymate.notes.outline import NotesOutline, PlannedSection
from studymate.notes.technical import check_code_example, check_formula, verify_expected_output
from studymate.research.models import ResearchResult


_INTERNAL_ID_PATTERN = re.compile(r"\[\s*(?:fnd|src)-[0-9a-f]{12}\s*\]")


def sanitize_student_text(value: str) -> str:
    """Remove internal identifiers from student-facing prose.

    Only the bracketed identifier is removed; the surrounding explanation is
    preserved. Provenance lives in structured metadata, never in visible text.
    """
    cleaned = _INTERNAL_ID_PATTERN.sub("", str(value))
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


def _example_from_payload(raw: dict) -> WorkedExample | None:
    kind = str(raw.get("kind") or "").strip()
    if not kind:
        return None
    code = sanitize_student_text(str(raw.get("code") or ""))
    expected = sanitize_student_text(str(raw.get("expected_output") or ""))
    if kind == "code":
        verification, note = check_code_example(code)
    elif expected:
        verification, note = verify_expected_output(expected)
    else:
        verification, note = "unverified", "The example output was not independently verified."
    return WorkedExample(
        kind=kind,
        description=sanitize_student_text(str(raw.get("description") or "")),
        code=code,
        expected_output=expected,
        verification=verification,
        verification_note=note,
    )


def _formula_from_payload(raw: dict) -> FormulaNote | None:
    expression = sanitize_student_text(str(raw.get("expression") or ""))
    if not expression:
        return None
    verification, _note = check_formula(expression)
    variables = tuple(
        (sanitize_student_text(str(item.get("symbol") or "")), sanitize_student_text(str(item.get("meaning") or "")))
        for item in raw.get("variables") or []
        if isinstance(item, dict)
    )
    return FormulaNote(
        expression=expression,
        explanation=sanitize_student_text(str(raw.get("explanation") or "")),
        variables=variables,
        verification=verification,
    )


def _section_from_payload(
    planned: PlannedSection,
    payload: dict,
    research: ResearchResult,
) -> NoteSection:
    findings = {finding.finding_id: finding for finding in research.findings}
    declared = tuple(payload.get("finding_ids") or ())
    quotations: list[ResearchQuotation] = []
    source_ids: list[str] = []
    for finding_id in declared:
        finding = findings.get(finding_id)
        if finding is None:
            continue  # the payload validator already rejects unknown ids
        quotations.append(
            ResearchQuotation(
                finding_id=finding_id,
                statement=finding.statement,
                source_ids=finding.source_ids,
            )
        )
        for source_id in finding.source_ids:
            if source_id not in source_ids:
                source_ids.append(source_id)

    return NoteSection(
        section_id=planned.section_id,
        title=sanitize_student_text(str(payload.get("title") or planned.title)),
        kind=planned.kind,
        blueprint_ref=planned.primary_ref,
        covered_refs=planned.covered_refs,
        explanation=tuple(sanitize_student_text(str(item)) for item in payload.get("explanation") or ()),
        key_points=tuple(sanitize_student_text(str(item)) for item in payload.get("key_points") or ()),
        example=_example_from_payload(payload.get("example") or {}),
        formula=_formula_from_payload(payload.get("formula") or {}),
        quotations=tuple(quotations),
        source_ids=tuple(source_ids),
        finding_ids=declared,
        limited_research_coverage=not declared,
    )


def _references(research: ResearchResult, sections: tuple[NoteSection, ...]) -> tuple[NotesReference, ...]:
    sources = {source.source_id: source for source in research.sources}
    used_in: dict[str, list[str]] = {}
    for section in sections:
        for source_id in section.source_ids:
            used_in.setdefault(source_id, []).append(section.section_id)

    references: list[NotesReference] = []
    for source_id, section_ids in used_in.items():
        source = sources.get(source_id)
        if source is None:
            continue  # rejected by validation
        references.append(
            NotesReference(
                source_id=source_id,
                title=source.title,
                authors=source.authors,
                publication_date=source.publication_date,
                doi=source.doi,
                url=source.url,
                used_in=tuple(section_ids),
            )
        )
    # Stable, contiguous numbering in first-citation order.
    return tuple(
        replace(reference, citation_number=index + 1)
        for index, reference in enumerate(references)
    )


def assemble_notes(
    *,
    blueprint: TopicAnalysis,
    research: ResearchResult,
    outline: NotesOutline,
    section_payloads: list[tuple[PlannedSection, dict]],
    synthesis: dict,
    generated_at: str,
    generation: GenerationMeta,
) -> StudyNotes:
    sections = tuple(
        _section_from_payload(planned, payload, research)
        for planned, payload in section_payloads
    )
    references = _references(research, sections)
    complexity_notes = tuple(
        str(payload.get("complexity_note") or "").strip()
        for _planned, payload in section_payloads
        if str(payload.get("complexity_note") or "").strip()
    )

    return StudyNotes(
        schema_version=NOTES_SCHEMA_VERSION,
        subject=blueprint.subject,
        topic=blueprint.original_topic,
        interpreted_topic=blueprint.interpreted_topic,
        generated_at=generated_at,
        introduction=sanitize_student_text(str(synthesis.get("introduction") or "")),
        learning_objectives=blueprint.learning_objectives,
        prerequisites=tuple(prerequisite.concept for prerequisite in blueprint.prerequisites),
        sections=sections,
        concept_summaries=outline.summaries,
        diagrams=build_diagrams(blueprint),
        complexity_notes=complexity_notes,
        references=references,
        faqs=tuple(
            FAQ(
                question=sanitize_student_text(str(item.get("question") or "")),
                answer=sanitize_student_text(str(item.get("answer") or "")),
            )
            for item in synthesis.get("faqs") or ()
        ),
        viva_questions=tuple(
            sanitize_student_text(str(question)) for question in synthesis.get("viva_questions") or ()
        ),
        research_source_ids=tuple(reference.source_id for reference in references),
        validation=NotesValidationSummary(),
        generation=generation,
    )
