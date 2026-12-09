"""Unit tests for the transparent credibility assessment."""

from __future__ import annotations

from _research_data import raw_source
from studymate.research.credibility import assess_credibility
from studymate.research.models import CREDIBILITY_ASSESSMENTS


def test_full_metadata_is_metadata_rich() -> None:
    assessment = assess_credibility(raw_source())
    # Peer-review metadata never adds "quality" points.
    assert assessment.heuristic_score == 90
    assert assessment.assessment == "metadata_rich"
    names = [signal.name for signal in assessment.verified_signals]
    assert {"source_type", "persistent_identifier", "publisher_or_institution", "publication_date", "authors", "url"} <= set(names)
    assert all(signal.verified for signal in assessment.verified_signals)


def test_missing_publisher_is_reported_as_a_limitation() -> None:
    assessment = assess_credibility(raw_source(institution="", doi="", publication_date="", authors=()))
    joined = " ".join(assessment.limitations).lower()
    assert "publisher or institution is unknown" in joined
    assert "no doi" in joined
    assert "no publication date" in joined
    assert "no author" in joined


def test_invalid_doi_is_not_hidden() -> None:
    # Credibility records what metadata says; shape validation happens in the research validator.
    assessment = assess_credibility(raw_source(doi="not-a-doi"))
    assert any(signal.name == "persistent_identifier" for signal in assessment.verified_signals)
    from studymate.research.models import ResearchSource

    assert assessment.assessment in CREDIBILITY_ASSESSMENTS


def test_preprint_peer_review_is_unverified_and_labelled() -> None:
    assessment = assess_credibility(raw_source(peer_review_status="preprint", source_type="preprint"))
    peer = [signal for signal in assessment.unverified_signals if signal.name == "peer_review"]
    assert peer and peer[0].verified is False
    assert any("not peer reviewed" in item.lower() for item in assessment.limitations)


def test_published_article_peer_review_is_not_independently_verified() -> None:
    assessment = assess_credibility(raw_source(peer_review_status="published_unverified"))
    assert any("not independently verified" in item.lower() for item in assessment.limitations)
    assert not any(
        signal.name == "peer_review" and signal.verified
        for signal in assessment.verified_signals
    )


def test_unknown_publication_status_stays_unknown() -> None:
    assessment = assess_credibility(raw_source(peer_review_status="unknown"))
    assert any("not independently verified" in item.lower() for item in assessment.limitations)


def test_heuristic_score_is_explicitly_not_a_quality_rating() -> None:
    assessment = assess_credibility(raw_source())
    assert any("not an academic-quality rating" in item.lower() for item in assessment.limitations)


def test_assessment_is_deterministic_and_bounded() -> None:
    first = assess_credibility(raw_source())
    second = assess_credibility(raw_source())
    assert first == second
    assert 0 <= first.heuristic_score <= 100
    assert first.assessment in CREDIBILITY_ASSESSMENTS
