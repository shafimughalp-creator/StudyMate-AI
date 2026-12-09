"""Validation of visualization specs against the originating blueprint."""

from __future__ import annotations

import re

from studymate.analysis.models import TopicAnalysis
from studymate.visualization.errors import VisualizationValidationError
from studymate.visualization.models import (
    EDGE_RELATIONS,
    NODE_ROLES,
    SPEC_STATUSES,
    VisualizationSpec,
    VisualValidationCheck,
)

MAX_NODES = 20
MAX_EDGES = 30
MAX_LABEL_CHARS = 80

_UNSAFE_DOT = re.compile(r"\b(?:image|href|shapefile)\s*=", re.IGNORECASE)


def _known_refs(blueprint: TopicAnalysis) -> set[str]:
    refs = {blueprint.original_topic}
    refs |= {concept.name for concept in blueprint.core_concepts}
    refs |= {subtopic.title for subtopic in blueprint.subtopics}
    refs |= {prerequisite.concept for prerequisite in blueprint.prerequisites}
    refs |= {step.concept for step in blueprint.learning_sequence}
    return refs


def _unique_sequence(blueprint: TopicAnalysis) -> list[str]:
    sequence: list[str] = []
    for step in blueprint.learning_sequence:
        label = step.concept.strip()
        if label and label not in sequence:
            sequence.append(label)
    return sequence


def _edge_is_supported(edge, nodes_by_id, blueprint: TopicAnalysis) -> bool:  # noqa: ANN001
    source = nodes_by_id.get(edge.source_id)
    target = nodes_by_id.get(edge.target_id)
    if source is None or target is None:
        return False
    if edge.relation == "contains":
        return source.role == "topic" and target.role in {"concept", "subtopic", "prerequisite", "step"}
    if edge.relation == "sequence":
        sequence = _unique_sequence(blueprint)
        return any(
            first == source.blueprint_ref and second == target.blueprint_ref
            for first, second in zip(sequence, sequence[1:])
        )
    if edge.relation == "prerequisite":
        # The Phase 3 Prerequisite model has no dependent reference, so no
        # prerequisite edge can be justified from the blueprint.
        return False
    return False


def _dot_is_valid(spec: VisualizationSpec) -> bool:
    dot = spec.dot_source
    if dot.count("{") != 1 or dot.count("}") != 1:
        return False
    if dot.count("->") != len(spec.edges):
        return False
    if _UNSAFE_DOT.search(dot) or "label=<" in dot:
        return False
    for edge in spec.edges:
        if f'"{edge.source_id}" -> "{edge.target_id}"' not in dot:
            return False
    for node in spec.nodes:
        if f'"{node.node_id}" [' not in dot:
            return False
    return True


def validate_spec(
    spec: VisualizationSpec, blueprint: TopicAnalysis
) -> tuple[VisualValidationCheck, ...]:
    """Return all checks; raise when any hard check fails."""
    checks: list[VisualValidationCheck] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        checks.append(VisualValidationCheck(name=name, passed=bool(condition), detail=detail))

    nodes_by_id = {node.node_id: node for node in spec.nodes}
    known_refs = _known_refs(blueprint)

    check("status_valid", spec.status in SPEC_STATUSES, spec.status)
    check("title_present", bool(spec.title.strip()))
    check("caption_present", bool(spec.caption.strip()))
    check("alt_text_present", bool(spec.alt_text.strip()))
    check("node_ids_unique", len(nodes_by_id) == len(spec.nodes))
    check("node_roles_valid", all(node.role in NODE_ROLES for node in spec.nodes))
    check(
        "nodes_reference_blueprint",
        all(node.blueprint_ref in known_refs for node in spec.nodes),
        ", ".join(sorted({node.blueprint_ref for node in spec.nodes if node.blueprint_ref not in known_refs}))[:200],
    )
    check(
        "labels_bounded",
        all(0 < len(node.label) <= MAX_LABEL_CHARS for node in spec.nodes),
    )
    check("node_cap", len(spec.nodes) <= MAX_NODES, str(len(spec.nodes)))
    check("edge_cap", len(spec.edges) <= MAX_EDGES, str(len(spec.edges)))
    check(
        "edge_endpoints_exist",
        all(edge.source_id in nodes_by_id and edge.target_id in nodes_by_id for edge in spec.edges),
    )
    check("edge_relations_valid", all(edge.relation in EDGE_RELATIONS for edge in spec.edges))
    check("no_self_loops", all(edge.source_id != edge.target_id for edge in spec.edges))
    check(
        "edges_are_blueprint_supported",
        all(_edge_is_supported(edge, nodes_by_id, blueprint) for edge in spec.edges),
    )
    check("dot_structure_valid", _dot_is_valid(spec))

    failed = [item.name for item in checks if not item.passed]
    if failed:
        raise VisualizationValidationError(
            f"Diagram {spec.diagram_id!r} failed validation: " + ", ".join(failed)
        )
    return tuple(checks)
