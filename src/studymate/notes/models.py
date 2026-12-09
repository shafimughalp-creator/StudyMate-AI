"""Typed, immutable models for Phase 5 study notes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

NOTES_SCHEMA_VERSION = "1.0.0"

EXAMPLE_KINDS: tuple[str, ...] = ("code", "numerical", "practical")
VERIFICATION_STATUSES: tuple[str, ...] = (
    "syntax_checked",
    "arithmetic_verified",
    "unverified",
    "failed",
)
SECTION_KINDS: tuple[str, ...] = ("core_concept", "subtopic", "foundation")
DIAGRAM_KINDS: tuple[str, ...] = ("concept_map", "learning_path")
DIAGRAM_STATUSES: tuple[str, ...] = ("generated", "failed", "text_fallback")


@dataclass(frozen=True, slots=True)
class WorkedExample:
    kind: str
    description: str
    code: str = ""
    expected_output: str = ""
    verification: str = "unverified"
    verification_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "description": self.description,
            "code": self.code,
            "expected_output": self.expected_output,
            "verification": self.verification,
            "verification_note": self.verification_note,
        }


@dataclass(frozen=True, slots=True)
class FormulaNote:
    expression: str
    explanation: str
    variables: tuple[tuple[str, str], ...] = ()
    verification: str = "unverified"

    def to_dict(self) -> dict[str, Any]:
        return {
            "expression": self.expression,
            "explanation": self.explanation,
            "variables": [list(item) for item in self.variables],
            "verification": self.verification,
        }


@dataclass(frozen=True, slots=True)
class Diagram:
    diagram_id: str
    caption: str
    kind: str
    dot_source: str
    status: str
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "diagram_id": self.diagram_id,
            "caption": self.caption,
            "kind": self.kind,
            "dot_source": self.dot_source,
            "status": self.status,
            "error": self.error,
        }


@dataclass(frozen=True, slots=True)
class ResearchQuotation:
    """A verbatim Phase 4 research statement with its original source IDs."""

    finding_id: str
    statement: str
    source_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "statement": self.statement,
            "source_ids": list(self.source_ids),
        }


@dataclass(frozen=True, slots=True)
class NoteSection:
    section_id: str
    title: str
    kind: str
    blueprint_ref: str
    covered_refs: tuple[str, ...] = ()
    explanation: tuple[str, ...] = ()
    key_points: tuple[str, ...] = ()
    example: WorkedExample | None = None
    formula: FormulaNote | None = None
    quotations: tuple[ResearchQuotation, ...] = ()
    source_ids: tuple[str, ...] = ()
    finding_ids: tuple[str, ...] = ()
    limited_research_coverage: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "section_id": self.section_id,
            "title": self.title,
            "kind": self.kind,
            "blueprint_ref": self.blueprint_ref,
            "covered_refs": list(self.covered_refs),
            "explanation": list(self.explanation),
            "key_points": list(self.key_points),
            "example": self.example.to_dict() if self.example else None,
            "formula": self.formula.to_dict() if self.formula else None,
            "quotations": [item.to_dict() for item in self.quotations],
            "source_ids": list(self.source_ids),
            "finding_ids": list(self.finding_ids),
            "limited_research_coverage": self.limited_research_coverage,
        }


@dataclass(frozen=True, slots=True)
class ConceptSummary:
    """Deterministic summary for a blueprint item not expanded by AI."""

    blueprint_ref: str
    summary: str
    source_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "blueprint_ref": self.blueprint_ref,
            "summary": self.summary,
            "source_ids": list(self.source_ids),
        }


@dataclass(frozen=True, slots=True)
class FAQ:
    question: str
    answer: str

    def to_dict(self) -> dict[str, Any]:
        return {"question": self.question, "answer": self.answer}


@dataclass(frozen=True, slots=True)
class NotesReference:
    source_id: str
    title: str
    authors: tuple[str, ...] = ()
    publication_date: str = ""
    doi: str = ""
    url: str = ""
    used_in: tuple[str, ...] = ()
    citation_number: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "citation_number": self.citation_number,
            "source_id": self.source_id,
            "title": self.title,
            "authors": list(self.authors),
            "publication_date": self.publication_date,
            "doi": self.doi,
            "url": self.url,
            "used_in": list(self.used_in),
        }


@dataclass(frozen=True, slots=True)
class GenerationMeta:
    provider: str = ""
    model: str = ""
    ai_requests: int = 0
    corrective_attempts: int = 0
    sections_generated: int = 0
    sections_failed: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "ai_requests": self.ai_requests,
            "corrective_attempts": self.corrective_attempts,
            "sections_generated": self.sections_generated,
            "sections_failed": self.sections_failed,
        }


@dataclass(frozen=True, slots=True)
class ValidationCheck:
    name: str
    passed: bool
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail}


@dataclass(frozen=True, slots=True)
class NotesValidationSummary:
    checks: tuple[ValidationCheck, ...] = ()
    passed: bool = False
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "checks": [check.to_dict() for check in self.checks],
            "passed": self.passed,
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True, slots=True)
class StudyNotes:
    schema_version: str
    subject: str
    topic: str
    interpreted_topic: str
    generated_at: str
    introduction: str
    learning_objectives: tuple[str, ...] = ()
    prerequisites: tuple[str, ...] = ()
    sections: tuple[NoteSection, ...] = ()
    concept_summaries: tuple[ConceptSummary, ...] = ()
    diagrams: tuple[Diagram, ...] = ()
    complexity_notes: tuple[str, ...] = ()
    references: tuple[NotesReference, ...] = ()
    faqs: tuple[FAQ, ...] = ()
    viva_questions: tuple[str, ...] = ()
    research_source_ids: tuple[str, ...] = ()
    validation: NotesValidationSummary = field(
        default_factory=lambda: NotesValidationSummary((), False, ())
    )
    generation: GenerationMeta = field(default_factory=GenerationMeta)

    @property
    def section_ids(self) -> tuple[str, ...]:
        return tuple(section.section_id for section in self.sections)

    def covered_blueprint_refs(self) -> tuple[str, ...]:
        refs: list[str] = []
        for section in self.sections:
            refs.extend(section.covered_refs)
        refs.extend(summary.blueprint_ref for summary in self.concept_summaries)
        return tuple(refs)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "subject": self.subject,
            "topic": self.topic,
            "interpreted_topic": self.interpreted_topic,
            "generated_at": self.generated_at,
            "introduction": self.introduction,
            "learning_objectives": list(self.learning_objectives),
            "prerequisites": list(self.prerequisites),
            "sections": [section.to_dict() for section in self.sections],
            "concept_summaries": [summary.to_dict() for summary in self.concept_summaries],
            "diagrams": [diagram.to_dict() for diagram in self.diagrams],
            "complexity_notes": list(self.complexity_notes),
            "references": [reference.to_dict() for reference in self.references],
            "faqs": [faq.to_dict() for faq in self.faqs],
            "viva_questions": list(self.viva_questions),
            "research_source_ids": list(self.research_source_ids),
            "validation": self.validation.to_dict(),
            "generation": self.generation.to_dict(),
        }
