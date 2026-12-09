"""Streamlit UI for the Phase 3 topic analysis workflow.

Kept separate from :mod:`studymate.ui.layout` so the chat composition stays
readable. All model-generated text is escaped before it is rendered as HTML.
"""

from __future__ import annotations

import streamlit as st

from studymate.ai.errors import AIConfigurationError, StudyMateAIError
from studymate.ai.service import AIService
from studymate.analysis.models import TopicAnalysis
from studymate.analysis.service import TopicAnalysisService
from studymate.analysis.state import (
    ANALYSIS_CLARIFICATION_KEY,
    ANALYSIS_ERROR_KEY,
    ANALYSIS_PENDING_KEY,
    ANALYSIS_STATUS_KEY,
    ANALYSIS_STATUS_RUNNING,
    ANALYSIS_TOPIC_KEY,
    clear_analysis,
    get_analysis,
    init_analysis_state,
    needs_clarification,
    set_analysis,
    set_analysis_error,
)
from studymate.config.settings import AISettings
from studymate.config.subjects import Subject, get_subject_by_name
from studymate.notes.state import clear_notes
from studymate.research.state import clear_research
from studymate.state.session import REQUEST_COUNT_KEY, SUBJECT_KEY, TOPIC_KEY
from studymate.ui.components import esc
from studymate.validation.scope_guard import validate_subject_selection, validate_topic

CLARIFY_CHOICE_KEY = "sm_clarify_choice"
CLARIFY_TEXT_KEY = "sm_clarify_text"

_SCOPE_LABELS = {
    "in_scope": "In scope",
    "ambiguous": "Needs clarification",
    "out_of_scope": "Outside this subject",
}


def _clear_clarification_widgets() -> None:
    for key in (CLARIFY_CHOICE_KEY, CLARIFY_TEXT_KEY):
        st.session_state.pop(key, None)


def _list_html(items: tuple[str, ...] | list[str]) -> str:
    return "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>"


def _section(title: str, body_html: str) -> str:
    return f'<div class="analysis-section"><h4>{esc(title)}</h4>{body_html}</div>'


