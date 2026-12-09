"""Shared builders for Phase 4 research tests (not a test module)."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from _phase3_data import TOPIC, valid_in_scope_payload
from studymate.analysis.models import TopicAnalysis
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.settings import ResearchSettings
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.research.providers.base import RawSource

SUBJECTS = load_subjects()
DS = get_subject_by_name("Data Structures", SUBJECTS)
assert DS is not None

BST_ABSTRACT = (
    "A binary search tree maintains order by keeping smaller keys in the left subtree "
    "and larger keys in the right subtree. In-order traversal of a binary search tree "
    "visits keys in sorted order. The ordering invariant explains why search can discard "
    "one subtree at every step."
)


def blueprint() -> TopicAnalysis:
    return validate_topic_analysis(valid_in_scope_payload(), subject=DS, original_topic=TOPIC)


def raw_source(**overrides: Any) -> RawSource:
    base: dict[str, Any] = {
        "provider": "openalex",
        "title": "Binary search trees: ordering invariants",
        "authors": ("A. Author",),
        "institution": "Journal of Data Structures",
        "publication_date": "2020-01-01",
        "doi": "10.1000/abc123",
        "url": "https://example.org/bst",
        "abstract": BST_ABSTRACT,
        "source_type": "academic_paper",
        "peer_review_status": "published_unverified",
    }
    base.update(overrides)
    return RawSource(**base)


def research_settings(**overrides: Any) -> ResearchSettings:
    base = {
        "request_timeout_seconds": 1.0,
        "max_results_per_provider": 5,
        "max_queries": 3,
        "enabled_providers": ("openalex", "crossref", "arxiv"),
        "arxiv_min_interval_seconds": 0.0,
    }
    base.update(overrides)
    return ResearchSettings(**base)


class FakeProvider:
    """Deterministic provider stand-in for integration tests."""

    def __init__(self, name: str = "fake", sources: list[RawSource] | None = None, error: Exception | None = None) -> None:
        self.name = name
        self.sources = list(sources or [])
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def search(self, query: str, *, limit: int, timeout: float) -> list[RawSource]:
        self.calls.append({"query": query, "limit": limit, "timeout": timeout})
        if self.error is not None:
            raise self.error
        return list(self.sources)


def run_pipeline(*, providers=None, settings=None):
    """Run the real pipeline with fake providers (no network, no AI)."""
    from datetime import datetime, timezone

    from studymate.research.service import ResearchService

    active = providers if providers is not None else [FakeProvider("openalex", sources=[raw_source()])]
    service = ResearchService(
        providers=active,
        settings=settings or research_settings(),
        clock=lambda: datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    return service.run(blueprint())
