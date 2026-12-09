"""Unit and integration tests for the Phase 6 visual learning engine."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone

import pytest

from _phase3_data import valid_in_scope_payload
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.subjects import EXPECTED_SUBJECT_NAMES, get_subject_by_name, load_subjects
from studymate.visualization.builders import (
    plan_hierarchy,
    plan_prerequisite_map,
    plan_sequence_flow,
)
from studymate.visualization.errors import VisualizationInputError, VisualizationValidationError
from studymate.visualization.models import VisualEdge, VisualizationSpec
from studymate.visualization.profiles import all_profiles, profile_for, shape_for_role
from studymate.visualization.renderer import escape_label, outline_for, render_dot, wrap_label
from studymate.visualization.selection import MAX_DIAGRAMS, select_views
from studymate.visualization.service import VisualLearningService
from studymate.visualization.validation import validate_spec

SUBJECTS = load_subjects()


def _blueprint(subject_name: str = "Data Structures", topic: str = "Binary search trees"):
    subject = get_subject_by_name(subject_name, SUBJECTS)
    assert subject is not None
    return validate_topic_analysis(
        valid_in_scope_payload(subject=subject_name, topic=topic),
        subject=subject,
        original_topic=topic,
    )


def _fixed_clock():
    return datetime(2026, 1, 1, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------


def test_all_six_subjects_have_profiles() -> None:
    profiles = all_profiles()
    assert len(profiles) == 6
    assert {profile.subject for profile in profiles} == set(EXPECTED_SUBJECT_NAMES)


def test_profiles_differ_only_in_presentation() -> None:
    ds = profile_for("Data Structures")
    pfa = profile_for("Programming for AI")
    assert ds.rankdir != pfa.rankdir
    assert ds.hierarchy_title != pfa.hierarchy_title
    assert shape_for_role("concept", ds) == "box"
    assert shape_for_role("concept", pfa) == "box"


def test_unknown_subject_gets_a_default_profile() -> None:
    assert profile_for("Unknown Subject").subject == "General"


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------


def test_hierarchy_nodes_match_blueprint_items() -> None:
    blueprint = _blueprint()
    plan = plan_hierarchy(blueprint, profile_for(blueprint.subject))
    assert plan is not None
    refs = {node.blueprint_ref for node in plan.nodes}
    assert blueprint.original_topic in refs
    assert all(concept.name in refs for concept in blueprint.core_concepts)
    assert all(subtopic.title in refs for subtopic in blueprint.subtopics)
    assert all(edge.relation == "contains" for edge in plan.edges)
    assert len(plan.edges) == len(plan.nodes) - 1


def test_hierarchy_requires_two_concepts() -> None:
    blueprint = replace(_blueprint(), core_concepts=())
    assert plan_hierarchy(blueprint, profile_for("Data Structures")) is None


def test_hierarchy_is_capped() -> None:
    from studymate.analysis.models import CoreConcept

    concepts = tuple(CoreConcept(f"Concept {index}", "d", "Core") for index in range(30))
    blueprint = replace(_blueprint(), core_concepts=concepts, subtopics=())
    plan = plan_hierarchy(blueprint, profile_for("Data Structures"))
    assert plan is not None
    assert len(plan.nodes) <= 20


def test_sequence_flow_follows_the_learning_sequence() -> None:
    blueprint = _blueprint()
    plan = plan_sequence_flow(blueprint, profile_for(blueprint.subject))
    assert plan is not None
    sequence = list(dict.fromkeys(step.concept for step in blueprint.learning_sequence))
    assert [node.blueprint_ref for node in plan.nodes] == sequence[:12]
    assert all(edge.relation == "sequence" for edge in plan.edges)
    assert len(plan.edges) == len(plan.nodes) - 1


def test_sequence_flow_requires_two_steps() -> None:
    blueprint = replace(_blueprint(), learning_sequence=())
    assert plan_sequence_flow(blueprint, profile_for("Data Structures")) is None


def test_prerequisite_map_never_invents_edges() -> None:
    blueprint = _blueprint()
    plan = plan_prerequisite_map(blueprint, profile_for(blueprint.subject))
    assert plan is not None
    assert plan.edges == ()
    assert {node.blueprint_ref for node in plan.nodes[1:]} == {
        item.concept for item in blueprint.prerequisites
    }


def test_prerequisite_map_absent_without_prerequisites() -> None:
    blueprint = replace(_blueprint(), prerequisites=())
    assert plan_prerequisite_map(blueprint, profile_for("Data Structures")) is None


# ---------------------------------------------------------------------------
# Renderer
# ---------------------------------------------------------------------------


def test_escape_label_handles_quotes_backslashes_and_newlines() -> None:
    escaped = escape_label('alpha "quoted" \\ beta\nline')
    assert '\\"quoted\\"' in escaped
    assert "\\\\" in escaped
    assert "\n" not in escaped


def test_wrap_label_breaks_on_word_boundaries() -> None:
    wrapped = wrap_label(
        "A very long academic concept name that should wrap across lines cleanly", max_chars=25
    )
    assert "\\n" in wrapped
    for line in wrapped.split("\\n"):
        assert len(line) <= 25


def test_render_dot_is_deterministic_and_structural() -> None:
    blueprint = _blueprint()
    profile = profile_for(blueprint.subject)
    plan = plan_hierarchy(blueprint, profile)
    first = render_dot(plan, profile)
    second = render_dot(plan, profile)
    assert first == second
    assert first.startswith("digraph hierarchy {")
    assert first.rstrip().endswith("}")
    assert f"rankdir={profile.rankdir}" in first


def test_outline_lists_nodes_and_edges() -> None:
    blueprint = _blueprint()
    profile = profile_for(blueprint.subject)
    plan = plan_sequence_flow(blueprint, profile)
    spec = VisualizationSpec(
        diagram_id="sequence_flow",
        kind="sequence_flow",
        title=plan.title,
        caption=plan.caption,
        alt_text=plan.alt_text,
        layout=plan.layout,
        nodes=plan.nodes,
        edges=plan.edges,
    )
    outline = outline_for(spec)
    assert plan.nodes[0].label in outline
    assert "sequence:" in outline


# ---------------------------------------------------------------------------
# Selection
# ---------------------------------------------------------------------------


def test_selection_records_reasons_and_respects_the_cap() -> None:
    blueprint = _blueprint()
    outcome = select_views(blueprint, profile_for(blueprint.subject))
    assert len(outcome.kinds) <= MAX_DIAGRAMS
    assert outcome.reasons
    assert "hierarchy" in outcome.kinds


def test_selection_skips_everything_for_tiny_blueprints() -> None:
    blueprint = replace(_blueprint(), core_concepts=())
    outcome = select_views(blueprint, profile_for("Data Structures"))
    assert outcome.kinds == ()
    assert "fewer than two core concepts" in outcome.reasons[0]


def test_selection_explains_exclusions() -> None:
    blueprint = replace(_blueprint(), learning_sequence=(), prerequisites=())
    outcome = select_views(blueprint, profile_for("Data Structures"))
    assert "sequence_flow" not in outcome.kinds
    assert "prerequisite_map" not in outcome.kinds
    assert any("Sequence flow skipped" in reason for reason in outcome.reasons)
    assert any("Prerequisite map skipped" in reason for reason in outcome.reasons)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _good_spec() -> tuple[VisualizationSpec, object]:
    blueprint = _blueprint()
    profile = profile_for(blueprint.subject)
    plan = plan_hierarchy(blueprint, profile)
    spec = VisualizationSpec(
        diagram_id="hierarchy",
        kind="hierarchy",
        title=plan.title,
        caption=plan.caption,
        alt_text=plan.alt_text,
        layout=plan.layout,
        nodes=plan.nodes,
        edges=plan.edges,
        dot_source=render_dot(plan, profile),
    )
    return spec, blueprint


def test_valid_spec_passes() -> None:
    spec, blueprint = _good_spec()
    checks = validate_spec(spec, blueprint)
    assert checks
    assert all(check.passed for check in checks)


def test_unknown_blueprint_reference_is_rejected() -> None:
    spec, blueprint = _good_spec()
    bad_node = replace(spec.nodes[-1], blueprint_ref="Not in the blueprint")
    corrupted = replace(spec, nodes=spec.nodes[:-1] + (bad_node,))
    with pytest.raises(VisualizationValidationError):
        validate_spec(corrupted, blueprint)


def test_tampered_dot_is_rejected() -> None:
    spec, blueprint = _good_spec()
    corrupted = replace(spec, dot_source=spec.dot_source.replace("}", '  "invented" -> "edge";\n}'))
    with pytest.raises(VisualizationValidationError):
        validate_spec(corrupted, blueprint)


def test_unsupported_prerequisite_edge_is_rejected() -> None:
    spec, blueprint = _good_spec()
    source, target = spec.nodes[0], spec.nodes[1]
    edge = VisualEdge(
        source_id=source.node_id,
        target_id=target.node_id,
        relation="prerequisite",
        blueprint_ref=target.blueprint_ref,
    )
    corrupted = replace(spec, edges=spec.edges + (edge,))
    with pytest.raises(VisualizationValidationError):
        validate_spec(corrupted, blueprint)


def test_unsafe_dot_attributes_are_rejected() -> None:
    spec, blueprint = _good_spec()
    corrupted = replace(
        spec, dot_source=spec.dot_source.replace("]", ', href="https://evil.example"]', 1)
    )
    with pytest.raises(VisualizationValidationError):
        validate_spec(corrupted, blueprint)


def test_self_loops_are_rejected() -> None:
    spec, blueprint = _good_spec()
    node = spec.nodes[0]
    edge = VisualEdge(node.node_id, node.node_id, "contains", node.blueprint_ref)
    corrupted = replace(spec, edges=(edge,))
    with pytest.raises(VisualizationValidationError):
        validate_spec(corrupted, blueprint)


# ---------------------------------------------------------------------------
# Service integration
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("subject_name", list(EXPECTED_SUBJECT_NAMES))
def test_service_produces_valid_visuals_for_all_six_subjects(subject_name: str) -> None:
    blueprint = _blueprint(subject_name, topic=f"Representative topic for {subject_name}")
    result = VisualLearningService(clock=_fixed_clock).run(blueprint)
    assert result.subject == subject_name
    assert result.specs
    assert len(result.specs) <= MAX_DIAGRAMS
    assert all(spec.status == "generated" for spec in result.specs)
    assert all(spec.dot_source for spec in result.specs)
    assert all(spec.alt_text and spec.caption for spec in result.specs)
    assert result.validation.passed is True
    assert result.generated_at == "2026-01-01T00:00:00+00:00"
    assert result.to_dict()["specs"]


def test_service_rejects_missing_blueprint() -> None:
    with pytest.raises(VisualizationInputError):
        VisualLearningService().run(None)  # type: ignore[arg-type]


def test_service_records_failed_specs_instead_of_hiding_them(monkeypatch) -> None:
    def broken_render(plan, profile):
        raise VisualizationValidationError("synthetic failure")

    monkeypatch.setattr("studymate.visualization.service.render_dot", broken_render)
    result = VisualLearningService(clock=_fixed_clock).run(_blueprint())
    assert result.specs
    assert all(spec.status == "failed" for spec in result.specs)
    assert all(spec.error for spec in result.specs)
    assert result.validation.passed is False
