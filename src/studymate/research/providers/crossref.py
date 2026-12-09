"""Crossref source provider (free, no key required)."""

from __future__ import annotations

from typing import Any

from studymate.research.providers.base import (
    RawSource,
    clean_text,
    get_response,
    normalize_doi,
    parse_json_response,
)

_TYPE_MAP = {
    "journal-article": "academic_paper",
    "proceedings-article": "academic_paper",
    "book-chapter": "book_chapter",
    "book": "book_chapter",
    "posted-content": "preprint",
    "report": "government_resource",
}


def _date_from_parts(parts: object) -> str:
    if not isinstance(parts, list) or not parts or not isinstance(parts[0], list):
        return ""
    values = [int(value) for value in parts[0] if isinstance(value, int)]
    if not values:
        return ""
    if len(values) == 1:
        return f"{values[0]:04d}"
    if len(values) == 2:
        return f"{values[0]:04d}-{values[1]:02d}"
    return f"{values[0]:04d}-{values[1]:02d}-{values[2]:02d}"


class CrossrefProvider:
    name = "crossref"
    base_url = "https://api.crossref.org"

    def search(self, query: str, *, limit: int = 5, timeout: float = 15.0) -> list[RawSource]:
        response = get_response(
            self.name,
            f"{self.base_url}/works",
            {"query": query, "rows": limit},
            timeout,
            accept="application/json",
        )
        data = parse_json_response(self.name, response)
        message = data.get("message") if isinstance(data, dict) else None
        items = message.get("items") if isinstance(message, dict) else None
        if not isinstance(items, list):
            from studymate.research.errors import ResearchProviderError

            raise ResearchProviderError(self.name, "unexpected response shape")

        sources: list[RawSource] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            parsed = self._parse(item)
            if parsed is not None:
                sources.append(parsed)
        return sources

    @staticmethod
    def _parse(item: dict[str, Any]) -> RawSource | None:
        titles = item.get("title")
        title = clean_text(titles[0] if isinstance(titles, list) and titles else "", limit=300)
        if not title:
            return None

        authors: list[str] = []
        for author in item.get("author") or []:
            if not isinstance(author, dict):
                continue
            given = clean_text(author.get("given"), limit=80)
            family = clean_text(author.get("family"), limit=80)
            name = " ".join(part for part in (given, family) if part)
            if name:
                authors.append(name)

        doi = normalize_doi(item.get("DOI"))
        url = clean_text(item.get("URL") or (f"https://doi.org/{doi}" if doi else ""), limit=500)
        crossref_type = str(item.get("type") or "").lower()
        source_type = _TYPE_MAP.get(crossref_type, "unknown")
        if crossref_type == "posted-content":
            peer_review = "preprint"
        elif crossref_type in {"journal-article", "proceedings-article", "book-chapter", "book", "report"}:
            # Publication metadata does not prove peer review.
            peer_review = "published_unverified"
        else:
            peer_review = "unknown"

        issued = item.get("issued") if isinstance(item.get("issued"), dict) else {}
        created = item.get("created") if isinstance(item.get("created"), dict) else {}
        publication_date = _date_from_parts(issued.get("date-parts")) or _date_from_parts(
            created.get("date-parts")
        )

        relation = item.get("relation") if isinstance(item.get("relation"), dict) else {}
        published_version_doi = ""
        preprint_relations = relation.get("is-preprint-of")
        if isinstance(preprint_relations, list) and preprint_relations:
            first = preprint_relations[0]
            if isinstance(first, dict):
                published_version_doi = normalize_doi(first.get("id"))

        return RawSource(
            provider="crossref",
            title=title,
            authors=tuple(authors),
            institution=clean_text(item.get("publisher"), limit=200),
            publication_date=publication_date,
            doi=doi,
            url=url,
            abstract=clean_text(item.get("abstract")),
            source_type=source_type,
            peer_review_status=peer_review,
            published_version_doi=published_version_doi,
        )
