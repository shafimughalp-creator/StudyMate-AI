"""Phase 4 automatic academic research engine."""

from studymate.research.models import (
    ACCESS_LEVELS,
    CREDIBILITY_ASSESSMENTS,
    PEER_REVIEW_STATUSES,
    RESEARCH_SCHEMA_VERSION,
    SOURCE_TYPES,
    SUPPORT_STATUSES,
    CoverageReport,
    CredibilitySignal,
    EvidenceExcerpt,
    FullTextSection,
    ResearchFinding,
    ResearchResult,
    ResearchSection,
    ResearchSource,
    ResearchValidationSummary,
    SourceCredibility,
    ValidationCheck,
)
from studymate.research.service import ResearchService

__all__ = [
    "ACCESS_LEVELS",
    "CREDIBILITY_ASSESSMENTS",
    "PEER_REVIEW_STATUSES",
    "RESEARCH_SCHEMA_VERSION",
    "SOURCE_TYPES",
    "SUPPORT_STATUSES",
    "CoverageReport",
    "CredibilitySignal",
    "EvidenceExcerpt",
    "FullTextSection",
    "ResearchFinding",
    "ResearchResult",
    "ResearchSection",
    "ResearchService",
    "ResearchSource",
    "ResearchValidationSummary",
    "SourceCredibility",
    "ValidationCheck",
]
