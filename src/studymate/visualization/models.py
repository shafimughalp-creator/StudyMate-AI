"""Typed, immutable models for Phase 6 visual learning."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

VISUAL_SCHEMA_VERSION = "1.0.0"
NODE_ROLES: tuple[str, ...] = ("topic", "concept", "subtopic", "prerequisite", "step")
EDGE_RELATIONS: tuple[str, ...] = ("contains", "sequence", "prerequisite")
SPEC_STATUSES: tuple[str, ...] = ("generated", "failed")

EXPERIENCE_KINDS: tuple[str, ...] = ("graphviz", "html_svg", "fallback_text")
INTERACTION_MODES: tuple[str, ...] = ("none", "inspect", "step", "simulate")


@dataclass(frozen=True, slots=True)
class VisualNode:
    node_id: str
    label: str
    role: str
    blueprint_ref: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "label": self.label,
            "role": self.role,
            "blueprint_ref": self.blueprint_ref,
        }


@dataclass(frozen=True, slots=True)
class VisualEdge:
    source_id: str
    target_id: str
    relation: str
    blueprint_ref: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "relation": self.relation,
            "blueprint_ref": self.blueprint_ref,
        }


@dataclass(frozen=True, slots=True)
class VisualValidationCheck:
    name: str
    passed: bool
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail}


@dataclass(frozen=True, slots=True)
class VisualizationValidationSummary:
    checks: tuple[VisualValidationCheck, ...] = ()
    passed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "checks": [check.to_dict() for check in self.checks],
            "passed": self.passed,
        }


@dataclass(frozen=True, slots=True)
class VisualizationSpec:
    diagram_id: str
    kind: str
    title: str
    caption: str
    alt_text: str
    layout: str
    nodes: tuple[VisualNode, ...] = ()
    edges: tuple[VisualEdge, ...] = ()
    dot_source: str = ""
    status: str = "generated"
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "diagram_id": self.diagram_id,
            "kind": self.kind,
            "title": self.title,
            "caption": self.caption,
            "alt_text": self.alt_text,
            "layout": self.layout,
            "nodes": [node.to_dict() for node in self.nodes],
            "edges": [edge.to_dict() for edge in self.edges],
            "dot_source": self.dot_source,
            "status": self.status,
            "error": self.error,
        }


@dataclass(frozen=True, slots=True)
class VisualStep:
    step_id: str
    title: str
    explanation: str
    state: dict[str, Any] = field(default_factory=dict)
    focus_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_id": self.step_id,
            "title": self.title,
            "explanation": self.explanation,
            "state": dict(self.state),
            "focus_ids": list(self.focus_ids),
        }


@dataclass(frozen=True, slots=True)
class VisualControl:
    kind: str
    label: str
    enabled: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "label": self.label, "enabled": self.enabled}


@dataclass(frozen=True, slots=True)
class VisualExperienceSpec:
    experience_id: str
    subject: str
    topic: str
    kind: str  # graphviz|html_svg|fallback_text
    title: str
    caption: str
    alt_text: str
    textual_outline: str
    interaction_mode: str = "none"
    controls: tuple[VisualControl, ...] = ()
    steps: tuple[VisualStep, ...] = ()
    payload: dict[str, Any] = field(default_factory=dict)
    renderer: str = ""
    fallback_reason: str = ""
    status: str = "generated"
    error: str = ""
    dot_source: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "experience_id": self.experience_id,
            "subject": self.subject,
            "topic": self.topic,
            "kind": self.kind,
            "title": self.title,
            "caption": self.caption,
            "alt_text": self.alt_text,
            "textual_outline": self.textual_outline,
            "interaction_mode": self.interaction_mode,
            "controls": [c.to_dict() for c in self.controls],
            "steps": [s.to_dict() for s in self.steps],
            "payload": dict(self.payload),
            "renderer": self.renderer,
            "fallback_reason": self.fallback_reason,
            "status": self.status,
            "error": self.error,
            "dot_source": self.dot_source,
        }


@dataclass(frozen=True, slots=True)
class VisualLearningResult:
    schema_version: str
    subject: str
    topic: str
    generated_at: str
    specs: tuple[VisualizationSpec, ...] = ()
    selection_reasons: tuple[str, ...] = ()
    validation: VisualizationValidationSummary = field(
        default_factory=lambda: VisualizationValidationSummary((), False)
    )
    experiences: tuple[VisualExperienceSpec, ...] = ()

    @property
    def generated_specs(self) -> tuple[VisualizationSpec, ...]:
        return tuple(spec for spec in self.specs if spec.status == "generated")

    @property
    def generated_experiences(self) -> tuple[VisualExperienceSpec, ...]:
        return tuple(exp for exp in self.experiences if exp.status == "generated")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "subject": self.subject,
            "topic": self.topic,
            "generated_at": self.generated_at,
            "specs": [spec.to_dict() for spec in self.specs],
            "selection_reasons": list(self.selection_reasons),
            "validation": self.validation.to_dict(),
            "experiences": [exp.to_dict() for exp in self.experiences],
        }
