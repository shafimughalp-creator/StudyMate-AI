"""Evidence-based peer-review classification.

Distinction enforced here:

- **Journal-level policy evidence** (for example a journal's stated review
  policy) says something about the venue, never about a specific article.
- **Article-specific evidence** would be needed to claim that a particular
  article completed peer review.

The current free, keyless providers supply no article-specific peer-review
evidence, so ``peer_reviewed_verified`` is never assigned from metadata alone.
A preprint-to-publication relationship is preserved separately.
"""

from __future__ import annotations

from studymate.research.models import PeerReviewEvidence


def classify_peer_review(source) -> PeerReviewEvidence:  # noqa: ANN001 - RawSource/ResearchSource
    """Return an explicit, conservative peer-review evidence record."""
    status = getattr(source, "peer_review_status", "unknown")
    published_version_doi = getattr(source, "published_version_doi", "")
    publication_record = getattr(source, "institution", "") or "provider metadata"

    if status == "preprint":
        uncertainties = ["No published version was verified."]
        if published_version_doi:
            uncertainties = [
                f"A published version DOI was reported ({published_version_doi}) "
                "but was not independently verified."
            ]
        return PeerReviewEvidence(
            status="preprint",
            evidence_level="none",
            publication_record="Preprint record",
            evidence_description="The record is a preprint; preprints are not peer reviewed.",
            uncertainties=tuple(uncertainties),
        )

    if status == "published_unverified":
        return PeerReviewEvidence(
            status="published_unverified",
            evidence_level="none",
            publication_record=publication_record,
            evidence_description=(
                "Publication metadata (publisher, DOI, document type) exists, but it does "
                "not establish that this article completed peer review."
            ),
            uncertainties=(
                "Peer-review status not independently verified.",
                "Journal reputation is not article-level evidence.",
            ),
        )

    if status == "peer_reviewed_verified":
        # Downgraded unless article-specific evidence is present. No current
        # provider can supply such evidence, so never convert unknown to verified.
        return PeerReviewEvidence(
            status="published_unverified",
            evidence_level="none",
            publication_record=publication_record,
            evidence_description=(
                "A verified peer-review claim requires article-specific evidence, which was "
                "not available; the claim was downgraded rather than assumed."
            ),
            uncertainties=("Peer-review status not independently verified.",),
        )

    return PeerReviewEvidence(
        status="unknown",
        evidence_level="none",
        publication_record=publication_record,
        evidence_description="No publication record was available to assess peer review.",
        uncertainties=("Peer-review status not independently verified.",),
    )


def journal_policy_evidence(journal_name: str, policy_source: str, policy_url: str) -> PeerReviewEvidence:
    """Journal-level policy evidence can never promote an article to verified."""
    return PeerReviewEvidence(
        status="published_unverified",
        evidence_level="journal_policy",
        verification_source=policy_source,
        verification_url=policy_url,
        publication_record=journal_name,
        evidence_description=(
            f"Journal-level policy evidence for {journal_name}: it describes the venue, "
            "not this specific article."
        ),
        uncertainties=(
            "Journal policy does not prove that this article was peer reviewed.",
            "Peer-review status not independently verified.",
        ),
    )
