"""Unit tests for the Phase 3 topic analysis models."""

from __future__ import annotations

from studymate.analysis.models import (
    SCHEMA_VERSION,
    AcademicDepth,
    Ambiguity,
    CoreConcept,
    LearningStep,
    TechnicalContent,
    TopicAnalysis,
)


def _analysis() -> TopicAnalysis:
    return TopicAnalysis(
        schema_version=SCHEMA_VERSION,
        subject="Data Structures",
        original_topic="BST ordering",
        interpreted_topic="BST ordering invariants",
        scope_status="in_scope",
        scope_notes="Relevant.",
        topic_summary="Summary.",
        academic_scope="Scope.",
        learning_objectives=("Objective one",),
        core_concepts=(CoreConcept("Invariant", "Ordering rule.", "Core"),),
        learning_sequence=(LearningStep("Nodes", "Start simple."),),
        academic_depth=AcademicDepth("intermediate", "Needs recursion.", ("Search",)),
        boundaries=("Excludes AVL.",),
        assumptions=("Knows binary trees.",),
        ambiguity=Ambiguity(False, "", ()),
        technical_content=TechnicalContent(algorithmic=("Pseudocode",)),
    )


def test_scope_properties() -> None:
    analysis = _analysis()
    assert analysis.is_in_scope is True
    assert analysis.is_ambiguous is False
    assert analysis.is_out_of_scope is False


def test_to_dict_round_trips_the_nested_shape() -> None:
    data = _analysis().to_dict()
    assert data["schema_version"] == "1.0.0"
    assert data["core_concepts"] == [
        {"name": "Invariant", "description": "Ordering rule.", "importance": "Core"}
    ]
    assert data["learning_sequence"] == [
        {"concept": "Nodes", "rationale": "Start simple."}
    ]
    assert data["academic_depth"] == {
        "level": "intermediate",
        "rationale": "Needs recursion.",
        "exam_focus": ["Search"],
    }
    assert data["technical_content"] == {
        "mathematical": [],
        "algorithmic": ["Pseudocode"],
        "programming": [],
    }


def test_models_are_immutable() -> None:
    concept = CoreConcept("Name", "Description", "Core")
    try:
        concept.name = "Changed"  # type: ignore[misc]
    except Exception:
        pass
    else:
        raise AssertionError("CoreConcept should be frozen")
    assert concept.name == "Name"


def test_technical_content_is_empty_helper() -> None:
    assert TechnicalContent().is_empty() is True
    assert TechnicalContent(programming=("Example",)).is_empty() is False
