"""Streamlit UI for the Phase 5 study notes workflow.

All generated text is escaped; links are restricted to http(s). Diagrams are
rendered with ``st.graphviz_chart`` from deterministic DOT, with a textual
fallback when a diagram failed.
"""

from __future__ import annotations

import streamlit as st

from studymate.ai.errors import StudyMateAIError
from studymate.analysis.state import get_analysis
from studymate.config.settings import AISettings
from studymate.config.subjects import Subject
from studymate.notes.errors import NotesError
from studymate.notes.models import StudyNotes
from studymate.notes.service import NotesService
from studymate.notes.state import (
    NOTES_ERROR_KEY,
    NOTES_PENDING_KEY,
    NOTES_STATUS_KEY,
    NOTES_STATUS_RUNNING,
    clear_notes,
    get_notes,
    init_notes_state,
    set_notes,
    set_notes_error,
)
from studymate.research.state import get_research
from studymate.ui.components import esc

TEMPORARY_DISCLOSURE = (
    "These notes are temporary: they are kept only in this browser session and may be "
    "lost when the session ends or resets."
)


def _list_html(items: tuple[str, ...]) -> str:
    return "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>"


def _notes_html(notes: StudyNotes) -> str:
    citation_numbers = {
        reference.source_id: reference.citation_number for reference in notes.references
    }

    def citations(source_ids: tuple[str, ...]) -> str:
        numbers = [citation_numbers[source_id] for source_id in source_ids if source_id in citation_numbers]
        return ", ".join(f"[{number}]" for number in numbers)

    parts: list[str] = [
        '<div class="notes-card" aria-live="polite">',
        '<div class="notes-head">',
        '<span class="notes-badge">Study notes</span>',
        f'<span class="notes-meta">{esc(notes.subject)} &middot; {esc(notes.topic)}</span>',
        "</div>",
        f'<p class="notes-intro">{esc(notes.introduction)}</p>',
        '<div class="notes-tags">',
        f'<span class="notes-tag">{len(notes.sections)} section(s)</span>',
        f'<span class="notes-tag">{len(notes.references)} reference(s)</span>',
        f'<span class="notes-tag">{len(notes.faqs)} FAQs</span>',
        f'<span class="notes-tag">{len(notes.viva_questions)} viva questions</span>',
        "</div>",
    ]

    if notes.learning_objectives:
        parts.append(
            f'<div class="notes-section"><h4>Learning objectives</h4>{_list_html(notes.learning_objectives)}</div>'
        )
    if notes.prerequisites:
        parts.append(
            f'<div class="notes-section"><h4>Prerequisites</h4>{_list_html(notes.prerequisites)}</div>'
        )

    for section in notes.sections:
        parts.append('<div class="notes-section">')
        parts.append(f'<h4>{esc(section.title)}</h4>')
        for paragraph in section.explanation:
            parts.append(f"<p>{esc(paragraph)}</p>")
        if section.key_points:
            parts.append(_list_html(section.key_points))
        for quotation in section.quotations:
            citation = citations(quotation.source_ids)
            parts.append(
                '<blockquote class="notes-quote">'
                f"{esc(quotation.statement)}"
                f'<span class="notes-quote-source"> &mdash; {esc(citation)}</span>'
                "</blockquote>"
            )
        if section.example is not None:
            code_html = (
                f"<pre class=\"notes-code\">{esc(section.example.code)}</pre>"
                if section.example.code
                else ""
            )
            output_html = (
                f'<p class="notes-note">Expected output: <code>{esc(section.example.expected_output)}</code></p>'
                if section.example.expected_output
                else ""
            )
            parts.append(
                '<div class="notes-example">'
                f'<h5>Example ({esc(section.example.kind)})</h5>'
                f"<p>{esc(section.example.description)}</p>"
                f"{code_html}{output_html}"
                f'<p class="notes-note">{esc(section.example.verification_note)}</p>'
                "</div>"
            )
        if section.formula is not None:
            variables = ", ".join(f"{esc(symbol)} = {esc(meaning)}" for symbol, meaning in section.formula.variables)
            parts.append(
                '<div class="notes-formula">'
                f'<h5>Formula</h5><p class="notes-formula-expression">{esc(section.formula.expression)}</p>'
                f"<p>{esc(section.formula.explanation)}</p>"
                + (f'<p class="notes-note">{variables}</p>' if variables else "")
                + f'<p class="notes-note">Verification: {esc(section.formula.verification)}</p>'
                "</div>"
            )
        if section.limited_research_coverage:
            parts.append(
                '<p class="notes-note">Limited research coverage: no Phase 4 evidence was available for this section.</p>'
            )
        parts.append("</div>")

    if notes.concept_summaries:
        summary_html = "".join(
            f"<li><strong>{esc(summary.blueprint_ref)}</strong> &mdash; {esc(summary.summary)}</li>"
            for summary in notes.concept_summaries
        )
        parts.append(
            f'<div class="notes-section"><h4>Additional concept summaries</h4><ul>{summary_html}</ul></div>'
        )

    if notes.complexity_notes:
        parts.append(
            f'<div class="notes-section"><h4>Complexity notes</h4>{_list_html(notes.complexity_notes)}</div>'
        )

    if notes.references:
        reference_html = "".join(
            "<li>"
            + f'<span class="notes-ref-id">[{reference.citation_number}]</span> '
            + (
                f'<a href="{esc(reference.url)}" target="_blank" rel="noopener noreferrer">{esc(reference.title)}</a>'
                if reference.url.startswith(("http://", "https://"))
                else esc(reference.title)
            )
            + (
                f" &middot; {esc(', '.join(reference.authors))}"
                if reference.authors
                else ""
            )
            + (f" &middot; {esc(reference.publication_date)}" if reference.publication_date else "")
            + (f" &middot; DOI: {esc(reference.doi)}" if reference.doi else "")
            + "</li>"
            for reference in notes.references
        )
        parts.append(
            f'<div class="notes-section"><h4>References</h4><ul class="notes-references">{reference_html}</ul></div>'
        )

    if notes.faqs:
        faq_html = "".join(
            f'<div class="notes-faq"><div class="notes-faq-q">Q{index}. {esc(faq.question)}</div>'
            f'<div class="notes-faq-a">{esc(faq.answer)}</div></div>'
            for index, faq in enumerate(notes.faqs, start=1)
        )
        parts.append(f'<div class="notes-section"><h4>FAQs</h4>{faq_html}</div>')

    if notes.viva_questions:
        viva_html = "".join(f"<li>{esc(question)}</li>" for question in notes.viva_questions)
        parts.append(
            f'<div class="notes-section"><h4>Viva questions</h4><ol>{viva_html}</ol></div>'
        )

    checks = sum(1 for check in notes.validation.checks if check.passed)
    parts.append(
        '<div class="notes-foot">'
        f"Validation: {'passed' if notes.validation.passed else 'not passed'} "
        f"({checks}/{len(notes.validation.checks)} checks) &middot; "
        f"AI requests: {notes.generation.ai_requests} &middot; "
        f"{esc(TEMPORARY_DISCLOSURE)}"
        "</div>"
    )
    parts.append("</div>")
    return "".join(parts)


