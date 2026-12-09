"""Structural, attribution, and technical validation for Phase 5 notes.

Hard failures raise :class:`NotesValidationError`; soft quality issues become
warnings. Automated validation proves structural integrity and attribution
links, not the factual correctness of AI paraphrases.
"""

from __future__ import annotations

import re
from typing import Any

from studymate.analysis.models import TopicAnalysis
from studymate.notes.errors import NotesValidationError
from studymate.notes.models import (
    DIAGRAM_STATUSES,
    EXAMPLE_KINDS,
    NOTES_SCHEMA_VERSION,
    VERIFICATION_STATUSES,
    NotesValidationSummary,
    StudyNotes,
    ValidationCheck,
)
from studymate.research.models import ResearchResult

MAX_AI_REQUESTS = 12
MAX_CORRECTIVE_ATTEMPTS = 6
REQUIRED_FAQ_COUNT = 7
REQUIRED_VIVA_COUNT = 10

SECTION_KEYS = {
    "title",
    "explanation",
    "key_points",
    "finding_ids",
    "complexity_note",
    "example",
    "formula",
}
EXAMPLE_KEYS = {"kind", "description", "code", "expected_output"}
FORMULA_KEYS = {"expression", "explanation", "variables"}
SYNTHESIS_KEYS = {"introduction", "faqs", "viva_questions"}

_ABBREVIATIONS = {
    "e.g.",
    "i.e.",
    "etc.",
    "vs.",
    "dr.",
    "mr.",
    "mrs.",
    "ms.",
    "prof.",
    "fig.",
    "eq.",
    "no.",
    "al.",
    "cf.",
    "approx.",
}

_PLACEHOLDER_PATTERN = re.compile(
    r"^(?:n/?a|none|null|nil|tbd|todo|unknown|placeholder|\.{3}|-+)$", re.IGNORECASE
)

_INTERNAL_FINDING_ID_PATTERN = re.compile(r"fnd-[0-9a-f]{12}")
_INTERNAL_SOURCE_ID_PATTERN = re.compile(r"src-[0-9a-f]{12}")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise NotesValidationError(message)


def _is_text(value: object, *, max_length: int = 4000) -> bool:
    return isinstance(value, str) and bool(value.strip()) and len(value) <= max_length


def _no_placeholder(value: str) -> bool:
    return not _PLACEHOLDER_PATTERN.match(value.strip())


def split_sentences(text: str) -> list[str]:
    """Abbreviation-aware sentence splitter."""
    normalized = " ".join(str(text).split())
    if not normalized:
        return []
    chunks = re.split(r"(?<=[.!?])\s+", normalized)
    sentences: list[str] = []
    for chunk in chunks:
        if sentences:
            previous = sentences[-1]
            last_word = previous.split()[-1].lower() if previous.split() else ""
            if last_word in _ABBREVIATIONS:
                sentences[-1] = f"{previous} {chunk}"
                continue
        sentences.append(chunk)
    return [sentence for sentence in sentences if sentence.strip()]


def count_sentences(text: str) -> int:
    return len(split_sentences(text))


# ---------------------------------------------------------------------------
# Per-call payload validation (feeds the bounded corrective attempt)
# ---------------------------------------------------------------------------


