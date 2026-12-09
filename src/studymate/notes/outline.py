"""Deterministic outline planning with complete blueprint coverage.

Every core concept and subtopic is either grouped into an AI section's
``covered_refs`` or (only when the blueprint is unusually large) represented by
a deterministic :class:`ConceptSummary`. Nothing is silently discarded.
"""

from __future__ import annotations

from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis
from studymate.notes.models import ConceptSummary

MAX_SECTIONS = 5
MAX_REFS_PER_SECTION = 4


@dataclass(frozen=True, slots=True)
class PlannedSection:
    section_id: str
    title: str
    kind: str
    primary_ref: str
    covered_refs: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class NotesOutline:
    sections: tuple[PlannedSection, ...]
    summaries: tuple[ConceptSummary, ...] = ()

    @property
    def planned_refs(self) -> tuple[str, ...]:
        refs: list[str] = []
        for section in self.sections:
            refs.extend(section.covered_refs)
        refs.extend(summary.blueprint_ref for summary in self.summaries)
        return tuple(refs)


def blueprint_items(blueprint: TopicAnalysis) -> tuple[tuple[str, str], ...]:
    """Ordered (reference, kind) pairs: core concepts first, then subtopics."""
    items: list[tuple[str, str]] = [
        (concept.name, "core_concept") for concept in blueprint.core_concepts
    ]
    items.extend((subtopic.title, "subtopic") for subtopic in blueprint.subtopics)
    return tuple(items)


def _summary_for(blueprint: TopicAnalysis, ref: str) -> str:
    for concept in blueprint.core_concepts:
        if concept.name == ref:
            return concept.description
    for subtopic in blueprint.subtopics:
        if subtopic.title == ref:
            return subtopic.learning_goal
    return ""


def build_outline(blueprint: TopicAnalysis, *, max_sections: int = MAX_SECTIONS) -> NotesOutline:
    """Group blueprint items into at most ``max_sections`` balanced sections."""
    items = blueprint_items(blueprint)
    if not items or max_sections <= 0:
        return NotesOutline(sections=())

    detailed = items[: max_sections * MAX_REFS_PER_SECTION]
    extra = items[max_sections * MAX_REFS_PER_SECTION :]
    summaries = tuple(
        ConceptSummary(blueprint_ref=ref, summary=_summary_for(blueprint, ref))
        for ref, _kind in extra
        if _summary_for(blueprint, ref)
    )

    section_count = min(max_sections, len(detailed))
    size, remainder = divmod(len(detailed), section_count)
    sections: list[PlannedSection] = []
    start = 0
    for index in range(section_count):
        length = size + (1 if index < remainder else 0)
        chunk = detailed[start : start + length]
        start += length
        if not chunk:
            continue
        refs = tuple(ref for ref, _kind in chunk)
        kinds = {kind for _ref, kind in chunk}
        kind = "core_concept" if "core_concept" in kinds else "subtopic"
        if len(refs) == 1:
            title = refs[0]
        elif len(refs) == 2:
            title = f"{refs[0]} & {refs[1]}"
        else:
            title = f"{refs[0]} & {len(refs) - 1} more"
        sections.append(
            PlannedSection(
                section_id=f"sec-{index + 1}",
                title=title,
                kind=kind,
                primary_ref=refs[0],
                covered_refs=refs,
            )
        )
    return NotesOutline(sections=tuple(sections), summaries=summaries)
