"""Research organization: blueprint-driven sections, coverage, gaps, limitations."""

from __future__ import annotations

from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis
from studymate.research.models import (
    CoverageReport,
    ResearchFinding,
    ResearchSection,
    ResearchSource,
)

_FOUNDATIONAL_TYPES = {"book_chapter", "official_documentation", "government_resource"}


def _section_source_ids(finding_ids: tuple[str, ...], findings: tuple[ResearchFinding, ...]) -> tuple[str, ...]:
    wanted = set(finding_ids)
    source_ids: list[str] = []
    for finding in findings:
        if finding.finding_id in wanted:
            for source_id in finding.source_ids:
                if source_id not in source_ids:
                    source_ids.append(source_id)
    return tuple(source_ids)


def build_sections(
    blueprint: TopicAnalysis,
    sources: tuple[ResearchSource, ...],
    findings: tuple[ResearchFinding, ...],
    *,
    gaps: tuple[str, ...],
    limitations: tuple[str, ...],
    coverage: CoverageReport,
) -> tuple[ResearchSection, ...]:
    """Build sections that follow the actual blueprint structure."""
    sections: list[ResearchSection] = []
    all_source_ids = tuple(source.source_id for source in sources)

    sections.append(
        ResearchSection(
            section_id="sec-overview",
            title="Research overview",
            kind="overview",
            source_ids=all_source_ids,
            note=(
                f"{coverage.findings_total} finding(s) from {len(sources)} relevant source(s); "
                f"{len(coverage.providers_queried)} provider(s) queried, "
                f"{len(coverage.providers_failed)} failed."
            ),
        )
    )

    scope_findings = tuple(f.finding_id for f in findings if f.blueprint_ref_kind == "topic")
    sections.append(
        ResearchSection(
            section_id="sec-scope",
            title="Topic scope",
            kind="scope",
            finding_ids=scope_findings,
            source_ids=_section_source_ids(scope_findings, findings),
            note="" if scope_findings else "No abstract-level evidence matched the topic scope query.",
        )
    )

    for index, concept in enumerate(blueprint.core_concepts, start=1):
        related = tuple(f.finding_id for f in findings if f.blueprint_ref == concept.name)
        if related:
            sections.append(
                ResearchSection(
                    section_id=f"sec-concept-{index}",
                    title=f"Core concept: {concept.name}",
                    kind="core_concept",
                    finding_ids=related,
                    source_ids=_section_source_ids(related, findings),
                )
            )

    for index, subtopic in enumerate(blueprint.subtopics, start=1):
        related = tuple(f.finding_id for f in findings if f.blueprint_ref == subtopic.title)
        if related:
            sections.append(
                ResearchSection(
                    section_id=f"sec-subtopic-{index}",
                    title=f"Subtopic: {subtopic.title}",
                    kind="subtopic",
                    finding_ids=related,
                    source_ids=_section_source_ids(related, findings),
                )
            )

    foundational_ids = tuple(
        finding.finding_id
        for finding in findings
        if any(
            source.source_id in finding.source_ids and source.source_type in _FOUNDATIONAL_TYPES
            for source in sources
        )
    )
    if foundational_ids:
        sections.append(
            ResearchSection(
                section_id="sec-foundational",
                title="Foundational information",
                kind="foundational",
                finding_ids=foundational_ids,
                source_ids=_section_source_ids(foundational_ids, findings),
                note="Findings from books, official documentation, or government resources.",
            )
        )

    referenced_ids: set[str] = set()
    for section in sections:
        referenced_ids |= set(section.finding_ids)

    full_text_ids = tuple(
        finding.finding_id
        for finding in findings
        if finding.finding_id not in referenced_ids
        and any(evidence.from_full_text for evidence in finding.evidence)
    )
    if full_text_ids:
        sections.append(
            ResearchSection(
                section_id="sec-full-text",
                title="Full-text evidence",
                kind="full_text_evidence",
                finding_ids=full_text_ids,
                source_ids=_section_source_ids(full_text_ids, findings),
                note="Evidence quoted from reviewed open-access full text, not just abstracts.",
            )
        )

    sections.append(
        ResearchSection(
            section_id="sec-sources",
            title="Source references",
            kind="sources",
            source_ids=all_source_ids,
        )
    )
    sections.append(
        ResearchSection(
            section_id="sec-coverage",
            title="Evidence coverage",
            kind="coverage",
            source_ids=all_source_ids,
            note=(
                f"Considered {len(coverage.blueprint_items_considered)} blueprint item(s); "
                f"{len(coverage.blueprint_items_with_findings)} with evidence, "
                f"{len(coverage.blueprint_items_without_findings)} without."
            ),
        )
    )
    sections.append(
        ResearchSection(
            section_id="sec-gaps",
            title="Research gaps",
            kind="gaps",
            note="; ".join(gaps) if gaps else "No gaps recorded.",
        )
    )
    sections.append(
        ResearchSection(
            section_id="sec-limitations",
            title="Limitations",
            kind="limitations",
            note="; ".join(limitations) if limitations else "No limitations recorded.",
        )
    )
    return tuple(sections)