def validate_section_payload(
    payload: object,
    *,
    allowed_finding_ids: tuple[str, ...],
) -> None:
    _require(isinstance(payload, dict), "The section payload must be an object.")
    data: dict[str, Any] = dict(payload)  # type: ignore[arg-type]
    _require(set(data) == SECTION_KEYS, "The section payload has unexpected or missing fields.")

    _require(_is_text(data.get("title"), max_length=200), "The section title is missing.")
    _require(_no_placeholder(data["title"]), "The section title is a placeholder.")

    explanation = data.get("explanation")
    _require(isinstance(explanation, list) and 1 <= len(explanation) <= 4, "The explanation must have 1-4 paragraphs.")
    _require(
        all(_is_text(paragraph) and _no_placeholder(paragraph) for paragraph in explanation),
        "Every explanation paragraph must be meaningful text.",
    )

    key_points = data.get("key_points")
    _require(isinstance(key_points, list) and 1 <= len(key_points) <= 6, "Key points must have 1-6 items.")
    _require(
        all(_is_text(point) and _no_placeholder(point) for point in key_points),
        "Every key point must be meaningful text.",
    )

    finding_ids = data.get("finding_ids")
    _require(isinstance(finding_ids, list), "finding_ids must be a list.")
    _require(len(finding_ids) == len(set(finding_ids)), "finding_ids contains duplicates.")
    _require(
        all(finding_id in allowed_finding_ids for finding_id in finding_ids),
        "A declared finding id was not in the supplied digest.",
    )

    _require(isinstance(data.get("complexity_note"), str), "complexity_note must be a string.")

    example = data.get("example")
    _require(isinstance(example, dict) and set(example) == EXAMPLE_KEYS, "The example is malformed.")
    _require(example["kind"] in {"", *EXAMPLE_KINDS}, "The example kind is invalid.")
    _require(isinstance(example["description"], str), "The example description must be a string.")
    _require(isinstance(example["code"], str), "The example code must be a string.")
    _require(isinstance(example["expected_output"], str), "The example output must be a string.")
    if example["kind"]:
        _require(_is_text(example["description"]), "A labelled example needs a description.")
        if example["kind"] == "code":
            _require(_is_text(example["code"], max_length=6000), "A code example needs code.")
    else:
        _require(
            not example["code"].strip() and not example["description"].strip(),
            "An empty example kind must not carry example content.",
        )

    formula = data.get("formula")
    _require(isinstance(formula, dict) and set(formula) == FORMULA_KEYS, "The formula is malformed.")
    _require(isinstance(formula["expression"], str), "The formula expression must be a string.")
    _require(isinstance(formula["explanation"], str), "The formula explanation must be a string.")
    variables = formula["variables"]
    _require(isinstance(variables, list), "Formula variables must be a list.")
    for item in variables:
        _require(
            isinstance(item, dict)
            and set(item) == {"symbol", "meaning"}
            and _is_text(item["symbol"], max_length=40)
            and _is_text(item["meaning"], max_length=300),
            "Every formula variable needs a symbol and meaning.",
        )
    if formula["expression"].strip():
        _require(_is_text(formula["explanation"]), "A formula needs an explanation.")


def validate_synthesis_payload(payload: object) -> None:
    _require(isinstance(payload, dict), "The synthesis payload must be an object.")
    data: dict[str, Any] = dict(payload)  # type: ignore[arg-type]
    _require(set(data) == SYNTHESIS_KEYS, "The synthesis payload has unexpected or missing fields.")

    _require(_is_text(data.get("introduction"), max_length=2000), "The introduction is missing.")

    faqs = data.get("faqs")
    _require(isinstance(faqs, list), "faqs must be a list.")
    _require(len(faqs) == REQUIRED_FAQ_COUNT, f"Exactly {REQUIRED_FAQ_COUNT} FAQs are required.")
    questions: list[str] = []
    for faq in faqs:
        _require(isinstance(faq, dict) and set(faq) == {"question", "answer"}, "An FAQ is malformed.")
        _require(_is_text(faq["question"], max_length=300), "An FAQ question is missing.")
        _require(_no_placeholder(faq["question"]), "An FAQ question is a placeholder.")
        _require(_is_text(faq["answer"], max_length=1200), "An FAQ answer is missing.")
        _require(count_sentences(faq["answer"]) == 2, "Every FAQ answer must be exactly two sentences.")
        questions.append(faq["question"].strip().casefold())
    _require(len(questions) == len(set(questions)), "FAQ questions must be unique.")

    viva = data.get("viva_questions")
    _require(isinstance(viva, list), "viva_questions must be a list.")
    _require(len(viva) == REQUIRED_VIVA_COUNT, f"Exactly {REQUIRED_VIVA_COUNT} viva questions are required.")
    _require(all(_is_text(question, max_length=300) for question in viva), "Every viva question must be text.")
    normalized = [question.strip().casefold() for question in viva]
    _require(len(normalized) == len(set(normalized)), "Viva questions must be unique.")


