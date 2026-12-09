"""Typed models for Phase 7 Stage 2B knowledge maps.

The models are intentionally small and JSON-friendly. They describe academic
concepts and relationships; they do not map topics to diagrams and they do not
replace the Phase 3 TopicAnalysis schema.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SCHEMA_VERSION = "1.0.0"

EVIDENCE_STATUSES: tuple[str, ...] = (
    "confirmed_project_content",
    "supported_by_multiple_sources",
    "inferred_relationship",
    "proposed_additional_coverage",
    "insufficient_evidence",
)

RELATION_TYPES: tuple[str, ...] = (
    "prerequisite",
    "depends_on",
    "part_of",
    "has_part",
    "related_to",
    "contrasts_with",
    "uses",
    "used_by",
    "implements",
    "example_of",
    "applies_to",
    "specializes",
    "generalizes",
    "cross_subject_equivalent",
)

VISUAL_FAMILIES: tuple[str, ...] = (
    "hierarchy_tree",
    "call_tree",
    "call_stack_frames",
    "step_trace",
    "state_transition",
    "flowchart_process",
    "timeline_sequence",
    "data_structure_layout",
    "memory_layout",
    "input_output_transform",
    "before_after_comparison",
    "comparison_matrix",
    "relationship_graph",
    "component_diagram",
    "layered_architecture",
    "decision_tree",
    "chart_plot",
    "table",
    "none",
)


def _as_tuple(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, tuple):
        return tuple(str(item) for item in value)
    if isinstance(value, list):
        return tuple(str(item) for item in value)
    if isinstance(value, str):
        text = value.strip()
        return (text,) if text else ()
    return tuple(str(value))


@dataclass(frozen=True, slots=True)
class EvidenceItem:
    source: str
    kind: str
    note: str = ""
    status: str = "supported_by_multiple_sources"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvidenceItem":
        return cls(
            source=str(data.get("source", "")),
            kind=str(data.get("kind", "")),
            note=str(data.get("note", "")),
            status=str(data.get("status", "supported_by_multiple_sources")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "kind": self.kind,
            "note": self.note,
            "status": self.status,
        }


@dataclass(frozen=True, slots=True)
class Relationship:
    target_id: str
    relation_type: str
    note: str = ""
    evidence_status: str = "supported_by_multiple_sources"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Relationship":
        return cls(
            target_id=str(data.get("target_id", "")),
            relation_type=str(data.get("relation_type", "")),
            note=str(data.get("note", "")),
            evidence_status=str(data.get("evidence_status", "supported_by_multiple_sources")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_id": self.target_id,
            "relation_type": self.relation_type,
            "note": self.note,
            "evidence_status": self.evidence_status,
        }


@dataclass(frozen=True, slots=True)
class VisualRelationship:
    family: str
    purpose: str
    entities: tuple[str, ...] = ()
    relationship: str = ""
    sequence_or_direction: str = ""
    accuracy_requirements: tuple[str, ...] = ()
    misleading_when: tuple[str, ...] = ()
    evidence_status: str = "supported_by_multiple_sources"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VisualRelationship":
        return cls(
            family=str(data.get("family", "")),
            purpose=str(data.get("purpose", "")),
            entities=_as_tuple(data.get("entities")),
            relationship=str(data.get("relationship", "")),
            sequence_or_direction=str(data.get("sequence_or_direction", "")),
            accuracy_requirements=_as_tuple(data.get("accuracy_requirements")),
            misleading_when=_as_tuple(data.get("misleading_when")),
            evidence_status=str(data.get("evidence_status", "supported_by_multiple_sources")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "family": self.family,
            "purpose": self.purpose,
            "entities": list(self.entities),
            "relationship": self.relationship,
            "sequence_or_direction": self.sequence_or_direction,
            "accuracy_requirements": list(self.accuracy_requirements),
            "misleading_when": list(self.misleading_when),
            "evidence_status": self.evidence_status,
        }


@dataclass(frozen=True, slots=True)
class Concept:
    concept_id: str
    subject_id: str
    name: str
    definition: str
    alternative_names: tuple[str, ...] = ()
    fundamental_principles: tuple[str, ...] = ()
    parent_concept: str = ""
    sub_concepts: tuple[str, ...] = ()
    related_concepts: tuple[Relationship, ...] = ()
    prerequisites: tuple[str, ...] = ()
    dependents: tuple[str, ...] = ()
    internal_components: tuple[str, ...] = ()
    key_relationships: tuple[str, ...] = ()
    processes: tuple[str, ...] = ()
    inputs: tuple[str, ...] = ()
    outputs: tuple[str, ...] = ()
    examples: tuple[str, ...] = ()
    common_misconceptions: tuple[str, ...] = ()
    teaching_approaches: tuple[str, ...] = ()
    visual_relationships: tuple[VisualRelationship, ...] = ()
    evidence: tuple[EvidenceItem, ...] = ()
    confidence: str = "supported_by_multiple_sources"
    coverage_limitations: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Concept":
        return cls(
            concept_id=str(data.get("concept_id", "")),
            subject_id=str(data.get("subject_id", "")),
            name=str(data.get("name", "")),
            definition=str(data.get("definition", "")),
            alternative_names=_as_tuple(data.get("alternative_names")),
            fundamental_principles=_as_tuple(data.get("fundamental_principles")),
            parent_concept=str(data.get("parent_concept", "")),
            sub_concepts=_as_tuple(data.get("sub_concepts")),
            related_concepts=tuple(Relationship.from_dict(item) for item in data.get("related_concepts", []) or []),
            prerequisites=_as_tuple(data.get("prerequisites")),
            dependents=_as_tuple(data.get("dependents")),
            internal_components=_as_tuple(data.get("internal_components")),
            key_relationships=_as_tuple(data.get("key_relationships")),
            processes=_as_tuple(data.get("processes")),
            inputs=_as_tuple(data.get("inputs")),
            outputs=_as_tuple(data.get("outputs")),
            examples=_as_tuple(data.get("examples")),
            common_misconceptions=_as_tuple(data.get("common_misconceptions")),
            teaching_approaches=_as_tuple(data.get("teaching_approaches")),
            visual_relationships=tuple(
                VisualRelationship.from_dict(item) for item in data.get("visual_relationships", []) or []
            ),
            evidence=tuple(EvidenceItem.from_dict(item) for item in data.get("evidence", []) or []),
            confidence=str(data.get("confidence", "supported_by_multiple_sources")),
            coverage_limitations=_as_tuple(data.get("coverage_limitations")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "concept_id": self.concept_id,
            "subject_id": self.subject_id,
            "name": self.name,
            "definition": self.definition,
            "alternative_names": list(self.alternative_names),
            "fundamental_principles": list(self.fundamental_principles),
            "parent_concept": self.parent_concept,
            "sub_concepts": list(self.sub_concepts),
            "related_concepts": [item.to_dict() for item in self.related_concepts],
            "prerequisites": list(self.prerequisites),
            "dependents": list(self.dependents),
            "internal_components": list(self.internal_components),
            "key_relationships": list(self.key_relationships),
            "processes": list(self.processes),
            "inputs": list(self.inputs),
            "outputs": list(self.outputs),
            "examples": list(self.examples),
            "common_misconceptions": list(self.common_misconceptions),
            "teaching_approaches": list(self.teaching_approaches),
            "visual_relationships": [item.to_dict() for item in self.visual_relationships],
            "evidence": [item.to_dict() for item in self.evidence],
            "confidence": self.confidence,
            "coverage_limitations": list(self.coverage_limitations),
        }


@dataclass(frozen=True, slots=True)
class KnowledgeMap:
    schema_version: str
    subject_id: str
    subject_name: str
    description: str
    coverage_notes: tuple[str, ...] = ()
    concepts: tuple[Concept, ...] = ()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "KnowledgeMap":
        return cls(
            schema_version=str(data.get("schema_version", "")),
            subject_id=str(data.get("subject_id", "")),
            subject_name=str(data.get("subject_name", "")),
            description=str(data.get("description", "")),
            coverage_notes=_as_tuple(data.get("coverage_notes")),
            concepts=tuple(Concept.from_dict(item) for item in data.get("concepts", []) or []),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "subject_id": self.subject_id,
            "subject_name": self.subject_name,
            "description": self.description,
            "coverage_notes": list(self.coverage_notes),
            "concepts": [item.to_dict() for item in self.concepts],
        }
