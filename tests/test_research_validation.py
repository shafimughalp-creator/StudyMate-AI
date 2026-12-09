"""Unit tests for independent research validation."""

from __future__ import annotations

from dataclasses import replace

import pytest

from _research_data import FakeProvider, blueprint, run_pipeline
from studymate.research.errors import ResearchValidationError
from studymate.research.validation import validate_research


def _valid():
    return run_pipeline()


def test_valid_result_passes_every_check() -> None:
    result = _valid()
    summary = result.validation
    assert summary.passed is True
    assert summary.checks
    assert all(check.passed for check in summary.checks)


def test_invalid_url_scheme_is_rejected() -> None:
    result = _valid()
    source = replace(result.sources[0], url="javascript:alert(1)")
    with pytest.raises(ResearchValidationError):
        validate_research(replace(result, sources=(source,)), blueprint())


def test_invalid_doi_shape_is_rejected() -> None:
    result = _valid()
    source = replace(result.sources[0], doi="not-a-doi")
    with pytest.raises(ResearchValidationError):
        validate_research(replace(result, sources=(source,)), blueprint())


def test_duplicate_source_ids_are_rejected() -> None:
    result = _valid()
    duplicated = result.sources + result.sources
    with pytest.raises(ResearchValidationError):
        validate_research(replace(result, sources=duplicated), blueprint())


def test_finding_with_unknown_source_is_rejected() -> None:
    result = _valid()
    finding = replace(result.findings[0], source_ids=("src-missing",))
    with pytest.raises(ResearchValidationError):
        validate_research(replace(result, findings=(finding,) + result.findings[1:]), blueprint())


def test_non_verbatim_evidence_is_rejected() -> None:
    result = _valid()
    finding = result.findings[0]
    evidence = replace(finding.evidence[0], excerpt="This sentence was never retrieved.")
    finding = replace(finding, evidence=(evidence,))
    with pytest.raises(ResearchValidationError):
        validate_research(replace(result, findings=(finding,) + result.findings[1:]), blueprint())


def test_subject_mismatch_is_rejected() -> None:
    result = _valid()
    with pytest.raises(ResearchValidationError):
        validate_research(replace(result, subject="Civics and Economy"), blueprint())


def test_topic_mismatch_is_rejected() -> None:
    result = _valid()
    with pytest.raises(ResearchValidationError):
        validate_research(replace(result, topic="A different topic"), blueprint())


def test_inconsistent_coverage_claims_are_rejected() -> None:
    result = _valid()
    coverage = replace(result.coverage, findings_total=999)
    with pytest.raises(ResearchValidationError):
        validate_research(replace(result, coverage=coverage), blueprint())


def test_access_level_must_match_content() -> None:
    result = _valid()
    source = replace(result.sources[0], access_level="full_text_reviewed")
    assert source.abstract
    with pytest.raises(ResearchValidationError):
        validate_research(replace(result, sources=(source,)), blueprint())


def test_empty_research_is_valid_but_warned() -> None:
    result = run_pipeline(providers=[FakeProvider("openalex", sources=[])])
    assert result.validation.passed is True
    assert result.validation.warnings
    assert not result.sources
    assert not result.findings
