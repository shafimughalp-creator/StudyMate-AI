"""Peer-review classification tests: claims must match available evidence."""

from __future__ import annotations

from dataclasses import replace

import pytest

from _research_data import raw_source, run_pipeline
from studymate.research.models import PEER_REVIEW_STATUSES
from studymate.research.providers.arxiv import ArxivProvider
from studymate.research.providers.crossref import CrossrefProvider
from studymate.research.providers.openalex import OpenAlexProvider
from studymate.research.validation import validate_research
from studymate.ui.research_section import _source_html


class FakeResponse:
    def __init__(self, payload=None, text: str = "") -> None:
        self.status_code = 200
        self._payload = payload if payload is not None else {}
        self.text = text

    def json(self):
        return self._payload


def _patch_get(monkeypatch, response) -> None:
    monkeypatch.setattr(
        "studymate.research.providers.base.requests.get", lambda *a, **k: response
    )


def test_arxiv_is_a_preprint(monkeypatch) -> None:
    xml = """<feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <id>http://arxiv.org/abs/2401.00001v1</id><title>Tree paper</title>
      <summary>An abstract.</summary><author><name>A</name></author>
    </entry></feed>"""
    _patch_get(monkeypatch, FakeResponse(text=xml))
    sources = ArxivProvider().search("trees", limit=1, timeout=1)
    assert sources[0].peer_review_status == "preprint"


def test_crossref_journal_article_is_published_but_unverified(monkeypatch) -> None:
    payload = {"message": {"items": [{"title": ["A journal paper"], "DOI": "10.1234/j", "type": "journal-article"}]}}
    _patch_get(monkeypatch, FakeResponse(payload))
    sources = CrossrefProvider().search("x", limit=1, timeout=1)
    assert sources[0].peer_review_status == "published_unverified"


def test_crossref_posted_content_is_a_preprint(monkeypatch) -> None:
    payload = {"message": {"items": [{"title": ["A preprint"], "DOI": "10.1234/p", "type": "posted-content"}]}}
    _patch_get(monkeypatch, FakeResponse(payload))
    assert CrossrefProvider().search("x", limit=1, timeout=1)[0].peer_review_status == "preprint"


def test_openalex_article_is_not_marked_peer_reviewed(monkeypatch) -> None:
    payload = {"results": [{"display_name": "Article", "type": "article", "id": "https://openalex.org/W1"}]}
    _patch_get(monkeypatch, FakeResponse(payload))
    assert OpenAlexProvider().search("x", limit=1, timeout=1)[0].peer_review_status == "published_unverified"


def test_openalex_preprint_is_a_preprint(monkeypatch) -> None:
    payload = {"results": [{"display_name": "Preprint", "type": "preprint", "id": "https://openalex.org/W2"}]}
    _patch_get(monkeypatch, FakeResponse(payload))
    assert OpenAlexProvider().search("x", limit=1, timeout=1)[0].peer_review_status == "preprint"


def test_no_provider_claims_verified_peer_review() -> None:
    assert "peer_reviewed_verified" in PEER_REVIEW_STATUSES
    # Verified status requires separate evidence; sample provider records never set it.
    assert raw_source().peer_review_status != "peer_reviewed_verified"


def test_validator_rejects_unbacked_peer_review_claim() -> None:
    from _research_data import blueprint

    result = run_pipeline()
    source = replace(result.sources[0], peer_review_status="peer_reviewed_verified")
    corrupted = replace(result, sources=(source,))
    with pytest.raises(Exception) as excinfo:
        validate_research(corrupted, blueprint())
    assert "peer_review_claims_are_evidence_backed" in str(excinfo.value)


def test_ui_labels_never_claim_verified_peer_review_without_evidence() -> None:
    result = run_pipeline()
    base = result.sources[0]
    preprint_html = _source_html(replace(base, peer_review_status="preprint"))
    published_html = _source_html(replace(base, peer_review_status="published_unverified"))
    unknown_html = _source_html(replace(base, peer_review_status="unknown"))
    assert "Preprint (not peer reviewed)" in preprint_html
    assert "not independently verified" in published_html
    assert "not independently verified" in unknown_html
    assert "Peer reviewed (verified)" not in preprint_html