@dataclass(frozen=True, slots=True)
class OrganizationInputs:
    blueprint_items: tuple[str, ...]
    items_with_findings: tuple[str, ...]


def build_coverage(
    *,
    blueprint: TopicAnalysis,
    queries: tuple[str, ...],
    providers_queried: tuple[str, ...],
    providers_failed: tuple[str, ...],
    sources_discovered: int,
    sources_after_dedupe: int,
    sources_after_relevance: int,
    sources_with_full_text: int = 0,
    findings: tuple[ResearchFinding, ...],
) -> CoverageReport:
    considered: list[str] = ["Topic scope"]
    considered.extend(concept.name for concept in blueprint.core_concepts)
    considered.extend(subtopic.title for subtopic in blueprint.subtopics)

    refs_with_findings: list[str] = []
    for finding in findings:
        if finding.blueprint_ref not in refs_with_findings:
            refs_with_findings.append(finding.blueprint_ref)

    with_findings = tuple(item for item in considered if item in refs_with_findings)
    without_findings = tuple(item for item in considered if item not in refs_with_findings)

    return CoverageReport(
        queries=queries,
        providers_queried=providers_queried,
        providers_failed=providers_failed,
        sources_discovered=sources_discovered,
        sources_after_dedupe=sources_after_dedupe,
        sources_after_relevance=sources_after_relevance,
        sources_with_full_text=sources_with_full_text,
        findings_total=len(findings),
        findings_with_sources=sum(1 for finding in findings if finding.source_ids),
        blueprint_items_considered=tuple(considered),
        blueprint_items_with_findings=with_findings,
        blueprint_items_without_findings=without_findings,
    )


def build_gaps(
    *,
    coverage: CoverageReport,
    sources: tuple[ResearchSource, ...],
) -> tuple[str, ...]:
    gaps: list[str] = []
    for item in coverage.blueprint_items_without_findings:
        gaps.append(f"No abstract-level evidence was found for: {item}.")
    if not sources:
        gaps.append("No relevant sources were discovered for this topic.")
    metadata_only = sum(1 for source in sources if source.access_level == "metadata_only")
    if metadata_only:
        gaps.append(
            f"{metadata_only} source(s) had no retrievable abstract, so no evidence could be extracted from them."
        )
    full_text_unavailable = sum(
        1 for source in sources if source.access_level in {"full_text_unavailable", "retrieval_failed"}
    )
    if full_text_unavailable:
        gaps.append(
            f"{full_text_unavailable} source(s) had no legally accessible full text, so they were reviewed at abstract level only."
        )
    if not any(source.has_full_text for source in sources):
        gaps.append("No open-access full text was reviewed for this topic.")
    for provider in coverage.providers_failed:
        gaps.append(f"The {provider} source service was unavailable during this run.")
    return tuple(gaps)


def build_limitations(*, sources: tuple[ResearchSource, ...]) -> tuple[str, ...]:
    limitations = [
        "Full text is retrieved only when an openly accessible HTML version exists; PDF-only documents are not read.",
        "Findings are verbatim retrieved sentences matched to blueprint concepts by deterministic extraction, not AI synthesis.",
        "Credibility labels summarise provider metadata; they do not independently verify correctness or peer review.",
        "Peer-review status is not independently verified unless stated; publication metadata alone does not prove peer review.",
        "Lexical relevance scoring may miss foundational material that uses different terminology.",
        "Free source APIs may be rate-limited or unavailable, which limits coverage.",
    ]
    if any(source.peer_review_status == "preprint" for source in sources):
        limitations.append("Some sources are preprints and are not peer reviewed.")
    return tuple(limitations)
