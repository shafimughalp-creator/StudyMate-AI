"""Typed, immutable models for the Phase 4 research engine.

Every finding keeps a traceable link to the source records and the retrieved
evidence excerpt it came from. Access level, peer-review status, credibility
signals, and relevance explanations are explicit so no claim outruns evidence.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any

RESEARCH_SCHEMA_VERSION = "1.0.0"

SOURCE_TYPES: tuple[str, ...] = (
    "academic_paper",
    "book_chapter",
    "preprint",
    "official_documentation",
    "educational_resource",
    "government_resource",
    "unknown",
)

# How much of a source was actually reviewed.
ACCESS_LEVELS: tuple[str, ...] = (
    "full_text_reviewed",
    "abstract_reviewed",
    "metadata_only",
    "full_text_unavailable",
    "retrieval_failed",
)

# Peer-review status is kept separate from credibility.
PEER_REVIEW_STATUSES: tuple[str, ...] = (
    "peer_reviewed_verified",
    "preprint",
    "published_unverified",
    "unknown",
    "other",
)

# Cautious credibility assessment labels (not academic-quality ratings).
CREDIBILITY_ASSESSMENTS: tuple[str, ...] = (
    "metadata_rich",
    "metadata_partial",
    "metadata_insufficient",
)

SUPPORT_STATUSES: tuple[str, ...] = (
    "directly_supported",
    "ai_synthesis",
    "insufficient_evidence",
)

SECTION_KINDS: tuple[str, ...] = (
    "overview",
    "scope",
    "core_concept",
    "subtopic",
    "foundational",
    "full_text_evidence",
    "sources",
    "coverage",
    "gaps",
    "limitations",
)


def _digest(*parts: str) -> str:
    normalized = (" ".join(str(part).split()).casefold() for part in parts)
    joined = "|".join(normalized)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:12]


def make_source_id(*, doi: str, url: str, title: str) -> str:
    """Deterministic source identifier (DOI first, then URL, then title)."""
    if doi.strip():
        return f"src-{_digest('doi', doi)}"
    if url.strip():
        return f"src-{_digest('url', url)}"
    return f"src-{_digest('title', title)}"


def make_finding_id(statement: str, blueprint_ref: str) -> str:
    return f"fnd-{_digest(statement, blueprint_ref)}"


@dataclass(frozen=True, slots=True)
class CredibilitySignal:
    name: str
    value: str
    note: str = ""
    verified: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "value": self.value, "note": self.note, "verified": self.verified}


@dataclass(frozen=True, slots=True)
class SourceCredibility:
    """Transparent evidence-based assessment, never an academic-quality rating."""

    assessment: str
    heuristic_score: int
    verified_signals: tuple[CredibilitySignal, ...] = ()
    unverified_signals: tuple[CredibilitySignal, ...] = ()
    limitations: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "assessment": self.assessment,
            "heuristic_score": self.heuristic_score,
            "verified_signals": [signal.to_dict() for signal in self.verified_signals],
            "unverified_signals": [signal.to_dict() for signal in self.unverified_signals],
            "limitations": list(self.limitations),
        }


@dataclass(frozen=True, slots=True)
class FullTextSection:
    heading: str
    text: str

    def to_dict(self) -> dict[str, Any]:
        return {"heading": self.heading, "text": self.text}


@dataclass(frozen=True, slots=True)
class PeerReviewEvidence:
    """Evidence classification for peer-review status.

    ``evidence_level`` distinguishes journal-level policy evidence from
    article-specific verification: only article-specific evidence may support
    ``peer_reviewed_verified``.
    """

    status: str
    evidence_level: str = "none"  # none | journal_policy | article_specific
    verification_source: str = ""
    verification_url: str = ""
    publication_record: str = ""
    evidence_description: str = ""
    uncertainties: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "evidence_level": self.evidence_level,
            "verification_source": self.verification_source,
            "verification_url": self.verification_url,
            "publication_record": self.publication_record,
            "evidence_description": self.evidence_description,
            "uncertainties": list(self.uncertainties),
        }


@dataclass(frozen=True, slots=True)
class ResearchSource:
    source_id: str
    provider: str
    source_type: str
    title: str
    authors: tuple[str, ...] = ()
    institution: str = ""
    publication_date: str = ""
    doi: str = ""
    url: str = ""
    abstract: str = ""
    peer_review_status: str = "unknown"
    access_level: str = "metadata_only"
    credibility: SourceCredibility | None = None
    relevance_note: str = ""
    relevance_concepts: tuple[str, ...] = ()
    relevance_limitations: tuple[str, ...] = ()
    full_text_url: str = ""
    full_text: str = ""
    full_text_sections: tuple[FullTextSection, ...] = ()
    full_text_format: str = ""
    extraction_quality: str = ""
    published_version_doi: str = ""
    preprint_version: str = ""
    peer_review_evidence: PeerReviewEvidence | None = None

    @property
    def has_full_text(self) -> bool:
        return self.access_level == "full_text_reviewed" and bool(self.full_text)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "provider": self.provider,
            "source_type": self.source_type,
            "title": self.title,
            "authors": list(self.authors),
            "institution": self.institution,
            "publication_date": self.publication_date,
            "doi": self.doi,
            "url": self.url,
            "abstract": self.abstract,
            "peer_review_status": self.peer_review_status,
            "peer_review_evidence": (
                self.peer_review_evidence.to_dict() if self.peer_review_evidence else None
            ),
            "access_level": self.access_level,
            "credibility": self.credibility.to_dict() if self.credibility else None,
            "relevance_note": self.relevance_note,
            "relevance_concepts": list(self.relevance_concepts),
            "relevance_limitations": list(self.relevance_limitations),
            "full_text_url": self.full_text_url,
            "full_text_format": self.full_text_format,
            "extraction_quality": self.extraction_quality,
            "full_text": self.full_text,
            "full_text_sections": [section.to_dict() for section in self.full_text_sections],
            "published_version_doi": self.published_version_doi,
            "preprint_version": self.preprint_version,
        }


@dataclass(frozen=True, slots=True)
class EvidenceExcerpt:
    source_id: str
    excerpt: str
    location: str = "abstract"
    direct_quote: bool = True

    @property
    def from_full_text(self) -> bool:
        return self.location.startswith("full_text")

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "excerpt": self.excerpt,
            "location": self.location,
            "direct_quote": self.direct_quote,
        }


@dataclass(frozen=True, slots=True)
class ResearchFinding:
    finding_id: str
    statement: str
    blueprint_ref: str
    blueprint_ref_kind: str
    source_ids: tuple[str, ...] = ()
    support_status: str = "insufficient_evidence"
    evidence: tuple[EvidenceExcerpt, ...] = ()

    @property
    def evidence_origins(self) -> tuple[str, ...]:
        origins = {"full_text" if item.from_full_text else "abstract" for item in self.evidence}
        return tuple(sorted(origins))

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "statement": self.statement,
            "blueprint_ref": self.blueprint_ref,
            "blueprint_ref_kind": self.blueprint_ref_kind,
            "source_ids": list(self.source_ids),
            "support_status": self.support_status,
            "evidence": [item.to_dict() for item in self.evidence],
            "evidence_origins": list(self.evidence_origins),
        }


@dataclass(frozen=True, slots=True)
class ResearchSection:
    section_id: str
    title: str
    kind: str
    finding_ids: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "section_id": self.section_id,
            "title": self.title,
            "kind": self.kind,
            "finding_ids": list(self.finding_ids),
            "source_ids": list(self.source_ids),
            "note": self.note,
        }


@dataclass(frozen=True, slots=True)
class CoverageReport:
    queries: tuple[str, ...] = ()
    providers_queried: tuple[str, ...] = ()
    providers_failed: tuple[str, ...] = ()
    sources_discovered: int = 0
    sources_after_dedupe: int = 0
    sources_after_relevance: int = 0
    sources_with_full_text: int = 0
    findings_total: int = 0
    findings_with_sources: int = 0
    blueprint_items_considered: tuple[str, ...] = ()
    blueprint_items_with_findings: tuple[str, ...] = ()
    blueprint_items_without_findings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "queries": list(self.queries),
            "providers_queried": list(self.providers_queried),
            "providers_failed": list(self.providers_failed),
            "sources_discovered": self.sources_discovered,
            "sources_after_dedupe": self.sources_after_dedupe,
            "sources_after_relevance": self.sources_after_relevance,
            "sources_with_full_text": self.sources_with_full_text,
            "findings_total": self.findings_total,
            "findings_with_sources": self.findings_with_sources,
            "blueprint_items_considered": list(self.blueprint_items_considered),
            "blueprint_items_with_findings": list(self.blueprint_items_with_findings),
            "blueprint_items_without_findings": list(self.blueprint_items_without_findings),
        }


@dataclass(frozen=True, slots=True)
class ValidationCheck:
    name: str
    passed: bool
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail}


@dataclass(frozen=True, slots=True)
class ResearchValidationSummary:
    checks: tuple[ValidationCheck, ...] = ()
    passed: bool = False
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "checks": [check.to_dict() for check in self.checks],
            "passed": self.passed,
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True, slots=True)
class ResearchResult:
    schema_version: str
    subject: str
    topic: str
    blueprint_interpreted_topic: str
    generated_at: str
    sources: tuple[ResearchSource, ...] = ()
    findings: tuple[ResearchFinding, ...] = ()
    sections: tuple[ResearchSection, ...] = ()
    coverage: CoverageReport = field(default_factory=CoverageReport)
    gaps: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    validation: ResearchValidationSummary = field(
        default_factory=lambda: ResearchValidationSummary((), False, ())
    )

    @property
    def source_ids(self) -> tuple[str, ...]:
        return tuple(source.source_id for source in self.sources)

    @property
    def finding_ids(self) -> tuple[str, ...]:
        return tuple(finding.finding_id for finding in self.findings)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "subject": self.subject,
            "topic": self.topic,
            "blueprint_interpreted_topic": self.blueprint_interpreted_topic,
            "generated_at": self.generated_at,
            "sources": [source.to_dict() for source in self.sources],
            "findings": [finding.to_dict() for finding in self.findings],
            "sections": [section.to_dict() for section in self.sections],
            "coverage": self.coverage.to_dict(),
            "gaps": list(self.gaps),
            "limitations": list(self.limitations),
            "validation": self.validation.to_dict(),
        }
