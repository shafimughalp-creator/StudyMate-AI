"""Streamlit UI for the Phase 4 research workflow.

All retrieved external content and all model-shaped strings are escaped before
rendering; source links are only emitted for validated http(s) URLs.
"""

from __future__ import annotations

import streamlit as st

from studymate.analysis.state import get_analysis
from studymate.config.settings import ResearchSettings
from studymate.config.subjects import Subject
from studymate.notes.state import clear_notes
from studymate.research.errors import ResearchError
from studymate.research.models import ResearchFinding, ResearchResult, ResearchSource
from studymate.research.service import ResearchService
from studymate.research.state import (
    RESEARCH_ERROR_KEY,
    RESEARCH_PENDING_KEY,
    RESEARCH_STATUS_KEY,
    RESEARCH_STATUS_RUNNING,
    clear_research,
    get_research,
    init_research_state,
    set_research,
    set_research_error,
)
from studymate.ui.components import esc

_ASSESSMENT_LABELS = {
    "metadata_rich": "Rich provider metadata",
    "metadata_partial": "Partial provider metadata",
    "metadata_insufficient": "Insufficient metadata",
}

_ACCESS_LABELS = {
    "full_text_reviewed": "Full text reviewed",
    "abstract_reviewed": "Abstract reviewed",
    "metadata_only": "Metadata only",
    "full_text_unavailable": "Full text unavailable",
    "retrieval_failed": "Full-text retrieval failed",
}

_PEER_REVIEW_LABELS = {
    "peer_reviewed_verified": "Peer reviewed (verified)",
    "preprint": "Preprint (not peer reviewed)",
    "published_unverified": "Published; peer review not independently verified",
    "unknown": "Peer-review status not independently verified",
    "other": "Other research document",
}


def _source_html(source: ResearchSource) -> str:
    credibility = source.credibility
    assessment = _ASSESSMENT_LABELS.get(
        credibility.assessment if credibility else "", "Unassessed"
    )
    score = (
        f"internal heuristic {credibility.heuristic_score}/100" if credibility else "no score"
    )
    assessment_class = credibility.assessment if credibility else "metadata_insufficient"
    meta_bits = " &middot; ".join(
        esc(bit) for bit in (source.institution, source.publication_date, source.doi, source.provider) if bit
    )
    access = _ACCESS_LABELS.get(source.access_level, source.access_level)
    if source.access_level == "full_text_reviewed" and (
        source.full_text_format or source.extraction_quality
    ):
        details = ", ".join(
            bit for bit in (source.full_text_format, source.extraction_quality) if bit
        )
        access = f"{access} ({details})"
    peer = _PEER_REVIEW_LABELS.get(source.peer_review_status, "Peer-review status unknown")
    if source.peer_review_evidence and source.peer_review_evidence.evidence_level == "journal_policy":
        peer = f"{peer} (journal-level evidence only)"
    preprint_line = (
        f'<div class="research-source-note">Preprint version: {esc(source.preprint_version)}</div>'
        if source.preprint_version
        else ""
    )
    concepts = ", ".join(source.relevance_concepts)
    why = (
        f'<div class="research-source-why">{esc(source.relevance_note)}'
        + (f" Concepts: {esc(concepts)}." if concepts else "")
        + "</div>"
        if source.relevance_note or concepts
        else ""
    )
    link = ""
    if source.url.startswith(("http://", "https://")):
        link = f'<a href="{esc(source.url)}" target="_blank" rel="noopener noreferrer">Open source</a>'
    full_text_link = ""
    if source.full_text_url.startswith(("http://", "https://")):
        full_text_link = (
            f' &middot; <a href="{esc(source.full_text_url)}" target="_blank" rel="noopener noreferrer">'
            "Open-access document</a>"
        )
    return (
        '<div class="research-source">'
        '<div class="research-source-head">'
        f'<span class="source-id">{esc(source.source_id)}</span>'
        f'<span class="credibility-tier tier-{esc(assessment_class)}">{esc(assessment)} ({esc(score)})</span>'
        "</div>"
        f'<div class="research-source-title">{esc(source.title)}</div>'
        f'<div class="research-source-meta">{meta_bits}</div>'
        f'<div class="research-source-status">{esc(access)} &middot; {esc(peer)}</div>'
        f"{preprint_line}"
        f"{why}"
        f'<div class="research-source-links">{link}{full_text_link}</div>'
        "</div>"
    )


def _finding_html(finding: ResearchFinding) -> str:
    evidence = "".join(
        f'<blockquote class="evidence-quote">{esc(item.excerpt)}'
        f'<span class="evidence-location"> &mdash; {esc(item.source_id)}, {esc(item.location)}</span></blockquote>'
        for item in finding.evidence
    )
    sources = " ".join(
        f'<span class="finding-source">{esc(source_id)}</span>' for source_id in finding.source_ids
    )
    return (
        '<div class="research-finding">'
        '<div class="finding-head">'
        f'<span class="finding-ref">{esc(finding.blueprint_ref)}</span>'
        f'<span class="finding-status">{esc(finding.support_status)}</span>'
        "</div>"
        f'<p class="finding-statement">{esc(finding.statement)}</p>'
        f"{evidence}"
        f'<div class="finding-sources">{sources}</div>'
        "</div>"
    )


