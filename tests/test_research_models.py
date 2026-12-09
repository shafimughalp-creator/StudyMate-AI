"""Unit tests for Phase 4 research models."""

from __future__ import annotations

from studymate.research.models import (
    RESEARCH_SCHEMA_VERSION,
    CoverageReport,
    CredibilitySignal,
    EvidenceExcerpt,
    ResearchFinding,
    ResearchResult,
    ResearchValidationSummary,
    SourceCredibility,
    make_finding_id,
    make_source_id,
)


def test_source_id_is_deterministic_and_prefers_doi() -> None:
    first = make_source_id(doi="10.1000/ABC", url="https://example.org/x", title="T")
    second = make_source_id(doi="10.1000/abc", url="https://other.org/y", title="Other")
    assert first == second
    assert first.startswith("src-")


def test_source_id_falls_back_to_url_then_title() -> None:
    by_url = make_source_id(doi="", url="https://example.org/x", title="T")
    by_title = make_source_id(doi="", url="", title="T")
    assert by_url.startswith("src-")
    assert by_title.startswith("src-")
    assert by_url != by_title


def test_finding_id_is_deterministic() -> None:
    assert make_finding_id("A statement.", "Concept") == make_finding_id("a  statement.", "concept")


def test_result_to_dict_round_trips_the_structure() -> None:
    credibility = SourceCredibility(
        assessment="metadata_partial",
        heuristic_score=55,
        verified_signals=(CredibilitySignal("source_type", "academic_paper", "30 points"),),
        limitations=("Metadata heuristic only.",),
    )
    from studymate.research.models import ResearchSource

    source = ResearchSource(
        source_id="src-1",
        provider="openalex",
        source_type="academic_paper",
        title="Title",
        credibility=credibility,
    )
    finding = ResearchFinding(
        finding_id="fnd-1",
        statement="A statement.",
        blueprint_ref="Concept",
        blueprint_ref_kind="core_concept",
        source_ids=("src-1",),
        support_status="directly_supported",
        evidence=(EvidenceExcerpt("src-1", "A statement.", "abstract", True),),
    )
    result = ResearchResult(
        schema_version=RESEARCH_SCHEMA_VERSION,
        subject="Data Structures",
        topic="BST",
        blueprint_interpreted_topic="BST ordering",
        generated_at="2026-12-08T00:00:00+00:00",
        sources=(source,),
        findings=(finding,),
        coverage=CoverageReport(sources_discovered=1, sources_after_dedupe=1, sources_after_relevance=1),
        validation=ResearchValidationSummary(passed=True),
    )
    data = result.to_dict()
    assert data["schema_version"] == "1.0.0"
    assert data["sources"][0]["credibility"]["assessment"] == "metadata_partial"
    assert data["findings"][0]["evidence"][0]["source_id"] == "src-1"
    assert result.source_ids == ("src-1",)
    assert result.finding_ids == ("fnd-1",)
