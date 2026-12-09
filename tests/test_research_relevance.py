"""Unit tests for blueprint relevance filtering."""

from __future__ import annotations

from dataclasses import replace

from _research_data import blueprint, raw_source
from studymate.analysis.models import CoreConcept
from studymate.research.discovery import to_research_source
from studymate.research.relevance import (
    assess_relevance,
    build_relevance_index,
    filter_sources,
    terms,
)


def test_terms_removes_stopwords_and_short_tokens() -> None:
    result = terms("The binary search tree and its order")
    assert "binary" in result
    assert "tree" in result
    assert "the" not in result
    assert "and" not in result
    assert "its" not in result


def test_relevant_source_is_kept() -> None:
    source = to_research_source(raw_source())
    assessment = assess_relevance(source, build_relevance_index(blueprint()))
    assert assessment.kept is True
    assert assessment.matched_phrases


def test_unrelated_source_is_rejected() -> None:
    source = to_research_source(
        raw_source(
            title="Causes of the French Revolution",
            abstract="Economic hardship and political conflict in eighteenth-century France.",
            doi="10.1/revolution",
        )
    )
    assessment = assess_relevance(source, build_relevance_index(blueprint()))
    assert assessment.kept is False
    assert assessment.reason


def test_generic_single_term_matches_are_rejected() -> None:
    """Regression: 'tree'/'search'/'data' alone must not admit a source."""
    source = to_research_source(
        raw_source(
            title="A survey of tree search methods",
            abstract="This paper surveys search methods in tree structures and data organization.",
            doi="10.1/survey",
            url="https://survey.example",
        )
    )
    assessment = assess_relevance(source, build_relevance_index(blueprint()))
    assert assessment.kept is False


def test_adjacent_blueprint_phrase_is_kept() -> None:
    source = to_research_source(
        raw_source(
            title="Binary search tree balancing",
            abstract="Balancing keeps operations logarithmic in a binary search tree.",
            doi="10.1/bst",
            url="https://bst.example",
        )
    )
    assessment = assess_relevance(source, build_relevance_index(blueprint()))
    assert assessment.kept is True
    assert any("binary search" in phrase for phrase in assessment.matched_phrases)


def test_light_stemming_matches_amortized_and_amortization() -> None:
    customized = replace(
        blueprint(),
        core_concepts=(CoreConcept("Amortized Analysis", "Aggregate cost of table expansion operations.", "Core"),),
    )
    source = to_research_source(
        raw_source(
            title="Amortization analysis of dynamic tables",
            abstract="We study the amortization analysis of table expansion.",
            doi="10.1/amort",
            url="https://amort.example",
        )
    )
    assessment = assess_relevance(source, build_relevance_index(customized))
    assert assessment.kept is True
    assert any("amort analysis" in phrase for phrase in assessment.matched_phrases)


def test_old_foundational_source_is_not_rejected_for_age() -> None:
    source = to_research_source(
        raw_source(
            title="Binary search tree ordering",
            publication_date="1962-01-01",
            abstract="The binary search tree ordering invariant supports efficient search.",
        )
    )
    assessment = assess_relevance(source, build_relevance_index(blueprint()))
    assert assessment.kept is True


def test_filter_preserves_order_and_reports_both_groups() -> None:
    relevant = to_research_source(raw_source())
    unrelated = to_research_source(
        raw_source(title="Photosynthesis", abstract="Chlorophyll converts light.", doi="10.1/bio", url="https://bio.example")
    )
    kept, rejected, assessments = filter_sources((relevant, unrelated), blueprint())
    assert kept == (relevant,)
    assert rejected == (unrelated,)
    assert set(assessments) == {relevant.source_id, unrelated.source_id}


def test_generic_blueprint_phrases_do_not_admit_noise() -> None:
    """Regression: 'practical implementation'-style phrases are too generic."""
    from _phase3_data import valid_in_scope_payload

    from studymate.analysis.models import Subtopic
    from studymate.analysis.validation import validate_topic_analysis
    from studymate.config.subjects import get_subject_by_name, load_subjects

    subject = get_subject_by_name("Data Structures", load_subjects())
    tailored = replace(
        blueprint(),
        subtopics=(Subtopic("Practical Implementation", "Hands-on coding.", "Build it."),),
    )
    source = to_research_source(
        raw_source(
            title="Antenna control systems",
            abstract="We describe a practical implementation of the antenna control system.",
            doi="10.1/antenna",
            url="https://antenna.example",
        )
    )
    assessment = assess_relevance(source, build_relevance_index(tailored))
    assert assessment.kept is False


def test_adjacent_context_source_is_rejected() -> None:
    """Regression: vocabulary overlap without topic-specific evidence must fail."""
    source = to_research_source(
        raw_source(
            title="Antenna array signal processing",
            abstract="Phased array systems require careful analysis of dynamic range and data structures for control.",
            doi="10.1234/ant",
            url="https://ant.example",
        )
    )
    assessment = assess_relevance(source, build_relevance_index(blueprint()))
    assert assessment.kept is False
    assert "generic" in assessment.reason.lower() or "insufficiently specific" in assessment.reason.lower()


def test_assessment_records_dimensions_explanations_and_limitations() -> None:
    source = to_research_source(raw_source())
    assessment = assess_relevance(source, build_relevance_index(blueprint()))
    assert set(assessment.dimensions) == {
        "topic_alignment",
        "concept_alignment",
        "objective_alignment",
        "technical_alignment",
        "expansion_alignment",
        "evidence_available",
    }
    assert assessment.reason
    assert assessment.limitations
    assert any("lexical" in item.lower() for item in assessment.limitations)


def test_multiple_blueprint_concepts_are_recorded() -> None:
    source = to_research_source(
        raw_source(
            title="Ordering invariant and in-order traversal",
            abstract="The ordering invariant guarantees that in-order traversal visits keys in sorted order.",
            doi="10.1234/two",
            url="https://two.example",
        )
    )
    assessment = assess_relevance(source, build_relevance_index(blueprint()))
    assert assessment.kept is True
    assert len(assessment.matched_concepts) >= 2
