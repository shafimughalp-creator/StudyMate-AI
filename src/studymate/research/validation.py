"""Independent, deterministic validation of a research result.

Validation runs before a result can be shown to a student. Hard failures raise
:class:`ResearchValidationError`; soft coverage problems become warnings.
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

from studymate.analysis.models import TopicAnalysis
from studymate.research.errors import ResearchValidationError
from studymate.research.models import (
    ACCESS_LEVELS,
    CREDIBILITY_ASSESSMENTS,
    PEER_REVIEW_STATUSES,
    RESEARCH_SCHEMA_VERSION,
    SOURCE_TYPES,
    SUPPORT_STATUSES,
    ResearchResult,
    ResearchValidationSummary,
    ValidationCheck,
)

_DOI_PATTERN = re.compile(r"^10\.\d{4,9}/\S+$")


def _http_url(value: str) -> bool:
    parts = urlsplit(value)
    return parts.scheme in {"http", "https"} and bool(parts.netloc)


def validate_research(result: ResearchResult, blueprint: TopicAnalysis) -> ResearchValidationSummary:
    """Check source integrity, evidence integrity, and completeness claims."""
    checks: list[ValidationCheck] = []
    warnings: list[str] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        checks.append(ValidationCheck(name=name, passed=bool(condition), detail=detail))

    check("schema_version", result.schema_version == RESEARCH_SCHEMA_VERSION, result.schema_version)
    check(
        "subject_matches_blueprint",
        result.subject == blueprint.subject,
        f"{result.subject!r} vs {blueprint.subject!r}",
    )
    check(
        "topic_matches_blueprint",
        result.topic == blueprint.original_topic,
        f"{result.topic!r} vs {blueprint.original_topic!r}",
    )

    source_ids = [source.source_id for source in result.sources]
    finding_ids = [finding.finding_id for finding in result.findings]
    check("unique_source_ids", len(source_ids) == len(set(source_ids)))
    check("unique_finding_ids", len(finding_ids) == len(set(finding_ids)))

    dois = [source.doi.casefold() for source in result.sources if source.doi]
    check("unique_dois", len(dois) == len(set(dois)))
    known_sources = set(source_ids)

    check("sources_have_ids", all(source.source_id for source in result.sources))
    check("findings_have_sources", all(finding.source_ids for finding in result.findings))
    check(
        "findings_reference_known_sources",
        all(set(finding.source_ids) <= known_sources for finding in result.findings),
    )
    check(
        "evidence_references_known_sources",
        all(
            evidence.source_id in known_sources
            for finding in result.findings
            for evidence in finding.evidence
        ),
    )

    sources_by_id = {source.source_id: source for source in result.sources}
    verbatim_ok = True
    provenance_ok = True
    for finding in result.findings:
        for evidence in finding.evidence:
            source = sources_by_id.get(evidence.source_id)
            if source is None:
                verbatim_ok = False
                continue
            if not evidence.direct_quote:
                continue
            if evidence.location == "abstract":
                if not source.abstract:
                    provenance_ok = False
                elif " ".join(evidence.excerpt.split()).casefold() not in " ".join(
                    source.abstract.split()
                ).casefold():
                    verbatim_ok = False
            elif evidence.location.startswith("full_text"):
                if not source.full_text:
                    provenance_ok = False
                elif " ".join(evidence.excerpt.split()).casefold() not in " ".join(
                    source.full_text.split()
                ).casefold():
                    verbatim_ok = False
            else:
                provenance_ok = False
    check("evidence_is_verbatim_from_retrieved_content", verbatim_ok)
    check("evidence_provenance_matches_source_access", provenance_ok)

    bad_urls = [
        source.url
        for source in result.sources
        if source.url and urlsplit(source.url).scheme not in {"http", "https"}
    ]
    check("source_urls_use_http_scheme", not bad_urls, ", ".join(bad_urls[:3]))
    bad_ft_urls = [
        source.full_text_url
        for source in result.sources
        if source.full_text_url and not _http_url(source.full_text_url)
    ]
    check("full_text_urls_use_http_scheme", not bad_ft_urls, ", ".join(bad_ft_urls[:3]))
    bad_dois = [source.doi for source in result.sources if source.doi and not _DOI_PATTERN.match(source.doi)]
    check("dois_have_valid_shape", not bad_dois, ", ".join(bad_dois[:3]))

    check(
        "source_types_valid",
        all(source.source_type in SOURCE_TYPES for source in result.sources),
    )
    check(
        "access_levels_valid",
        all(source.access_level in ACCESS_LEVELS for source in result.sources),
    )
    check(
        "access_level_matches_content",
        all(
            (
                source.access_level == "full_text_reviewed"
                and bool(source.full_text.strip())
                and bool(source.full_text_sections)
            )
            or (source.access_level != "full_text_reviewed" and not source.full_text)
            for source in result.sources
        ),
    )
    check(
        "credibility_assessed",
        all(
            source.credibility is not None
            and source.credibility.assessment in CREDIBILITY_ASSESSMENTS
            and 0 <= source.credibility.heuristic_score <= 100
            and all(signal.verified for signal in source.credibility.verified_signals)
            and all(not signal.verified for signal in source.credibility.unverified_signals)
            for source in result.sources
        ),
    )
    check(
        "peer_review_statuses_valid",
        all(source.peer_review_status in PEER_REVIEW_STATUSES for source in result.sources),
    )
    check(
        "peer_review_claims_are_evidence_backed",
        all(
            source.peer_review_status != "peer_reviewed_verified"
            or (
                source.peer_review_evidence is not None
                and source.peer_review_evidence.evidence_level == "article_specific"
                and _http_url(source.peer_review_evidence.verification_url)
            )
            for source in result.sources
        ),
    )
    check(
        "peer_review_evidence_classified",
        all(
            source.peer_review_evidence is not None
            and source.peer_review_evidence.evidence_level
            in {"none", "journal_policy", "article_specific"}
            for source in result.sources
        ),
    )
    check(
        "full_text_quality_classified",
        all(
            source.full_text_format in {"", "html", "pdf"}
            and source.extraction_quality in {"", "complete", "partial"}
            and (
                source.access_level != "full_text_reviewed"
                or bool(source.full_text_format)
            )
            for source in result.sources
        ),
    )
    check(
        "support_statuses_valid",
        all(finding.support_status in SUPPORT_STATUSES for finding in result.findings),
    )

    section_finding_ids = {fid for section in result.sections for fid in section.finding_ids}
    section_source_ids = {sid for section in result.sections for sid in section.source_ids}
    check("sections_reference_known_findings", section_finding_ids <= set(finding_ids))
    check("sections_reference_known_sources", section_source_ids <= known_sources)

    coverage = result.coverage
    check(
        "coverage_counts_consistent",
        coverage.findings_total == len(result.findings)
        and coverage.findings_with_sources
        == sum(1 for finding in result.findings if finding.source_ids)
        and coverage.sources_after_relevance == len(result.sources)
        and coverage.sources_with_full_text
        == sum(1 for source in result.sources if source.has_full_text)
        and coverage.sources_after_dedupe >= coverage.sources_after_relevance
        and coverage.sources_discovered >= coverage.sources_after_dedupe,
    )
    check(
        "coverage_items_disjoint",
        not (
            set(coverage.blueprint_items_with_findings)
            & set(coverage.blueprint_items_without_findings)
        ),
    )

    if not result.sources:
        warnings.append("No sources were discovered; the research result contains no evidence.")
    if not result.findings:
        warnings.append("No evidence-backed findings were extracted from the retrieved sources.")
    if not any(source.has_full_text for source in result.sources):
        warnings.append("No full text was reviewed; evidence is abstract- or metadata-level only.")
    if result.gaps:
        warnings.append(f"{len(result.gaps)} research gap(s) were recorded.")

    failed = [item.name for item in checks if not item.passed]
    if failed:
        raise ResearchValidationError(
            "Research result failed validation: " + ", ".join(failed)
        )

    return ResearchValidationSummary(
        checks=tuple(checks),
        passed=True,
        warnings=tuple(warnings),
    )