# ---------------------------------------------------------------------------
# Full notes validation
# ---------------------------------------------------------------------------


def validate_notes(
    notes: StudyNotes,
    blueprint: TopicAnalysis,
    research: ResearchResult,
) -> NotesValidationSummary:
    from studymate.notes.diagrams import validate_diagram

    checks: list[ValidationCheck] = []
    warnings: list[str] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        checks.append(ValidationCheck(name=name, passed=bool(condition), detail=detail))

    def no_placeholders(values: list[str]) -> bool:
        return all(_no_placeholder(value) for value in values if value)

    research_source_ids = {source.source_id for source in research.sources}
    research_findings = {finding.finding_id: finding for finding in research.findings}

    check("schema_version", notes.schema_version == NOTES_SCHEMA_VERSION, notes.schema_version)
    check("subject_matches_blueprint", notes.subject == blueprint.subject, notes.subject)
    check("topic_matches_blueprint", notes.topic == blueprint.original_topic, notes.topic)
    check("introduction_present", _is_text(notes.introduction, max_length=2000))

    section_ids = [section.section_id for section in notes.sections]
    check("sections_present", bool(notes.sections))
    check("unique_section_ids", len(section_ids) == len(set(section_ids)))
    check(
        "sections_have_explanations",
        all(section.explanation for section in notes.sections),
    )
    check(
        "sections_have_no_placeholders",
        all(
            no_placeholders(list(section.explanation) + list(section.key_points) + [section.title])
            for section in notes.sections
        ),
    )

    blueprint_refs = [concept.name for concept in blueprint.core_concepts]
    blueprint_refs += [subtopic.title for subtopic in blueprint.subtopics]
    covered = list(notes.covered_blueprint_refs())
    check(
        "complete_blueprint_coverage",
        sorted(covered) == sorted(blueprint_refs),
        f"covered={len(covered)} expected={len(blueprint_refs)}",
    )
    check("no_duplicate_coverage", len(covered) == len(set(covered)))

    reference_ids = [reference.source_id for reference in notes.references]
    check("unique_references", len(reference_ids) == len(set(reference_ids)))
    check(
        "references_exist_in_research",
        all(source_id in research_source_ids for source_id in reference_ids),
    )
    cited_in_sections = {
        source_id for section in notes.sections for source_id in section.source_ids
    }
    check(
        "references_are_cited",
        all(reference.used_in for reference in notes.references)
        and set(reference_ids) == cited_in_sections,
    )
    check(
        "section_sources_have_references",
        cited_in_sections <= set(reference_ids),
    )
    check(
        "research_source_ids_match_references",
        set(notes.research_source_ids) == set(reference_ids),
    )

    citation_numbers = [reference.citation_number for reference in notes.references]
    check(
        "citation_numbers_unique_contiguous",
        citation_numbers == list(range(1, len(citation_numbers) + 1)),
        str(citation_numbers),
    )

    student_text: list[str] = [notes.introduction]
    for section in notes.sections:
        student_text.append(section.title)
        student_text.extend(section.explanation)
        student_text.extend(section.key_points)
        if section.example is not None:
            student_text.extend(
                [
                    section.example.description,
                    section.example.code,
                    section.example.expected_output,
                ]
            )
        if section.formula is not None:
            student_text.append(section.formula.expression)
            student_text.append(section.formula.explanation)
            student_text.extend(meaning for _symbol, meaning in section.formula.variables)
    for faq in notes.faqs:
        student_text.append(faq.question)
        student_text.append(faq.answer)
    student_text.extend(notes.viva_questions)
    student_text.extend(notes.complexity_notes)
    student_text.extend(summary.summary for summary in notes.concept_summaries)
    student_text.extend(diagram.caption for diagram in notes.diagrams)
    for reference in notes.references:
        student_text.append(reference.title)
        student_text.extend(reference.authors)

    check(
        "no_internal_finding_ids_in_student_text",
        not any(_INTERNAL_FINDING_ID_PATTERN.search(text) for text in student_text),
    )
    check(
        "no_internal_source_ids_in_student_text",
        not any(_INTERNAL_SOURCE_ID_PATTERN.search(text) for text in student_text),
    )
    check(
        "quotations_are_verbatim_research_statements",
        all(
            quotation.finding_id in research_findings
            and quotation.statement == research_findings[quotation.finding_id].statement
            and quotation.source_ids == research_findings[quotation.finding_id].source_ids
            for section in notes.sections
            for quotation in section.quotations
        ),
    )
    check(
        "section_finding_ids_match_quotations",
        all(
            set(section.finding_ids) == {quotation.finding_id for quotation in section.quotations}
            for section in notes.sections
        ),
    )

    check("exactly_seven_faqs", len(notes.faqs) == REQUIRED_FAQ_COUNT, str(len(notes.faqs)))
    check(
        "faq_answers_have_two_sentences",
        all(count_sentences(faq.answer) == 2 for faq in notes.faqs),
    )
    check(
        "faq_questions_unique",
        len({faq.question.casefold() for faq in notes.faqs}) == len(notes.faqs),
    )
    check(
        "exactly_ten_viva_questions",
        len(notes.viva_questions) == REQUIRED_VIVA_COUNT,
        str(len(notes.viva_questions)),
    )
    check(
        "viva_questions_unique",
        len({question.casefold() for question in notes.viva_questions}) == len(notes.viva_questions),
    )
    check("viva_has_no_answers", all(isinstance(question, str) for question in notes.viva_questions))

    diagram_ids = [diagram.diagram_id for diagram in notes.diagrams]
    check("unique_diagram_ids", len(diagram_ids) == len(set(diagram_ids)))
    check(
        "diagrams_valid",
        all(
            diagram.status in DIAGRAM_STATUSES
            and (diagram.status == "failed" or validate_diagram(diagram, blueprint))
            for diagram in notes.diagrams
        ),
    )

    check(
        "examples_have_honest_verification",
        all(
            section.example is None
            or (
                section.example.kind in EXAMPLE_KINDS
                and section.example.verification in VERIFICATION_STATUSES
                and (
                    section.example.kind != "code"
                    or section.example.verification in {"syntax_checked", "failed", "unverified"}
                )
            )
            for section in notes.sections
        ),
    )
    check(
        "formulas_have_verification_status",
        all(
            section.formula is None or section.formula.verification in VERIFICATION_STATUSES
            for section in notes.sections
        ),
    )

    check("ai_requests_within_budget", notes.generation.ai_requests <= MAX_AI_REQUESTS, str(notes.generation.ai_requests))
    check(
        "corrective_attempts_within_budget",
        notes.generation.corrective_attempts <= MAX_CORRECTIVE_ATTEMPTS,
        str(notes.generation.corrective_attempts),
    )
    check("no_failed_sections", notes.generation.sections_failed == 0)
    check(
        "sections_generated_matches",
        notes.generation.sections_generated == len(notes.sections),
    )

    if not notes.complexity_notes:
        warnings.append("No complexity notes were produced (only required where applicable).")
    if not notes.diagrams:
        warnings.append("No educational diagrams were generated.")
    if any(section.limited_research_coverage for section in notes.sections):
        warnings.append("Some sections had limited research coverage; this is disclosed in the notes.")

    failed = [item.name for item in checks if not item.passed]
    if failed:
        raise NotesValidationError("Study notes failed validation: " + ", ".join(failed))

    return NotesValidationSummary(checks=tuple(checks), passed=True, warnings=tuple(warnings))
