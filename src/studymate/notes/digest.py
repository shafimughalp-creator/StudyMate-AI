"""Deterministic research digest per planned notes section.

Only existing Phase 4 findings are used. Statements are kept verbatim so they
can be quoted without alteration.
"""

from __future__ import annotations

from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis
from studymate.notes.outline import NotesOutline
from studymate.research.models import ResearchResult


@dataclass(frozen=True, slots=True)
class SectionDigest:
    section_id: str
    finding_ids: tuple[str, ...] = ()
    statements: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    limited_coverage: bool = False


def build_digest(
    blueprint: TopicAnalysis,
    research: ResearchResult,
    outline: NotesOutline,
    *,
    max_findings: int = 5,
) -> dict[str, SectionDigest]:
    """Map each planned section to the findings tied to its covered refs."""
    by_ref: dict[str, list] = {}
    for finding in research.findings:
        by_ref.setdefault(finding.blueprint_ref, []).append(finding)

    digests: dict[str, SectionDigest] = {}
    for section in outline.sections:
        selected = []
        seen: set[str] = set()
        for ref in section.covered_refs:
            for finding in by_ref.get(ref, []):
                if finding.finding_id in seen:
                    continue
                seen.add(finding.finding_id)
                selected.append(finding)
                if len(selected) >= max_findings:
                    break
            if len(selected) >= max_findings:
                break

        source_ids: list[str] = []
        for finding in selected:
            for source_id in finding.source_ids:
                if source_id not in source_ids:
                    source_ids.append(source_id)

        digests[section.section_id] = SectionDigest(
            section_id=section.section_id,
            finding_ids=tuple(finding.finding_id for finding in selected),
            statements=tuple(finding.statement for finding in selected),
            source_ids=tuple(source_ids),
            limited_coverage=not selected,
        )
    return digests