def _blueprint_html(analysis: TopicAnalysis) -> str:
    """Render an in-scope or out-of-scope analysis card (all text escaped)."""
    parts: list[str] = [
        '<div class="analysis-card" aria-live="polite">',
        '<div class="analysis-head">',
        '<span class="analysis-badge">Topic analysis</span>',
        f'<span class="analysis-meta">{esc(analysis.subject)} &middot; '
        f"{esc(_SCOPE_LABELS.get(analysis.scope_status, analysis.scope_status))}</span>",
        "</div>",
        f'<h3 class="analysis-title">{esc(analysis.interpreted_topic)}</h3>',
        f'<p class="analysis-summary">{esc(analysis.topic_summary)}</p>',
        '<div class="analysis-tags">',
        f'<span class="analysis-tag">For: {esc(analysis.original_topic)}</span>',
    ]
    if analysis.academic_depth is not None:
        parts.append(f'<span class="analysis-tag">{esc(analysis.academic_depth.level)}</span>')
    parts.append("</div>")

    parts.append(_section("Subject fit", f"<p>{esc(analysis.scope_notes)}</p>"))
    parts.append(_section("Academic scope", f"<p>{esc(analysis.academic_scope)}</p>"))

    if analysis.learning_objectives:
        parts.append(_section("Learning objectives", _list_html(analysis.learning_objectives)))

    if analysis.core_concepts:
        concepts_html = "".join(
            '<div class="analysis-concept">'
            f'<div class="analysis-concept-head"><strong>{esc(concept.name)}</strong>'
            f"<span>{esc(concept.importance)}</span></div>"
            f"<p>{esc(concept.description)}</p></div>"
            for concept in analysis.core_concepts
        )
        parts.append(_section("Core concepts", concepts_html))

    if analysis.learning_sequence:
        steps_html = "<ol>" + "".join(
            f"<li><strong>{esc(step.concept)}</strong> &mdash; {esc(step.rationale)}</li>"
            for step in analysis.learning_sequence
        ) + "</ol>"
        parts.append(_section("Learning sequence", steps_html))

    if analysis.subtopics:
        subtopics_html = "".join(
            '<div class="analysis-subtopic">'
            f"<strong>{esc(subtopic.title)}</strong>"
            f"<p>{esc(subtopic.description)}</p>"
            f'<span class="analysis-goal">Goal: {esc(subtopic.learning_goal)}</span>'
            "</div>"
            for subtopic in analysis.subtopics
        )
        parts.append(_section("Subtopics", subtopics_html))

    if analysis.prerequisites:
        prereq_html = "".join(
            f"<li><strong>{esc(item.concept)}</strong> &mdash; {esc(item.why_needed)}</li>"
            for item in analysis.prerequisites
        )
        parts.append(_section("Prerequisites", f"<ul>{prereq_html}</ul>"))

    if analysis.boundaries:
        parts.append(_section("Boundaries", _list_html(analysis.boundaries)))

    if analysis.relevant_examples:
        examples_html = "".join(
            f"<li><strong>{esc(example.kind)}</strong> &mdash; {esc(example.description)}</li>"
            for example in analysis.relevant_examples
        )
        parts.append(_section("Relevant examples", f"<ul>{examples_html}</ul>"))

    technical = analysis.technical_content
    technical_blocks = [
        ("Mathematical", technical.mathematical),
        ("Algorithmic", technical.algorithmic),
        ("Programming", technical.programming),
    ]
    filled = [(label, items) for label, items in technical_blocks if items]
    if filled:
        tech_html = "".join(
            f"<h5>{esc(label)}</h5>{_list_html(items)}" for label, items in filled
        )
        parts.append(_section("Technical content", tech_html))

    if analysis.exam_focus:
        parts.append(_section("Exam focus", _list_html(analysis.exam_focus)))

    if analysis.academic_depth is not None and analysis.academic_depth.rationale:
        parts.append(
            _section(
                "Depth rationale",
                f"<p>{esc(analysis.academic_depth.rationale)}</p>"
                + (_list_html(analysis.academic_depth.exam_focus) if analysis.academic_depth.exam_focus else ""),
            )
        )

    if analysis.assumptions:
        parts.append(_section("Assumptions", _list_html(analysis.assumptions)))

    if analysis.recommended_visualisations:
        parts.append(_section("Suggested visualisations", _list_html(analysis.recommended_visualisations)))

    if analysis.ambiguity.notes:
        parts.append(_section("Ambiguity notes", f"<p>{esc(analysis.ambiguity.notes)}</p>"))

    parts.append(
        '<div class="analysis-foot">AI-generated planning aid. Not verified research or citations.</div>'
    )
    parts.append("</div>")
    return "".join(parts)


