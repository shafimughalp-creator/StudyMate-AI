"""arXiv source provider (free, no key required; Atom XML API)."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ElementTree

from studymate.research.errors import ResearchProviderError
from studymate.research.providers.base import (
    RawSource,
    clean_text,
    get_response,
    normalize_date,
    normalize_doi,
)

ATOM = "http://www.w3.org/2005/Atom"
ARXIV = "http://arxiv.org/schemas/atom"
_NS = {"a": ATOM, "arxiv": ARXIV}


class ArxivProvider:
    name = "arxiv"
    base_url = "https://export.arxiv.org/api/query"

    def search(self, query: str, *, limit: int = 5, timeout: float = 15.0) -> list[RawSource]:
        response = get_response(
            self.name,
            self.base_url,
            {"search_query": f"all:{query}", "max_results": limit},
            timeout,
            accept="application/atom+xml",
        )
        try:
            root = ElementTree.fromstring(response.text)
        except ElementTree.ParseError as exc:
            raise ResearchProviderError(self.name, "returned unreadable XML") from exc

        sources: list[RawSource] = []
        for entry in root.findall("a:entry", _NS):
            title = clean_text(entry.findtext("a:title", default="", namespaces=_NS), limit=300)
            if not title:
                continue
            authors = tuple(
                name
                for name in (
                    clean_text(author.findtext("a:name", default="", namespaces=_NS), limit=120)
                    for author in entry.findall("a:author", _NS)
                )
                if name
            )
            url = clean_text(entry.findtext("a:id", default="", namespaces=_NS), limit=500)
            match = re.search(r"arxiv\.org/abs/([^v\s/]+)", url)
            full_text_url = f"https://arxiv.org/html/{match.group(1)}" if match else ""
            published_version_doi = normalize_doi(
                entry.findtext("arxiv:doi", default="", namespaces=_NS)
            )
            sources.append(
                RawSource(
                    provider="arxiv",
                    title=title,
                    authors=authors,
                    institution="arXiv",
                    publication_date=normalize_date(
                        entry.findtext("a:published", default="", namespaces=_NS)
                    ),
                    # The arXiv record itself has no DOI; arxiv:doi names the published version.
                    doi="",
                    url=url,
                    abstract=clean_text(entry.findtext("a:summary", default="", namespaces=_NS)),
                    source_type="preprint",
                    peer_review_status="preprint",
                    full_text_url=full_text_url,
                    published_version_doi=published_version_doi,
                    preprint_version=url,
                )
            )
        return sources
