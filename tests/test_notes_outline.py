"""Unit tests for deterministic outline planning."""

from __future__ import annotations

from dataclasses import replace

from _notes_data import blueprint
from studymate.analysis.models import CoreConcept, Subtopic
from studymate.notes.outline import MAX_REFS_PER_SECTION, MAX_SECTIONS, build_outline, blueprint_items


def test_outline_covers_every_blueprint_item_exactly_once() -> None:
    topic = blueprint()
    outline = build_outline(topic)
    expected = [ref for ref, _kind in blueprint_items(topic)]
    assert sorted(outline.planned_refs) == sorted(expected)
    assert len(outline.planned_refs) == len(set(outline.planned_refs))


def test_outline_is_bounded_by_max_sections() -> None:
    topic = blueprint()
    outline = build_outline(topic, max_sections=1)
    assert len(outline.sections) == 1
    assert len(outline.sections[0].covered_refs) == len(blueprint_items(topic))


def test_outline_never_exceeds_five_sections_for_typical_blueprints() -> None:
    assert len(build_outline(blueprint()).sections) <= MAX_SECTIONS


def test_very_large_blueprint_uses_deterministic_summaries() -> None:
    topic = blueprint()
    concepts = tuple(
        CoreConcept(f"Concept {index}", f"Description {index}", "Core") for index in range(30)
    )
    large = replace(topic, core_concepts=concepts, subtopics=())
    outline = build_outline(large)
    assert len(outline.sections) <= MAX_SECTIONS
    assert len(outline.sections[0].covered_refs) <= MAX_REFS_PER_SECTION
    assert outline.summaries
    assert len(outline.planned_refs) == 30
    assert [summary.blueprint_ref for summary in outline.summaries] == [
        f"Concept {index}" for index in range(MAX_SECTIONS * MAX_REFS_PER_SECTION, 30)
    ]


def test_empty_blueprint_yields_no_sections() -> None:
    topic = replace(blueprint(), core_concepts=(), subtopics=())
    outline = build_outline(topic)
    assert outline.sections == ()
    assert outline.summaries == ()


def test_grouped_section_titles_are_meaningful() -> None:
    topic = replace(
        blueprint(),
        core_concepts=(
            CoreConcept("Alpha", "A", "Core"),
            CoreConcept("Beta", "B", "Core"),
            CoreConcept("Gamma", "C", "Core"),
        ),
        subtopics=(Subtopic("Delta", "D", "Goal"),),
    )
    outline = build_outline(topic, max_sections=1)
    assert outline.sections[0].title.startswith("Alpha")
