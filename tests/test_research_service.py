"""Integration tests for the research service pipeline (fake providers)."""

from __future__ import annotations

import pytest

from _research_data import FakeProvider, blueprint, raw_source, research_settings, run_pipeline
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.research.errors import ResearchInputError, ResearchProviderError, ResearchUnavailableError
from studymate.research.models import RESEARCH_SCHEMA_VERSION


def test_pipeline_produces_a_validated_result() -> None:
    result = run_pipeline()
    assert result.schema_version == RESEARCH_SCHEMA_VERSION
    assert result.subject == "Data Structures"
    assert result.topic == blueprint().original_topic
    assert result.generated_at == "2026-01-01T00:00:00+00:00"
    assert result.sources
    assert result.findings
    assert result.validation.passed is True


def test_every_source_has_credibility_and_attribution_is_complete() -> None:
    result = run_pipeline()
    assert all(source.credibility is not None for source in result.sources)
    source_ids = set(result.source_ids)
    for finding in result.findings:
        assert finding.source_ids
        assert set(finding.source_ids) <= source_ids
        assert finding.evidence


def test_queries_are_bounded_by_settings() -> None:
    provider = FakeProvider("openalex", sources=[raw_source()])
    run_pipeline(providers=[provider], settings=research_settings(max_queries=2))
    assert len(provider.calls) == 2


def test_partial_provider_failure_still_produces_research() -> None:
    good = FakeProvider("openalex", sources=[raw_source()])
    bad = FakeProvider("crossref", error=ResearchProviderError("crossref", "HTTP 429"))
    result = run_pipeline(providers=[good, bad])
    assert result.sources
    assert result.coverage.providers_failed == ("crossref",)
    assert any("crossref" in gap for gap in result.gaps)


def test_all_providers_failing_raises_a_safe_error() -> None:
    bad = FakeProvider("openalex", error=ResearchProviderError("openalex", "timeout"))
    with pytest.raises(ResearchUnavailableError):
        run_pipeline(providers=[bad])


def test_ambiguous_blueprint_is_rejected() -> None:
    from _phase3_data import valid_ambiguous_payload
    from studymate.analysis.validation import validate_topic_analysis

    subject = get_subject_by_name("Programming for AI", load_subjects())
    ambiguous = validate_topic_analysis(
        valid_ambiguous_payload(), subject=subject, original_topic="Machine learning"
    )
    from studymate.research.service import ResearchService

    service = ResearchService(providers=[FakeProvider("openalex", sources=[raw_source()])])
    with pytest.raises(ResearchInputError):
        service.run(ambiguous)


def test_duplicate_sources_across_providers_are_deduplicated() -> None:
    one = FakeProvider("openalex", sources=[raw_source()])
    two = FakeProvider("crossref", sources=[raw_source(provider="crossref")])
    result = run_pipeline(providers=[one, two], settings=research_settings(max_queries=1))
    assert len(result.sources) == 1
    assert result.coverage.sources_discovered == 2
    assert result.coverage.sources_after_dedupe == 1


def test_relevance_decisions_are_recorded_on_sources() -> None:
    """Regression: relevance explanations must survive into the research result."""
    result = run_pipeline()
    assert result.sources
    assert all(source.relevance_note for source in result.sources)
