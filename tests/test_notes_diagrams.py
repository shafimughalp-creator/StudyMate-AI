"""Tests for deterministic DOT diagram generation and validation."""

from __future__ import annotations

from dataclasses import replace

from _notes_data import blueprint
from studymate.analysis.models import CoreConcept, LearningStep, Prerequisite
from studymate.notes.diagrams import build_diagrams, plan_learning_path, render_dot, validate_diagram


def _by_kind(diagrams, kind):
    return [diagram for diagram in diagrams if diagram.kind == kind][0]


def test_concept_map_contains_only_blueprint_concepts() -> None:
    topic = blueprint()
    diagrams = build_diagrams(topic)
    concept_map = _by_kind(diagrams, "concept_map")
    assert concept_map.status == "generated"
    assert "->" not in concept_map.dot_source
    for concept in topic.core_concepts:
        assert concept.name in concept_map.dot_source


def test_learning_path_edges_come_only_from_sequence_pairs() -> None:
    topic = replace(
        blueprint(),
        learning_sequence=(
            LearningStep("Ordering invariant", "First."),
            LearningStep("In-order traversal", "Second."),
        ),
    )
    plan = plan_learning_path(topic)
    assert plan.edges == (("Ordering invariant", "In-order traversal"),)
    assert '"Ordering invariant" -> "In-order traversal"' in render_dot(plan)


def test_no_chaining_is_invented():
    topic = replace(
        blueprint(),
        core_concepts=(
            CoreConcept("Alpha", "A", "Core"),
            CoreConcept("Beta", "B", "Core"),
            CoreConcept("Gamma", "C", "Core"),
        ),
        learning_sequence=(LearningStep("Alpha", "Only one step."),),
    )
    plan = plan_learning_path(topic)
    assert plan.edges == ()


def test_sequence_entries_outside_core_concepts_are_not_drawn() -> None:
    topic = replace(
        blueprint(),
        learning_sequence=(
            LearningStep("Not a concept", "First."),
            LearningStep("In-order traversal", "Second."),
        ),
    )
    assert plan_learning_path(topic).edges == ()


def test_prerequisite_concept_is_a_dashed_node_without_an_edge() -> None:
    topic = replace(
        blueprint(),
        prerequisites=(Prerequisite("Ordering invariant", "Needed first."),),
        learning_sequence=(LearningStep("In-order traversal", "Only step."),),
    )
    plan = plan_learning_path(topic)
    assert "Ordering invariant" in plan.prerequisite_nodes
    dot = render_dot(plan)
    assert "Ordering invariant" in dot
    assert "dashed" in dot
    assert "->" not in dot


def test_prerequisite_not_matching_a_concept_is_omitted() -> None:
    topic = replace(
        blueprint(),
        prerequisites=(Prerequisite("Big-O notation", "Background."),),
        learning_sequence=(),
    )
    plan = plan_learning_path(topic)
    assert "Big-O notation" not in render_dot(plan)


def test_zero_edge_diagram_is_valid() -> None:
    topic = replace(blueprint(), learning_sequence=())
    diagrams = build_diagrams(topic)
    learning = _by_kind(diagrams, "learning_path")
    assert learning.status == "generated"
    assert validate_diagram(learning, topic) is True


def test_all_generated_diagrams_validate_against_the_blueprint() -> None:
    topic = blueprint()
    for diagram in build_diagrams(topic):
        assert validate_diagram(diagram, topic) is True


def test_tampered_diagram_is_rejected() -> None:
    topic = blueprint()
    diagram = _by_kind(build_diagrams(topic), "concept_map")
    tampered = replace(diagram, dot_source=diagram.dot_source.replace("}", '"Invented" -> "Edge";\n}'))
    assert validate_diagram(tampered, topic) is False


def test_labels_with_quotes_are_escaped() -> None:
    topic = replace(
        blueprint(),
        core_concepts=(
            CoreConcept('Alpha "quoted"', "A", "Core"),
            CoreConcept("Beta", "B", "Core"),
        ),
    )
    diagram = build_diagrams(topic)[0]
    assert '\\"quoted\\"' in diagram.dot_source
    assert validate_diagram(diagram, topic) is True


def test_fewer_than_two_concepts_yields_no_diagrams() -> None:
    topic = replace(blueprint(), core_concepts=(CoreConcept("Only", "One", "Core"),))
    assert build_diagrams(topic) == ()
