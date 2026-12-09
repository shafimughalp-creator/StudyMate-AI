"""Deterministic educational diagrams rendered as Graphviz DOT.

Only relationships established by the Phase 3 blueprint are drawn:
- learning-sequence edges between consecutive sequence entries,
- prerequisite concepts marked as dashed nodes when they are blueprint concepts.

No chaining and no invented dependencies. Fewer (or zero) edges are correct when
the blueprint establishes fewer relationships.
"""

from __future__ import annotations

from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis
from studymate.notes.models import Diagram

NODE_STYLE = 'node [shape=box, style="rounded,filled", fillcolor="#1e1c1a", fontcolor="#f0ede8", color="#2e2b28"];'
SEQUENCE_EDGE = ' [color="#c5ff41"]'
PREREQUISITE_STYLE = ' [style="dashed,rounded", color="#f46c38"]'


@dataclass(frozen=True, slots=True)
class DiagramPlan:
    kind: str
    caption: str
    nodes: tuple[str, ...]
    edges: tuple[tuple[str, str], ...] = ()
    prerequisite_nodes: tuple[str, ...] = ()


def _escape(label: str) -> str:
    return (
        str(label)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", " ")
        .replace("\n", " ")
    )


def plan_concept_map(blueprint: TopicAnalysis) -> DiagramPlan:
    return DiagramPlan(
        kind="concept_map",
        caption="Core concepts in this topic",
        nodes=tuple(concept.name for concept in blueprint.core_concepts),
    )


def plan_learning_path(blueprint: TopicAnalysis) -> DiagramPlan:
    known = [concept.name for concept in blueprint.core_concepts]
    known_set = set(known)
    sequence = [step.concept for step in blueprint.learning_sequence]

    edges: list[tuple[str, str]] = []
    for first, second in zip(sequence, sequence[1:]):
        if first in known_set and second in known_set and first != second:
            if (first, second) not in edges:
                edges.append((first, second))

    connected = {name for edge in edges for name in edge}
    prerequisite_nodes = tuple(
        dict.fromkeys(
            prerequisite.concept
            for prerequisite in blueprint.prerequisites
            if prerequisite.concept in known_set and prerequisite.concept not in connected
        )
    )

    return DiagramPlan(
        kind="learning_path",
        caption=(
            "Learning sequence (solid arrows) and prerequisite concepts (dashed nodes)"
            if edges
            else "Concepts in the blueprint (no learning-sequence edges were established)"
        ),
        nodes=tuple(known),
        edges=tuple(edges),
        prerequisite_nodes=prerequisite_nodes,
    )


def render_dot(plan: DiagramPlan) -> str:
    lines = [f"digraph {plan.kind} {{", "  rankdir=LR;", f"  {NODE_STYLE}"]
    for node in plan.nodes:
        if node in plan.prerequisite_nodes:
            lines.append(f'  "{_escape(node)}"{PREREQUISITE_STYLE};')
        else:
            lines.append(f'  "{_escape(node)}";')
    for first, second in plan.edges:
        lines.append(f'  "{_escape(first)}" -> "{_escape(second)}"{SEQUENCE_EDGE};')
    lines.append("}")
    return "\n".join(lines)


def build_diagrams(blueprint: TopicAnalysis) -> tuple[Diagram, ...]:
    """Build the planned diagrams; record failures instead of hiding them."""
    if len(blueprint.core_concepts) < 2:
        return ()
    diagrams: list[Diagram] = []
    for plan in (plan_concept_map(blueprint), plan_learning_path(blueprint)):
        try:
            dot = render_dot(plan)
            diagrams.append(
                Diagram(
                    diagram_id=plan.kind,
                    caption=plan.caption,
                    kind=plan.kind,
                    dot_source=dot,
                    status="generated",
                )
            )
        except Exception as exc:  # defensive: record, never crash the notes
            diagrams.append(
                Diagram(
                    diagram_id=plan.kind,
                    caption=plan.caption,
                    kind=plan.kind,
                    dot_source="",
                    status="failed",
                    error=str(exc)[:200],
                )
            )
    return tuple(diagrams)


def validate_diagram(diagram: Diagram, blueprint: TopicAnalysis) -> bool:
    """Validate every node and edge against its originating blueprint data."""
    if diagram.status == "failed":
        return True  # an explicit failure is honest, not a validity claim
    if diagram.kind == "concept_map":
        plan = plan_concept_map(blueprint)
    elif diagram.kind == "learning_path":
        plan = plan_learning_path(blueprint)
    else:
        return False
    if diagram.dot_source != render_dot(plan):
        return False
    if diagram.dot_source.count("{") != 1 or diagram.dot_source.count("}") != 1:
        return False
    if diagram.dot_source.count("->") != len(plan.edges):
        return False
    for first, second in plan.edges:
        if f'"{_escape(first)}" -> "{_escape(second)}"' not in diagram.dot_source:
            return False
    return True
