"""Unit tests for deterministic evidence extraction."""

from __future__ import annotations

from _research_data import BST_ABSTRACT, blueprint, raw_source
from studymate.research.discovery import to_research_source
from studymate.research.extraction import extract_findings, split_sentences


def _source(**overrides):
    return to_research_source(raw_source(**overrides))


def test_finding_is_created_from_a_matching_sentence() -> None:
    findings = extract_findings((_source(),), blueprint())
    assert findings
    for finding in findings:
        assert finding.support_status == "directly_supported"
        assert finding.source_ids
        assert finding.evidence
        for evidence in finding.evidence:
            assert evidence.direct_quote is True
            assert evidence.excerpt in BST_ABSTRACT


def test_no_finding_without_term_match() -> None:
    source = _source(
        title="Marine biology",
        abstract="Coral reefs support many species of fish and invertebrates in warm oceans.",
        doi="10.1/bio",
    )
    assert extract_findings((source,), blueprint()) == ()


def test_no_finding_without_an_abstract() -> None:
    assert extract_findings((_source(abstract=""),), blueprint()) == ()


def test_identical_sentences_from_two_sources_merge_attribution() -> None:
    first = _source(doi="10.1/one", url="https://one.example")
    second = _source(doi="10.1/two", url="https://two.example")
    findings = extract_findings((first, second), blueprint())
    merged = [finding for finding in findings if len(finding.source_ids) == 2]
    assert merged
    assert len(merged[0].evidence) == 2


def test_statements_are_bounded() -> None:
    findings = extract_findings((_source(),), blueprint())
    assert all(len(finding.statement) <= 400 for finding in findings)


def test_split_sentences_handles_punctuation() -> None:
    assert split_sentences("One. Two! Three?") == ["One.", "Two!", "Three?"]


def test_one_sentence_supports_at_most_one_reference() -> None:
    """Regression: the same abstract sentence must not be duplicated across refs."""
    sentence = "The binary search tree ordering invariant supports in-order traversal in sorted order."
    source = _source(abstract=sentence, title="BST ordering and traversal")
    findings = extract_findings((source,), blueprint())
    statements = [finding.statement for finding in findings]
    assert statements.count(sentence) == 1
