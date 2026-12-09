"""Deterministic diagram plan builders for Phase 6.

Every node and edge is derived from the Phase 3 blueprint. No relationship is
invented: concepts are connected to the topic, not to subtopics, because the
blueprint does not define that grouping.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis
from studymate.visualization.profiles import SubjectVisualProfile

MAX_HIERARCHY_NODES = 20
MAX_SEQUENCE_STEPS = 12
MAX_PREREQUISITE_NODES = 8


MAX_LABEL_CHARS = 80


def _cap_label(label: str, max_chars: int = MAX_LABEL_CHARS) -> str:
    label = " ".join(str(label).split())
    if len(label) <= max_chars:
        return label
    return label[: max_chars - 1].rstrip() + "…"


def _node_id(prefix: str, label: str) -> str:
    digest = hashlib.sha1(f"{prefix}:{label}".casefold().encode("utf-8")).hexdigest()[:8]
    return f"{prefix}-{digest}"


@dataclass(frozen=True, slots=True)
class DiagramPlan:
    kind: str
    title: str
    caption: str
    alt_text: str
    layout: str
    nodes: tuple = ()
    edges: tuple = ()


def plan_hierarchy(blueprint: TopicAnalysis, profile: SubjectVisualProfile) -> DiagramPlan | None:
    """Topic -> subtopics and concepts (containment from the blueprint)."""
    from studymate.visualization.models import VisualEdge, VisualNode

    concepts = blueprint.core_concepts
    if len(concepts) < 2:
        return None

    root = VisualNode(
        node_id=_node_id("topic", blueprint.original_topic),
        label=_cap_label(blueprint.original_topic),
        role="topic",
        blueprint_ref=blueprint.original_topic,
    )
    nodes = [root]
    for subtopic in blueprint.subtopics:
        if len(nodes) >= MAX_HIERARCHY_NODES:
            break
        nodes.append(
            VisualNode(
                node_id=_node_id("subtopic", subtopic.title),
                label=_cap_label(subtopic.title),
                role="subtopic",
                blueprint_ref=subtopic.title,
            )
        )
    for concept in concepts:
        if len(nodes) >= MAX_HIERARCHY_NODES:
            break
        nodes.append(
            VisualNode(
                node_id=_node_id("concept", concept.name),
                label=_cap_label(concept.name),
                role="concept",
                blueprint_ref=concept.name,
            )
        )

    edges = tuple(
        VisualEdge(
            source_id=root.node_id,
            target_id=node.node_id,
            relation="contains",
            blueprint_ref=node.blueprint_ref,
        )
        for node in nodes[1:]
    )
    subtopic_count = sum(1 for node in nodes if node.role == "subtopic")
    concept_count = sum(1 for node in nodes if node.role == "concept")
    return DiagramPlan(
        kind="hierarchy",
        title=profile.hierarchy_title,
        caption=(
            "The topic with its subtopics and core concepts. Concepts are not grouped "
            "under subtopics because the blueprint does not define that grouping."
        ),
        alt_text=(
            f"A hierarchy diagram with the topic at the centre connected to "
            f"{subtopic_count} subtopic(s) and {concept_count} core concept(s)."
        ),
        layout=profile.rankdir,
        nodes=tuple(nodes),
        edges=edges,
    )


def plan_sequence_flow(blueprint: TopicAnalysis, profile: SubjectVisualProfile) -> DiagramPlan | None:
    """Numbered learning sequence as a left-to-right flow."""
    from studymate.visualization.models import VisualEdge, VisualNode

    labels: list[str] = []
    for step in blueprint.learning_sequence:
        label = step.concept.strip()
        if label and label not in labels:
            labels.append(label)
    if len(labels) < 2:
        return None
    labels = labels[:MAX_SEQUENCE_STEPS]

    nodes = tuple(
        VisualNode(
            node_id=_node_id("step", label),
            label=_cap_label(f"{index}. {label}"),
            role="step",
            blueprint_ref=label,
        )
        for index, label in enumerate(labels, start=1)
    )
    edges = tuple(
        VisualEdge(
            source_id=nodes[index].node_id,
            target_id=nodes[index + 1].node_id,
            relation="sequence",
            blueprint_ref=nodes[index + 1].blueprint_ref,
        )
        for index in range(len(nodes) - 1)
    )
    return DiagramPlan(
        kind="sequence_flow",
        title=profile.sequence_title,
        caption="Numbered learning sequence from the blueprint; arrows show its stated order.",
        alt_text=f"A flow of {len(nodes)} numbered learning steps connected in order.",
        layout="LR",
        nodes=nodes,
        edges=edges,
    )


def plan_prerequisite_map(blueprint: TopicAnalysis, profile: SubjectVisualProfile) -> DiagramPlan | None:
    """Prerequisite nodes for the topic; no edges without explicit blueprint support."""
    from studymate.visualization.models import VisualNode

    prerequisites = [item.concept.strip() for item in blueprint.prerequisites if item.concept.strip()]
    if not prerequisites:
        return None
    prerequisites = list(dict.fromkeys(prerequisites))[:MAX_PREREQUISITE_NODES]

    root = VisualNode(
        node_id=_node_id("topic", blueprint.original_topic),
        label=_cap_label(blueprint.original_topic),
        role="topic",
        blueprint_ref=blueprint.original_topic,
    )
    nodes = (root,) + tuple(
        VisualNode(
            node_id=_node_id("prereq", label),
            label=_cap_label(label),
            role="prerequisite",
            blueprint_ref=label,
        )
        for label in prerequisites
    )
    return DiagramPlan(
        kind="prerequisite_map",
        title=profile.prerequisite_title,
        caption=(
            "Prerequisite knowledge for this topic. No arrows are drawn because the "
            "blueprint does not state which concept depends on which prerequisite."
        ),
        alt_text=f"The topic with {len(prerequisites)} prerequisite item(s) shown without dependency arrows.",
        layout="LR",
        nodes=nodes,
        edges=(),
    )