# ---------------------------------------------------------------------------
# Preprint-to-publication linkage and evidence levels
# ---------------------------------------------------------------------------


def test_preprint_is_linked_to_its_published_version() -> None:
    from _research_data import raw_source
    from studymate.research.discovery import link_preprint_versions

    preprint = raw_source(
        doi="", url="https://arxiv.org/abs/2401.00001", peer_review_status="preprint",
        published_version_doi="10.1234/published", preprint_version="https://arxiv.org/abs/2401.00001",
        title="Preprint title",
    )
    published = raw_source(doi="10.1234/published", title="Published title")
    linked = link_preprint_versions([preprint, published])
    assert len(linked) == 1
    assert linked[0].doi == "10.1234/published"
    assert linked[0].preprint_version == "https://arxiv.org/abs/2401.00001"


def test_title_similarity_does_not_link_versions() -> None:
    from _research_data import raw_source
    from studymate.research.discovery import link_preprint_versions

    preprint = raw_source(doi="", peer_review_status="preprint", published_version_doi="", title="Same title")
    published = raw_source(doi="10.1234/published", title="Same title")
    assert len(link_preprint_versions([preprint, published])) == 2


def test_journal_policy_evidence_never_promotes_to_verified() -> None:
    from studymate.research.peer_review import journal_policy_evidence

    evidence = journal_policy_evidence("Journal of Testing", "DOAJ", "https://doaj.org/toc/1234-5678")
    assert evidence.status == "published_unverified"
    assert evidence.evidence_level == "journal_policy"
    assert any("does not prove" in item.lower() for item in evidence.uncertainties)


def test_classify_peer_review_statuses() -> None:
    from _research_data import raw_source
    from studymate.research.peer_review import classify_peer_review

    preprint = classify_peer_review(raw_source(peer_review_status="preprint"))
    assert preprint.status == "preprint"
    published = classify_peer_review(raw_source(peer_review_status="published_unverified"))
    assert published.status == "published_unverified"
    unknown = classify_peer_review(raw_source(peer_review_status="unknown"))
    assert unknown.status == "unknown"


def test_unverified_published_doi_is_stated_not_assumed() -> None:
    from _research_data import raw_source
    from studymate.research.peer_review import classify_peer_review

    evidence = classify_peer_review(
        raw_source(peer_review_status="preprint", published_version_doi="10.1234/claimed")
    )
    assert any("10.1234/claimed" in item and "not independently verified" in item for item in evidence.uncertainties)


def test_verified_claim_requires_article_specific_evidence_with_url() -> None:
    from _research_data import blueprint, run_pipeline
    from studymate.research.models import PeerReviewEvidence
    from studymate.research.validation import validate_research

    result = run_pipeline()
    source = replace(
        result.sources[0],
        peer_review_status="peer_reviewed_verified",
        peer_review_evidence=PeerReviewEvidence(
            "peer_reviewed_verified",
            evidence_level="journal_policy",
            verification_url="https://journal.example/policy",
        ),
    )
    with pytest.raises(Exception) as excinfo:
        validate_research(replace(result, sources=(source,)), blueprint())
    assert "peer_review_claims_are_evidence_backed" in str(excinfo.value)


def test_article_specific_evidence_is_accepted() -> None:
    from _research_data import blueprint, run_pipeline
    from studymate.research.models import PeerReviewEvidence
    from studymate.research.validation import validate_research

    result = run_pipeline()
    source = replace(
        result.sources[0],
        peer_review_status="peer_reviewed_verified",
        peer_review_evidence=PeerReviewEvidence(
            "peer_reviewed_verified",
            evidence_level="article_specific",
            verification_source="Publisher article record",
            verification_url="https://publisher.example/article/1",
        ),
    )
    summary = validate_research(replace(result, sources=(source,)), blueprint())
    assert summary.passed is True