def _research_html(result: ResearchResult) -> str:
    sources_by_id = {source.source_id: source for source in result.sources}
    findings_by_id = {finding.finding_id: finding for finding in result.findings}
    coverage = result.coverage

    chips = [
        f"Sources: {len(result.sources)}",
        f"Findings: {len(result.findings)}",
        f"Providers: {len(coverage.providers_queried) - len(coverage.providers_failed)}/{len(coverage.providers_queried)}",
        f"Coverage: {len(coverage.blueprint_items_with_findings)}/{len(coverage.blueprint_items_considered)} blueprint items",
        f"Full text: {coverage.sources_with_full_text}",
    ]
    chips_html = "".join(f'<span class="research-chip">{esc(chip)}</span>' for chip in chips)

    parts: list[str] = [
        '<div class="research-card" aria-live="polite">',
        '<div class="research-head">',
        '<span class="research-badge">Academic research</span>',
        f'<span class="research-meta">{esc(result.subject)} &middot; For: {esc(result.topic)}</span>',
        "</div>",
        f'<div class="research-tags">{chips_html}</div>',
    ]

    for section in result.sections:
        if section.kind == "sources":
            body = "".join(
                _source_html(sources_by_id[source_id])
                for source_id in section.source_ids
                if source_id in sources_by_id
            )
        elif section.kind in {"coverage", "gaps", "limitations"}:
            body = f"<p>{esc(section.note)}</p>" if section.note else ""
        else:
            body = "".join(
                _finding_html(findings_by_id[finding_id])
                for finding_id in section.finding_ids
                if finding_id in findings_by_id
            )
            if section.note:
                body += f'<p class="research-note">{esc(section.note)}</p>'
        if body:
            parts.append(
                f'<div class="research-section"><h4>{esc(section.title)}</h4>{body}</div>'
            )

    validation = result.validation
    checks_passed = sum(1 for check in validation.checks if check.passed)
    content_note = (
        "Metadata, abstracts, and open-access full text where available; not full study notes."
        if coverage.sources_with_full_text
        else "Metadata and abstracts only; not full study notes."
    )
    parts.append(
        '<div class="research-foot">'
        f"Validation: {'passed' if validation.passed else 'not passed'} "
        f"({checks_passed}/{len(validation.checks)} checks). "
        f"{esc(content_note)}"
        "</div>"
    )
    parts.append("</div>")
    return "".join(parts)


def render_research(*, settings: ResearchSettings, selected_subject: Subject | None) -> None:
    """Render research controls, run a pending search, and display its result."""
    init_research_state(st.session_state)
    analysis = get_analysis(st.session_state)
    can_research = (
        analysis is not None
        and analysis.is_in_scope
        and selected_subject is not None
        and analysis.subject == selected_subject.name
    )

    def _on_research() -> None:
        if analysis is None:
            set_research_error(st.session_state, "Analyze a topic before starting research.")
            return
        clear_notes(st.session_state)
        st.session_state[RESEARCH_PENDING_KEY] = True
        st.session_state[RESEARCH_STATUS_KEY] = RESEARCH_STATUS_RUNNING

    def _on_clear() -> None:
        clear_research(st.session_state)

    if can_research:
        research_col, clear_col = st.columns([2, 1], gap="small")
        with research_col:
            st.button(
                "Research this topic",
                key="research_btn",
                on_click=_on_research,
                width="stretch",
            )
        with clear_col:
            st.button(
                "Clear research",
                key="clear_research_btn",
                on_click=_on_clear,
                width="stretch",
            )
        st.caption(
            "Research searches free academic sources for this blueprint. "
            "It returns attributed findings, not full study notes."
        )

    if (
        st.session_state.get(RESEARCH_PENDING_KEY)
        and st.session_state.get(RESEARCH_STATUS_KEY) == RESEARCH_STATUS_RUNNING
        and analysis is not None
    ):
        with st.spinner("Searching academic sources..."):
            try:
                service = ResearchService(settings=settings)
                result = service.run(analysis)
                set_research(st.session_state, result)
            except ResearchError as exc:
                set_research_error(st.session_state, exc.user_message)
            except Exception:
                set_research_error(
                    st.session_state,
                    "Something went wrong while researching this topic. Please try again.",
                )

    result = get_research(st.session_state)
    if (
        result is not None
        and analysis is not None
        and result.topic == analysis.original_topic
        and (selected_subject is None or result.subject == selected_subject.name)
    ):
        st.html(_research_html(result))
    elif st.session_state.get(RESEARCH_ERROR_KEY):
        st.html(
            '<div class="sm-alert" role="alert"><span class="alert-mark">!</span>'
            f"<div>{esc(st.session_state[RESEARCH_ERROR_KEY])}</div></div>"
        )
