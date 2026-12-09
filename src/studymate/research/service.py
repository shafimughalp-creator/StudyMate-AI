"""Research orchestration: blueprint -> discovery -> credibility -> relevance
-> open-access full text -> extraction -> organization -> validation -> result."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from typing import Callable

from studymate.analysis.models import TopicAnalysis
from studymate.config.settings import ResearchSettings, load_research_settings
from studymate.research.credibility import assess_credibility
from studymate.research.discovery import discover_sources
from studymate.research.errors import ResearchInputError, ResearchUnavailableError
from studymate.research.extraction import extract_findings
from studymate.research.fulltext import fetch_full_text
from studymate.research.models import (
    RESEARCH_SCHEMA_VERSION,
    ResearchResult,
    ResearchSource,
    ResearchValidationSummary,
)
from studymate.research.organization import (
    build_coverage,
    build_gaps,
    build_limitations,
    build_sections,
)
from studymate.research.peer_review import classify_peer_review
from studymate.research.providers.base import SourceProvider
from studymate.research.providers.factory import build_default_providers
from studymate.research.query_planner import plan_queries
from studymate.research.relevance import RelevanceAssessment, filter_sources
from studymate.research.validation import validate_research


class ResearchService:
    """Runs the Phase 4 research pipeline for one Phase 3 blueprint."""

    def __init__(
        self,
        providers: list[SourceProvider] | None = None,
        settings: ResearchSettings | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.settings = settings or load_research_settings()
        self.providers = list(providers) if providers is not None else build_default_providers(self.settings)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        # Observable: number of open-access full-text documents actually reviewed.
        self.full_text_reviewed = 0

    def _enrich_full_text(
        self,
        sources: tuple[ResearchSource, ...],
        assessments: dict[str, RelevanceAssessment],
    ) -> tuple[ResearchSource, ...]:
        """Fetch at most N openly accessible HTML full texts, most relevant first."""
        limit = max(0, int(self.settings.max_full_text_sources))
        candidates = sorted(
            (
                source
                for source in sources
                if source.full_text_url.startswith(("http://", "https://"))
            ),
            key=lambda source: (
                -(assessments[source.source_id].score if source.source_id in assessments else 0),
                source.source_id,
            ),
        )[:limit]
        candidate_ids = {source.source_id for source in candidates}

        enriched: list[ResearchSource] = []
        for source in sources:
            if source.source_id not in candidate_ids:
                enriched.append(source)
                continue
            outcome = fetch_full_text(
                source.full_text_url,
                timeout=self.settings.request_timeout_seconds,
            )
            if outcome.status == "full_text_reviewed":
                self.full_text_reviewed += 1
                enriched.append(
                    replace(
                        source,
                        access_level="full_text_reviewed",
                        full_text=outcome.text,
                        full_text_sections=outcome.sections,
                        full_text_url=outcome.final_url or source.full_text_url,
                        full_text_format=outcome.document_format,
                        extraction_quality=outcome.extraction_quality,
                    )
                )
            else:
                enriched.append(replace(source, access_level=outcome.status))
        return tuple(enriched)

    def run(self, blueprint: TopicAnalysis) -> ResearchResult:
        if not isinstance(blueprint, TopicAnalysis) or not blueprint.is_in_scope:
            raise ResearchInputError(
                "Research requires a completed in-scope topic blueprint."
            )

        self.full_text_reviewed = 0
        queries = plan_queries(blueprint, max_queries=self.settings.max_queries)
        discovery = discover_sources(queries, self.providers, self.settings)

        if discovery.provider_errors and not discovery.sources:
            raise ResearchUnavailableError()

        assessed = tuple(
            replace(source, credibility=assess_credibility(source))
            for source in discovery.sources
        )
        kept, _rejected, assessments = filter_sources(assessed, blueprint)
        kept = tuple(
            replace(
                source,
                relevance_note=assessments[source.source_id].reason,
                relevance_concepts=assessments[source.source_id].matched_concepts,
                relevance_limitations=assessments[source.source_id].limitations,
            )
            if source.source_id in assessments
            else source
            for source in kept
        )
        kept = self._enrich_full_text(kept, assessments)
        kept = tuple(
            replace(source, peer_review_evidence=classify_peer_review(source))
            for source in kept
        )
        findings = extract_findings(kept, blueprint)

        coverage = build_coverage(
            blueprint=blueprint,
            queries=discovery.queries,
            providers_queried=discovery.providers_queried,
            providers_failed=discovery.provider_errors,
            sources_discovered=discovery.raw_count,
            sources_after_dedupe=len(discovery.sources),
            sources_after_relevance=len(kept),
            sources_with_full_text=sum(1 for source in kept if source.has_full_text),
            findings=findings,
        )
        gaps = build_gaps(coverage=coverage, sources=kept)
        limitations = build_limitations(sources=kept)
        sections = build_sections(
            blueprint,
            kept,
            findings,
            gaps=gaps,
            limitations=limitations,
            coverage=coverage,
        )

        result = ResearchResult(
            schema_version=RESEARCH_SCHEMA_VERSION,
            subject=blueprint.subject,
            topic=blueprint.original_topic,
            blueprint_interpreted_topic=blueprint.interpreted_topic,
            generated_at=self._clock().isoformat(timespec="seconds"),
            sources=kept,
            findings=findings,
            sections=sections,
            coverage=coverage,
            gaps=gaps,
            limitations=limitations,
            validation=ResearchValidationSummary(),
        )

        summary = validate_research(result, blueprint)
        return replace(result, validation=summary)
