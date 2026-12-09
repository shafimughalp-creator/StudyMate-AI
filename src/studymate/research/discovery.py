"""Source discovery: provider fan-out, normalization, and de-duplication."""

from __future__ import annotations

import time
from dataclasses import dataclass, replace
from urllib.parse import urlsplit, urlunsplit

from studymate.config.settings import ResearchSettings
from studymate.research.errors import ResearchProviderError
from studymate.research.models import ResearchSource, make_source_id
from studymate.research.providers.base import RawSource, SourceProvider
from studymate.research.query_planner import ResearchQuery


@dataclass(frozen=True, slots=True)
class DiscoveryOutcome:
    sources: tuple[ResearchSource, ...]
    provider_errors: tuple[str, ...] = ()
    providers_queried: tuple[str, ...] = ()
    raw_count: int = 0
    queries: tuple[str, ...] = ()


def normalize_url(value: str) -> str:
    """Canonicalize a URL for de-duplication only (metadata is preserved)."""
    text = (value or "").strip()
    if not text:
        return ""
    parts = urlsplit(text)
    if not parts.scheme or not parts.netloc:
        return text
    return urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, "")
    )


def _dedupe_key(source: RawSource) -> str:
    if source.doi.strip():
        return f"doi:{source.doi.strip().casefold()}"
    url = normalize_url(source.url)
    if url:
        return f"url:{url.casefold()}"
    return f"title:{' '.join(source.title.casefold().split())}"


def _metadata_richness(source: RawSource) -> tuple[int, int]:
    fields = [source.doi, source.url, source.institution, source.publication_date, source.abstract]
    return (len(source.abstract), sum(1 for field in fields if field))


def dedupe_sources(raw_sources: list[RawSource]) -> list[RawSource]:
    """Keep the richest record per DOI/URL/title and preserve first-seen order."""
    best: dict[str, RawSource] = {}
    order: list[str] = []
    for source in raw_sources:
        key = _dedupe_key(source)
        if key not in best:
            best[key] = source
            order.append(key)
        elif _metadata_richness(source) > _metadata_richness(best[key]):
            best[key] = source
    return [best[key] for key in order]


def to_research_source(raw: RawSource) -> ResearchSource:
    """Normalize a provider record into a typed research source."""
    access_level = "abstract_reviewed" if raw.abstract.strip() else "metadata_only"
    return ResearchSource(
        source_id=make_source_id(doi=raw.doi, url=raw.url, title=raw.title),
        provider=raw.provider,
        source_type=raw.source_type,
        title=raw.title,
        authors=raw.authors,
        institution=raw.institution,
        publication_date=raw.publication_date,
        doi=raw.doi,
        url=raw.url,
        abstract=raw.abstract,
        peer_review_status=raw.peer_review_status,
        access_level=access_level,
        full_text_url=raw.full_text_url,
        published_version_doi=raw.published_version_doi,
        preprint_version=raw.preprint_version,
    )


def link_preprint_versions(sources: list[RawSource]) -> list[RawSource]:
    """Collapse a preprint into its published record when a DOI link exists.

    The link comes only from provider-reported identifiers (arXiv ``arxiv:doi``
    or Crossref ``is-preprint-of``), never from title similarity.
    """
    doi_to_index = {source.doi.casefold(): index for index, source in enumerate(sources) if source.doi}
    skip: set[int] = set()
    preprint_versions: dict[int, str] = {}

    for index, source in enumerate(sources):
        if source.peer_review_status != "preprint":
            continue
        target = source.published_version_doi.strip().casefold()
        if not target or target not in doi_to_index:
            continue
        published_index = doi_to_index[target]
        if published_index == index:
            continue
        skip.add(index)
        preprint_versions[published_index] = source.preprint_version or source.url

    linked: list[RawSource] = []
    for index, source in enumerate(sources):
        if index in skip:
            continue
        if index in preprint_versions:
            source = replace(source, preprint_version=preprint_versions[index])
        linked.append(source)
    return linked


def discover_sources(
    queries: tuple[ResearchQuery, ...],
    providers: list[SourceProvider],
    settings: ResearchSettings,
) -> DiscoveryOutcome:
    """Query every provider for every planned query, containing failures.

    A failing provider never aborts the pipeline: its error is recorded and the
    remaining providers still contribute. No retries are performed.
    """
    raw_sources: list[RawSource] = []
    provider_errors: list[str] = []
    queried: list[str] = []
    last_request_at: dict[str, float] = {}

    for query in queries:
        for provider in providers:
            name = getattr(provider, "name", type(provider).__name__)
            if name not in queried:
                queried.append(name)
            # Respect documented per-provider pacing (arXiv asks for 3s between calls).
            interval = settings.arxiv_min_interval_seconds if name == "arxiv" else 0.0
            if interval and name in last_request_at:
                remaining = interval - (time.monotonic() - last_request_at[name])
                if remaining > 0:
                    time.sleep(remaining)
            last_request_at[name] = time.monotonic()
            try:
                raw_sources.extend(
                    provider.search(
                        query.text,
                        limit=settings.max_results_per_provider,
                        timeout=settings.request_timeout_seconds,
                    )
                )
            except ResearchProviderError as exc:
                if str(exc.provider) not in provider_errors:
                    provider_errors.append(str(exc.provider))
            except Exception:  # defensive: a provider bug must not break the pipeline
                if name not in provider_errors:
                    provider_errors.append(name)

    deduped = link_preprint_versions(dedupe_sources(raw_sources))
    return DiscoveryOutcome(
        sources=tuple(to_research_source(source) for source in deduped),
        provider_errors=tuple(provider_errors),
        providers_queried=tuple(queried),
        raw_count=len(raw_sources),
        queries=tuple(query.text for query in queries),
    )
