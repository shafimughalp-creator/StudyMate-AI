"""Transparent, evidence-based source credibility assessment.

Verified signals are facts taken directly from provider metadata. Unverified
signals are inferences that cannot be independently confirmed here. The
heuristic score is an internal metadata-richness indicator -- it is **not** an
academic-quality rating and never proves that a paper's conclusions are right.

Heuristic score inputs (0-100, documented):

| Signal | Points |
| --- | --- |
| Recognised source type (paper/book/official docs/education/government) | +30 |
| Preprint type | +15 |
| Persistent identifier (DOI) present | +20 |
| Publisher or institution present | +10 |
| Publication date present | +10 |
| Authors present | +10 |
| http(s) URL present | +10 |

Assessment labels: ``metadata_rich`` >= 70, ``metadata_partial`` >= 40,
``metadata_insufficient`` otherwise. Old, new, or highly cited sources receive
no special treatment.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from studymate.research.models import CredibilitySignal, SourceCredibility

_TYPE_POINTS = {
    "academic_paper": 30,
    "book_chapter": 30,
    "official_documentation": 30,
    "government_resource": 30,
    "educational_resource": 30,
    "preprint": 15,
    "unknown": 0,
}

_RICH_THRESHOLD = 70
_PARTIAL_THRESHOLD = 40


def _has_http_url(value: str) -> bool:
    parts = urlsplit(value or "")
    return parts.scheme in {"http", "https"} and bool(parts.netloc)


def assess_credibility(source) -> SourceCredibility:  # noqa: ANN001 - RawSource or ResearchSource
    """Evaluate a source using only metadata that is actually present."""
    verified: list[CredibilitySignal] = []
    unverified: list[CredibilitySignal] = []
    limitations: list[str] = []

    type_points = _TYPE_POINTS.get(source.source_type, 0)
    if source.source_type != "unknown":
        verified.append(
            CredibilitySignal(
                "source_type", source.source_type, "Document type reported by the provider."
            )
        )
    else:
        limitations.append("The document type could not be established from provider metadata.")
    score = type_points

    if source.doi:
        score += 20
        verified.append(
            CredibilitySignal("persistent_identifier", source.doi, "DOI present in provider metadata.")
        )
    else:
        limitations.append("No DOI or persistent identifier was available.")

    if source.institution:
        score += 10
        verified.append(
            CredibilitySignal("publisher_or_institution", source.institution, "Reported by the provider.")
        )
    else:
        limitations.append("Publisher or institution is unknown.")

    if source.publication_date:
        score += 10
        verified.append(
            CredibilitySignal("publication_date", source.publication_date, "Reported by the provider.")
        )
    else:
        limitations.append("No publication date was available.")

    if source.authors:
        score += 10
        verified.append(
            CredibilitySignal("authors", f"{len(source.authors)} author(s)", "Reported by the provider.")
        )
    else:
        limitations.append("No author metadata was available.")

    if _has_http_url(source.url):
        score += 10
        verified.append(CredibilitySignal("url", "http(s)", "A well-formed URL is present."))
    else:
        limitations.append("No valid http(s) URL was available.")

    if source.peer_review_status == "peer_reviewed_verified":
        unverified.append(
            CredibilitySignal(
                "peer_review",
                "claimed verified",
                "A peer-review claim is only accepted with separate evidence.",
                verified=False,
            )
        )
    elif source.peer_review_status == "preprint":
        unverified.append(
            CredibilitySignal("peer_review", "preprint", "Preprints are not peer reviewed.", verified=False)
        )
        limitations.append("Preprint: not peer reviewed.")
    elif source.peer_review_status == "published_unverified":
        unverified.append(
            CredibilitySignal(
                "peer_review",
                "published, unverified",
                "Publication metadata does not prove peer review.",
                verified=False,
            )
        )
        limitations.append("Peer-review status not independently verified.")
    else:
        unverified.append(
            CredibilitySignal("peer_review", "unknown", "No peer-review evidence.", verified=False)
        )
        limitations.append("Peer-review status not independently verified.")

    score = max(0, min(100, score))
    if score >= _RICH_THRESHOLD:
        assessment = "metadata_rich"
    elif score >= _PARTIAL_THRESHOLD:
        assessment = "metadata_partial"
    else:
        assessment = "metadata_insufficient"

    limitations.append(
        "The heuristic score measures metadata richness only; it is not an academic-quality rating."
    )

    return SourceCredibility(
        assessment=assessment,
        heuristic_score=score,
        verified_signals=tuple(verified),
        unverified_signals=tuple(unverified),
        limitations=tuple(dict.fromkeys(limitations)),
    )
