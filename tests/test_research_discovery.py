"""Unit tests for source discovery and de-duplication."""

from __future__ import annotations

from _research_data import FakeProvider, raw_source, research_settings
from studymate.research.discovery import (
    dedupe_sources,
    discover_sources,
    normalize_url,
    to_research_source,
)
from studymate.research.errors import ResearchProviderError
from studymate.research.query_planner import ResearchQuery


def test_normalize_url_canonicalizes_host_and_trailing_slash() -> None:
    assert normalize_url("HTTPS://Example.ORG/Path/") == "https://example.org/Path"


def test_dedupe_by_doi_keeps_one_record() -> None:
    sources = dedupe_sources(
        [
            raw_source(doi="10.1/ABC", url="https://a.example"),
            raw_source(doi="10.1/abc", url="https://b.example"),
        ]
    )
    assert len(sources) == 1


def test_dedupe_by_url_when_no_doi() -> None:
    sources = dedupe_sources(
        [
            raw_source(doi="", url="https://example.org/x"),
            raw_source(doi="", url="https://EXAMPLE.org/x/"),
        ]
    )
    assert len(sources) == 1


def test_dedupe_by_title_when_no_doi_or_url() -> None:
    sources = dedupe_sources(
        [
            raw_source(doi="", url="", title="Same  Title"),
            raw_source(doi="", url="", title="same title"),
        ]
    )
    assert len(sources) == 1


def test_dedupe_keeps_the_richest_record() -> None:
    sparse = raw_source(abstract="", institution="")
    rich = raw_source(abstract="A rich abstract about trees.", institution="Journal")
    chosen = dedupe_sources([sparse, rich])[0]
    assert chosen.abstract.startswith("A rich abstract")


def test_dedupe_preserves_first_seen_order() -> None:
    first = raw_source(doi="10.1/one", title="One")
    second = raw_source(doi="10.1/two", title="Two")
    assert [s.doi for s in dedupe_sources([first, second])] == ["10.1/one", "10.1/two"]


def test_to_research_source_marks_access_level() -> None:
    assert to_research_source(raw_source(abstract="text")).access_level == "abstract_reviewed"
    assert to_research_source(raw_source(abstract="")).access_level == "metadata_only"


def test_provider_failure_is_contained() -> None:
    good = FakeProvider("openalex", sources=[raw_source()])
    bad = FakeProvider("crossref", error=ResearchProviderError("crossref", "HTTP 503"))
    outcome = discover_sources(
        (ResearchQuery("bst", "Topic scope", "topic"),),
        [good, bad],
        research_settings(),
    )
    assert len(outcome.sources) == 1
    assert outcome.provider_errors == ("crossref",)
    assert outcome.providers_queried == ("openalex", "crossref")


def test_all_providers_failing_yields_no_sources_but_records_errors() -> None:
    bad = FakeProvider("arxiv", error=ResearchProviderError("arxiv", "timeout"))
    outcome = discover_sources(
        (ResearchQuery("bst", "Topic scope", "topic"),), [bad], research_settings()
    )
    assert outcome.sources == ()
    assert outcome.provider_errors == ("arxiv",)


def test_discovery_queries_each_provider_for_each_query() -> None:
    provider = FakeProvider("openalex", sources=[raw_source()])
    queries = (
        ResearchQuery("one", "Topic scope", "topic"),
        ResearchQuery("two", "Concept", "core_concept"),
    )
    discover_sources(queries, [provider], research_settings())
    assert [call["query"] for call in provider.calls] == ["one", "two"]
    assert provider.calls[0]["limit"] == 5


def test_raw_count_counts_before_dedupe() -> None:
    provider = FakeProvider("openalex", sources=[raw_source(), raw_source()])
    outcome = discover_sources(
        (ResearchQuery("bst", "Topic scope", "topic"),), [provider], research_settings()
    )
    assert outcome.raw_count == 2
    assert len(outcome.sources) == 1


def test_arxiv_requests_are_paced(monkeypatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr("studymate.research.discovery.time.sleep", lambda seconds: sleeps.append(seconds))
    provider = FakeProvider("arxiv", sources=[])
    queries = (
        ResearchQuery("one", "Topic scope", "topic"),
        ResearchQuery("two", "Concept", "core_concept"),
    )
    discover_sources(queries, [provider], research_settings(arxiv_min_interval_seconds=3.0))
    assert sleeps and sleeps[0] > 0
