"""OpenAlex source provider (free, no key required)."""

from __future__ import annotations

from typing import Any

from studymate.research.providers.base import (
    RawSource,
    clean_text,
    get_response,
    normalize_date,
    normalize_doi,
    parse_json_response,
)

_TYPE_MAP = {
    "article": "academic_paper",
    "review": "academic_paper",
    "book": "book_chapter",
    "book-chapter": "book_chapter",
    "preprint": "preprint",
    "dissertation": "academic_paper",
}


def _abstract_from_inverted_index(index: object) -> str:
    """Reconstruct plain abstract text from OpenAlex's inverted index."""
    if not isinstance(index, dict):
        return ""
    positioned: list[tuple[int, str]] = []
    for word, positions in index.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        for position in positions:
            if isinstance(position, int):
                positioned.append((position, word))
    positioned.sort(key=lambda item: item[0])
    return " ".join(word for _, word in positioned)


class OpenAlexProvider:
    name = "openalex"
    base_url = "https://api.openalex.org"

    def search(self, query: str, *, limit: int = 5, timeout: float = 15.0) -> list[RawSource]:
        response = get_response(
            self.name,
            f"{self.base_url}/works",
            {"search": query, "per-page": limit},
            timeout,
            accept="application/json",
        )
        data = parse_json_response(self.name, response)
        results = data.get("results") if isinstance(data, dict) else None
        if not isinstance(results, list):
            from studymate.research.errors import ResearchProviderError

            raise ResearchProviderError(self.name, "unexpected response shape")

        sources: list[RawSource] = []
        for item in results:
            if not isinstance(item, dict):
                continue
            parsed = self._parse(item)
            if parsed is not None:
                sources.append(parsed)
        return sources

    @staticmethod
    def _parse(item: dict[str, Any]) -> RawSource | None:
        title = clean_text(item.get("display_name") or item.get("title"), limit=300)
        if not title:
            return None

        doi = normalize_doi(item.get("doi"))
        location = item.get("primary_location") if isinstance(item.get("primary_location"), dict) else {}
        host = location.get("source") if isinstance(location.get("source"), dict) else {}
        institution = clean_text(
            host.get("host_organization_name") or host.get("display_name"), limit=200
        )
        url = clean_text(
            location.get("landing_page_url")
            or (f"https://doi.org/{doi}" if doi else "")
            or item.get("id"),
            limit=500,
        )
        authors: list[str] = []
        for authorship in item.get("authorships") or []:
            if isinstance(authorship, dict):
                author = authorship.get("author") if isinstance(authorship.get("author"), dict) else {}
                name = clean_text(author.get("display_name"), limit=120)
                if name:
                    authors.append(name)

        open_access = item.get("open_access") if isinstance(item.get("open_access"), dict) else {}
        best_oa = item.get("best_oa_location") if isinstance(item.get("best_oa_location"), dict) else {}
        full_text_url = clean_text(
            open_access.get("oa_url") or best_oa.get("landing_page_url") or best_oa.get("pdf_url"),
            limit=500,
        )

        openalex_type = str(item.get("type") or "").lower()
        if openalex_type == "preprint":
            peer_review_status = "preprint"
        elif openalex_type in {"article", "review", "book", "book-chapter", "dissertation"}:
            peer_review_status = "published_unverified"
        else:
            peer_review_status = "unknown"

        return RawSource(
            provider="openalex",
            title=title,
            authors=tuple(authors),
            institution=institution,
            publication_date=normalize_date(item.get("publication_date") or item.get("publication_year")),
            doi=doi,
            url=url,
            abstract=clean_text(_abstract_from_inverted_index(item.get("abstract_inverted_index"))),
            source_type=_TYPE_MAP.get(openalex_type, "unknown"),
            peer_review_status=peer_review_status,
            full_text_url=full_text_url,
        )
