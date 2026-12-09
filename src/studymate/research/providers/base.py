"""Base types and shared helpers for research source providers.

All providers return normalized :class:`RawSource` records. Retrieved content is
untrusted external data: it is cleaned and bounded here and never treated as
instructions.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Protocol

import requests

from studymate.research.errors import ResearchProviderError

USER_AGENT = "StudyMateAI/1.0 (academic research engine; free APIs only)"

_TAG_PATTERN = re.compile(r"<[^>]+>")
_WHITESPACE_PATTERN = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class RawSource:
    """Provider-normalized source metadata (untrusted external data)."""

    provider: str
    title: str
    authors: tuple[str, ...] = ()
    institution: str = ""
    publication_date: str = ""
    doi: str = ""
    url: str = ""
    abstract: str = ""
    source_type: str = "unknown"
    peer_review_status: str = "unknown"
    full_text_url: str = ""
    published_version_doi: str = ""
    preprint_version: str = ""


class SourceProvider(Protocol):
    """Contract every research source provider satisfies."""

    name: str

    def search(self, query: str, *, limit: int, timeout: float) -> list[RawSource]:
        """Return normalized sources for a query."""


def clean_text(value: object, *, limit: int = 2000) -> str:
    """Strip markup/entities, collapse whitespace, and bound the length."""
    if value is None:
        return ""
    text = str(value)
    text = _TAG_PATTERN.sub(" ", text)
    text = html.unescape(text)
    text = _WHITESPACE_PATTERN.sub(" ", text).strip()
    return text[:limit]


def normalize_doi(value: object) -> str:
    """Extract a bare DOI from a DOI URL or prefixed string."""
    text = clean_text(value, limit=300)
    lowered = text.lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "http://dx.doi.org/", "https://dx.doi.org/", "doi:"):
        if lowered.startswith(prefix):
            return text[len(prefix):].strip()
    return text


def normalize_date(value: object) -> str:
    """Return an ISO-ish date string (YYYY-MM-DD when fully known)."""
    text = clean_text(value, limit=40)
    if not text:
        return ""
    match = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
    if match:
        return match.group(0)
    match = re.match(r"(\d{4})-(\d{2})", text)
    if match:
        return match.group(0)
    match = re.match(r"(\d{4})", text)
    return match.group(1) if match else ""


def get_response(
    provider: str,
    url: str,
    params: dict[str, object],
    timeout: float,
    *,
    accept: str,
) -> requests.Response:
    """Perform one bounded HTTP GET, mapping failures to safe provider errors."""
    try:
        response = requests.get(
            url,
            params=params,
            timeout=timeout,
            headers={"User-Agent": USER_AGENT, "Accept": accept},
        )
    except requests.Timeout as exc:
        raise ResearchProviderError(provider, "request timed out") from exc
    except requests.RequestException as exc:
        raise ResearchProviderError(provider, "network request failed") from exc

    if response.status_code >= 400:
        raise ResearchProviderError(provider, f"HTTP {response.status_code}")
    return response


def parse_json_response(provider: str, response: requests.Response) -> object:
    try:
        return response.json()
    except ValueError as exc:
        raise ResearchProviderError(provider, "returned non-JSON data") from exc
