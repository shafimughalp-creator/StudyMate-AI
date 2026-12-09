"""Unit tests for research organization, coverage, gaps, and limitations."""

from __future__ import annotations

from _research_data import blueprint, run_pipeline
from studymate.research.organization import build_limitations


def test_sections_follow_the_blueprint_and_include_required_kinds() -> None:
    result = run_pipeline()
    kinds = {section.kind for section in result.sections}
    assert {"overview", "scope", "sources", "coverage", "gaps", "limitations"} <= kinds


def test_concept_sections_are_created_for_concepts_with_findings() -> None:
    result = run_pipeline()
    concept_sections = [section for section in result.sections if section.kind == "core_concept"]
    assert concept_sections
    titles = " ".join(section.title for section in concept_sections)
    assert "Core concept:" in titles


def test_coverage_counts_match_the_result() -> None:
    result = run_pipeline()
    coverage = result.coverage
    assert coverage.sources_after_relevance == len(result.sources)
    assert coverage.findings_total == len(result.findings)
    assert coverage.queries
    assert coverage.providers_queried == ("openalex",)
    assert set(coverage.blueprint_items_with_findings).isdisjoint(
        coverage.blueprint_items_without_findings
    )


def test_gaps_report_blueprint_items_without_evidence() -> None:
    result = run_pipeline()
    missing = result.coverage.blueprint_items_without_findings
    if missing:
        assert any(item in " ".join(result.gaps) for item in missing)


def test_limitations_are_always_honest() -> None:
    joined = " ".join(build_limitations(sources=())).lower()
    assert "full text is retrieved only when" in joined
    assert "not ai synthesis" in joined
    assert "do not independently verify" in joined


def test_sections_never_reference_unknown_ids() -> None:
    result = run_pipeline()
    finding_ids = set(result.finding_ids)
    source_ids = set(result.source_ids)
    for section in result.sections:
        assert set(section.finding_ids) <= finding_ids
        assert set(section.source_ids) <= source_ids


def test_findings_are_not_rendered_in_multiple_sections() -> None:
    result = run_pipeline()
    seen: list[str] = []
    for section in result.sections:
        seen.extend(section.finding_ids)
    assert len(seen) == len(set(seen))


def test_research_footer_reflects_full_text_availability() -> None:
    from dataclasses import replace

    from studymate.ui.research_section import _research_html

    result = run_pipeline()
    without_full_text = _research_html(result)
    assert "abstracts only" in without_full_text.lower()

    source = replace(result.sources[0])
    coverage = replace(result.coverage, sources_with_full_text=1)
    with_full_text = _research_html(replace(result, coverage=coverage))
    assert "open-access full text where available" in with_full_text.lower()