def render_topic_analysis(*, subjects: tuple[Subject, ...], settings: AISettings, selected_subject: Subject | None) -> None:
    """Render the analyze controls, execute pending analysis, and show results."""
    init_analysis_state(st.session_state)

    def _on_analyze() -> None:
        _clear_clarification_widgets()
        clear_research(st.session_state)
        clear_notes(st.session_state)
        subject_name = st.session_state.get(SUBJECT_KEY)
        subject_result = validate_subject_selection(subject_name, subjects)
        if not subject_result.ok:
            set_analysis_error(st.session_state, subject_result.message or "Please select a subject.")
            return
        topic = st.session_state.get(TOPIC_KEY)
        topic_result = validate_topic(topic, max_length=settings.max_input_chars)
        if not topic_result.ok:
            message = topic_result.message or "Please enter a topic."
            if not str(topic or "").strip():
                message = "Please enter a topic before analysing it."
            set_analysis_error(st.session_state, message)
            return
        count = int(st.session_state.get(REQUEST_COUNT_KEY, 0))
        if count >= settings.app_request_limit:
            set_analysis_error(
                st.session_state,
                f"This session reached the local safety limit of {settings.app_request_limit} AI requests. "
                "Reset the conversation to continue.",
            )
            return
        st.session_state[REQUEST_COUNT_KEY] = count + 1
        st.session_state[ANALYSIS_TOPIC_KEY] = str(topic_result.normalized_topic or "")
        st.session_state[ANALYSIS_CLARIFICATION_KEY] = None
        st.session_state[ANALYSIS_PENDING_KEY] = str(topic_result.normalized_topic or "")
        st.session_state[ANALYSIS_STATUS_KEY] = ANALYSIS_STATUS_RUNNING

    def _on_clarify() -> None:
        analysis = get_analysis(st.session_state)
        if analysis is None:
            return
        text = str(st.session_state.get(CLARIFY_TEXT_KEY) or "").strip()
        choice = str(st.session_state.get(CLARIFY_CHOICE_KEY) or "").strip()
        direction = text or choice
        _clear_clarification_widgets()
        if not direction:
            set_analysis_error(
                st.session_state,
                "Please choose an interpretation or describe a narrower direction.",
            )
            return
        count = int(st.session_state.get(REQUEST_COUNT_KEY, 0))
        if count >= settings.app_request_limit:
            set_analysis_error(
                st.session_state,
                f"This session reached the local safety limit of {settings.app_request_limit} AI requests. "
                "Reset the conversation to continue.",
            )
            return
        st.session_state[REQUEST_COUNT_KEY] = count + 1
        st.session_state[ANALYSIS_CLARIFICATION_KEY] = direction
        st.session_state[ANALYSIS_PENDING_KEY] = analysis.original_topic
        st.session_state[ANALYSIS_STATUS_KEY] = ANALYSIS_STATUS_RUNNING

    def _on_clear() -> None:
        _clear_clarification_widgets()
        clear_analysis(st.session_state)
        clear_research(st.session_state)
        clear_notes(st.session_state)

    action_col, clear_col = st.columns([2, 1], gap="small")
    with action_col:
        st.button("Analyze topic", key="analyze_btn", on_click=_on_analyze, width="stretch")
    with clear_col:
        st.button("Clear analysis", key="clear_analysis_btn", on_click=_on_clear, width="stretch")
    st.caption("Ask answers a question in the chat. Analyze builds a structured learning blueprint for the topic.")

    pending = st.session_state.get(ANALYSIS_PENDING_KEY)
    if pending and st.session_state.get(ANALYSIS_STATUS_KEY) == ANALYSIS_STATUS_RUNNING:
        subject = get_subject_by_name(st.session_state.get(SUBJECT_KEY, ""), subjects)
        if subject is None:
            set_analysis_error(st.session_state, "Please select a subject before analysing.")
        elif not settings.has_groq_key:
            set_analysis_error(st.session_state, AIConfigurationError().user_message)
        else:
            with st.spinner("StudyMate AI is analysing the topic..."):
                try:
                    service = TopicAnalysisService(ai_service=AIService(settings=settings))
                    analysis = service.analyze(
                        subject,
                        pending,
                        clarification=st.session_state.get(ANALYSIS_CLARIFICATION_KEY),
                    )
                    set_analysis(st.session_state, analysis, topic=str(pending))
                except StudyMateAIError as exc:
                    set_analysis_error(st.session_state, exc.user_message)
                except Exception:
                    set_analysis_error(
                        st.session_state,
                        "Something went wrong while analysing the topic. Please try again.",
                    )

    analysis = get_analysis(st.session_state)
    current_topic = str(st.session_state.get(TOPIC_KEY) or "").strip()
    if analysis is not None and selected_subject is not None and analysis.subject == selected_subject.name:
        topic_matches = not current_topic or current_topic == analysis.original_topic
        if not topic_matches:
            st.caption("The topic field changed. Click Analyze topic to refresh the analysis.")
        else:
            st.html(_blueprint_html(analysis))
            if needs_clarification(st.session_state) and analysis.ambiguity.alternative_interpretations:
                st.selectbox(
                    "Suggested interpretations",
                    options=list(analysis.ambiguity.alternative_interpretations),
                    key=CLARIFY_CHOICE_KEY,
                )
                st.text_input(
                    "Or describe a narrower direction (optional)",
                    key=CLARIFY_TEXT_KEY,
                )
                st.button("Continue analysis", key="clarify_btn", on_click=_on_clarify)
    elif st.session_state.get(ANALYSIS_ERROR_KEY):
        st.html(
            '<div class="sm-alert" role="alert"><span class="alert-mark">!</span>'
            f"<div>{esc(st.session_state[ANALYSIS_ERROR_KEY])}</div></div>"
        )