def render_notes(*, settings: AISettings, selected_subject: Subject | None) -> None:
    """Render notes controls, run a pending generation, and display results."""
    init_notes_state(st.session_state)
    analysis = get_analysis(st.session_state)
    research = get_research(st.session_state)

    compatible = (
        analysis is not None
        and research is not None
        and analysis.is_in_scope
        and selected_subject is not None
        and analysis.subject == selected_subject.name
        and research.subject == analysis.subject
        and research.topic == analysis.original_topic
        and research.validation.passed
        and bool(research.sources)
        and bool(research.findings)
    )

    def _on_generate() -> None:
        st.session_state[NOTES_PENDING_KEY] = True
        st.session_state[NOTES_STATUS_KEY] = NOTES_STATUS_RUNNING

    def _on_clear() -> None:
        clear_notes(st.session_state)

    if compatible:
        notes_col, clear_col = st.columns([2, 1], gap="small")
        with notes_col:
            st.button(
                "Generate study notes",
                key="notes_btn",
                on_click=_on_generate,
                width="stretch",
            )
        with clear_col:
            st.button("Clear notes", key="clear_notes_btn", on_click=_on_clear, width="stretch")
        st.caption(
            "Study notes combine your blueprint with the completed research. "
            "Generation uses several AI requests and may take a few minutes."
        )

    if (
        st.session_state.get(NOTES_PENDING_KEY)
        and st.session_state.get(NOTES_STATUS_KEY) == NOTES_STATUS_RUNNING
        and analysis is not None
        and research is not None
    ):
        progress_bar = st.progress(0.0, text="Preparing study notes...")

        def _progress(step: int, total: int, label: str) -> None:
            progress_bar.progress(min(1.0, step / max(1, total)), text=label)

        try:
            service = NotesService(settings=settings, progress=_progress)
            notes = service.run(analysis, research)
            set_notes(st.session_state, notes)
        except NotesError as exc:
            set_notes_error(st.session_state, exc.user_message)
        except StudyMateAIError as exc:
            set_notes_error(st.session_state, exc.user_message)
        except Exception:
            set_notes_error(
                st.session_state,
                "Something went wrong while generating study notes. Please try again.",
            )
        finally:
            progress_bar.empty()

    notes = get_notes(st.session_state)
    if (
        notes is not None
        and analysis is not None
        and notes.subject == analysis.subject
        and notes.topic == analysis.original_topic
    ):
        st.html(_notes_html(notes))
        for diagram in notes.diagrams:
            if diagram.status == "failed":
                st.caption(f"Diagram unavailable: {diagram.caption} ({diagram.error})")
                continue
            try:
                st.graphviz_chart(diagram.dot_source)
                st.caption(diagram.caption)
            except Exception:
                st.caption(f"Diagram could not be rendered: {diagram.caption}")
                st.code(diagram.dot_source, language="dot")
    elif st.session_state.get(NOTES_ERROR_KEY):
        st.html(
            '<div class="sm-alert" role="alert"><span class="alert-mark">!</span>'
            f"<div>{esc(st.session_state[NOTES_ERROR_KEY])}</div></div>"
        )
