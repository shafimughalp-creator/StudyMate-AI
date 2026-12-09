"""Typed data models for the Phase 3 topic analysis engine.

The models mirror the strict ``topic_analysis`` JSON Schema exactly. Every
nested record is immutable and every collection is a tuple so a validated
analysis cannot be mutated accidentally.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SCHEMA_VERSION = "1.0.0"

SCOPE_IN_SCOPE = "in_scope"
SCOPE_AMBIGUOUS = "ambiguous"
SCOPE_OUT_OF_SCOPE = "out_of_scope"
SCOPE_STATUSES: tuple[str, ...] = (SCOPE_IN_SCOPE, SCOPE_AMBIGUOUS, SCOPE_OUT_OF_SCOPE)

DEPTH_FOUNDATIONAL = "foundational"
DEPTH_INTERMEDIATE = "intermediate"
DEPTH_ADVANCED = "advanced"
ACADEMIC_DEPTH_LEVELS: tuple[str, ...] = (DEPTH_FOUNDATIONAL, DEPTH_INTERMEDIATE, DEPTH_ADVANCED)


@dataclass(frozen=True, slots=True)
class CoreConcept:
    name: str
    description: str
    importance: str

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "description": self.description, "importance": self.importance}


@dataclass(frozen=True, slots=True)
class Subtopic:
    title: str
    description: str
    learning_goal: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "description": self.description,
            "learning_goal": self.learning_goal,
        }


@dataclass(frozen=True, slots=True)
class Prerequisite:
    concept: str
    why_needed: str

    def to_dict(self) -> dict[str, Any]:
        return {"concept": self.concept, "why_needed": self.why_needed}


@dataclass(frozen=True, slots=True)
class LearningStep:
    """One ordered step; array order is the learning order."""

    concept: str
    rationale: str

    def to_dict(self) -> dict[str, Any]:
        return {"concept": self.concept, "rationale": self.rationale}


@dataclass(frozen=True, slots=True)
class AcademicDepth:
    level: str
    rationale: str
    exam_focus: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "rationale": self.rationale,
            "exam_focus": list(self.exam_focus),
        }


@dataclass(frozen=True, slots=True)
class LearningExample:
    kind: str
    description: str

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "description": self.description}


@dataclass(frozen=True, slots=True)
class TechnicalContent:
    mathematical: tuple[str, ...] = ()
    algorithmic: tuple[str, ...] = ()
    programming: tuple[str, ...] = ()

    def is_empty(self) -> bool:
        return not (self.mathematical or self.algorithmic or self.programming)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mathematical": list(self.mathematical),
            "algorithmic": list(self.algorithmic),
            "programming": list(self.programming),
        }


@dataclass(frozen=True, slots=True)
class Ambiguity:
    is_ambiguous: bool
    notes: str
    alternative_interpretations: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_ambiguous": self.is_ambiguous,
            "notes": self.notes,
            "alternative_interpretations": list(self.alternative_interpretations),
        }


@dataclass(frozen=True, slots=True)
class TopicAnalysis:
    """Validated topic analysis for one subject/topic pair."""

    schema_version: str
    subject: str
    original_topic: str
    interpreted_topic: str
    scope_status: str
    scope_notes: str
    topic_summary: str
    academic_scope: str
    learning_objectives: tuple[str, ...] = ()
    core_concepts: tuple[CoreConcept, ...] = ()
    learning_sequence: tuple[LearningStep, ...] = ()
    academic_depth: AcademicDepth | None = None
    boundaries: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    ambiguity: Ambiguity = field(default_factory=lambda: Ambiguity(False, "", ()))
    subtopics: tuple[Subtopic, ...] = ()
    prerequisites: tuple[Prerequisite, ...] = ()
    relevant_examples: tuple[LearningExample, ...] = ()
    recommended_visualisations: tuple[str, ...] = ()
    technical_content: TechnicalContent = field(default_factory=TechnicalContent)
    exam_focus: tuple[str, ...] = ()

    @property
    def is_in_scope(self) -> bool:
        return self.scope_status == SCOPE_IN_SCOPE

    @property
    def is_ambiguous(self) -> bool:
        return self.scope_status == SCOPE_AMBIGUOUS

    @property
    def is_out_of_scope(self) -> bool:
        return self.scope_status == SCOPE_OUT_OF_SCOPE

    def to_dict(self) -> dict[str, Any]:
        """Serialise to the same nested shape produced by the schema."""
        return {
            "schema_version": self.schema_version,
            "subject": self.subject,
            "original_topic": self.original_topic,
            "interpreted_topic": self.interpreted_topic,
            "scope_status": self.scope_status,
            "scope_notes": self.scope_notes,
            "topic_summary": self.topic_summary,
            "academic_scope": self.academic_scope,
            "learning_objectives": list(self.learning_objectives),
            "core_concepts": [item.to_dict() for item in self.core_concepts],
            "learning_sequence": [item.to_dict() for item in self.learning_sequence],
            "academic_depth": self.academic_depth.to_dict() if self.academic_depth else None,
            "boundaries": list(self.boundaries),
            "assumptions": list(self.assumptions),
            "ambiguity": self.ambiguity.to_dict(),
            "subtopics": [item.to_dict() for item in self.subtopics],
            "prerequisites": [item.to_dict() for item in self.prerequisites],
            "relevant_examples": [item.to_dict() for item in self.relevant_examples],
            "recommended_visualisations": list(self.recommended_visualisations),
            "technical_content": self.technical_content.to_dict(),
            "exam_focus": list(self.exam_focus),
        }
