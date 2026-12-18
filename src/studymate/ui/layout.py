"""Main page composition for StudyMate AI."""

from __future__ import annotations

from dataclasses import replace

import streamlit as st

from studymate.ai.errors import AIConfigurationError, StudyMateAIError
from studymate.ai.service import AIService
from studymate.ai.teaching import build_teaching_plan
from studymate.config.settings import load_ai_settings, load_research_settings
from studymate.config.subjects import Subject, get_subject_by_name
from studymate.state.session import (
    ERROR_KEY,
    MESSAGES_KEY,
    PENDING_SUBJECT_KEY,
    STATUS_ERROR,
    STATUS_INVALID,
    STATUS_IDLE,
    STATUS_KEY,
    STATUS_THINKING,
    SUBJECT_KEY,
    TOPIC_KEY,
    clear_stale_error,
    get_assistant_visual,
    init_state,
    latest_visual_before,
    reset_workspace,
    set_ai_error,
    set_assistant_response,
    set_assistant_visual,
    submit_question,
)
from studymate.ui.components import (
    brand_html,
    esc,
    render_feature_cards,
    render_subject_cards,
    section_head,
)
from studymate.ui.analysis_section import render_topic_analysis
from studymate.ui.chat_visual import render_chat_visual
from studymate.ui.image_input import IMAGE_NOTICE_KEY, consume_attached_image, render_image_input
from studymate.ui.notes_section import render_notes
from studymate.ui.research_section import render_research
from studymate.ui.tts import render_read_aloud
from studymate.ui.visual_section import render_visual_learning
from studymate.ui.voice_input import render_voice_input
from studymate.visualization.conversation import plan_conversation_visual


def _render_chat_markdown(content: str) -> None:
    """Render one chat body with Streamlit's native, HTML-safe Markdown.

    ``unsafe_allow_html`` is deliberately kept false so model-generated HTML
    remains inert. Streamlit handles Markdown and supported LaTeX rendering.
    """
    st.markdown(content, unsafe_allow_html=False)


def _previous_user_question(history: list[dict[str, str]]) -> str | None:
    """Return the user question immediately before the latest one, if any."""
    seen_latest = False
    for item in reversed(history):
        if not isinstance(item, dict) or item.get("role") != "user":
            continue
        if not seen_latest:
            seen_latest = True
            continue
        text = str(item.get("content", "")).strip()
        if text:
            return text
    return None


def render_page(subjects: tuple[Subject, ...]) -> None:
    """Render the full StudyMate single-page application."""
    init_state(st.session_state, subjects)

    settings = load_ai_settings()
    clear_stale_error(
        st.session_state,
        max_topic_length=settings.max_input_chars,
    )
    names = [subject.name for subject in subjects]

    def _on_ask() -> None:
        """Validate and queue the question before widget keys are instantiated."""
        # An attached image is folded into the question first (one-shot).
        topic, image_notice = consume_attached_image(
            st.session_state, st.session_state.get(TOPIC_KEY, "")
        )
        st.session_state[TOPIC_KEY] = topic
        st.session_state[IMAGE_NOTICE_KEY] = image_notice
        result = submit_question(
            st.session_state,
            subjects,
            max_topic_length=settings.max_input_chars,
            max_requests=settings.app_request_limit,
        )
        if result.ok:
            st.session_state[PENDING_SUBJECT_KEY] = result.subject
            st.session_state[STATUS_KEY] = STATUS_THINKING
        else:
            st.session_state[PENDING_SUBJECT_KEY] = None

    st.html('<div id="home" class="anchor"></div>')
    st.html(
        f"""
        <header class="sm-header">
          {brand_html()}
          <nav class="nav-links" aria-label="Primary navigation">
            <a href="#home">Home</a>
            <a href="#subjects">Subjects</a>
            <a href="#about">About</a>
          </nav>
          <div class="nav-actions">
            <a class="btn btn-primary" href="#workspace">Start Studying</a>
          </div>
        </header>
        """
    )

    st.html(
        """
        <section class="hero" aria-labelledby="hero-title">
          <div class="hero-inner">
            <div class="hero-copy">
              <span class="eyebrow-badge"><span class="pulse"></span> University-level AI tutor</span>
              <h1 id="hero-title">Understand Any Topic.<br><span class="accent">Learn Without Limits.</span></h1>
              <p class="hero-sub">
                Your personal AI-powered academic tutor for clear explanations, guided follow-ups,
                and subject-focused university study support.
              </p>
              <div class="hero-ctas">
                <a class="btn btn-primary" href="#workspace">Start Studying</a>
                <a class="btn btn-secondary" href="#subjects">Explore Subjects</a>
              </div>
              <div class="hero-stats">
                <div class="hero-stat"><div class="num">6</div><div class="lbl">Subjects</div></div>
                <div class="hero-stat"><div class="num">1</div><div class="lbl">Focused tutor</div></div>
                <div class="hero-stat"><div class="num">PKR 0</div><div class="lbl">Cost target</div></div>
              </div>
            </div>

            <aside class="hero-card" aria-label="StudyMate AI preview">
              <div class="hero-card-top">
                <span class="hero-card-label">Live tutor workspace</span>
                <span class="hero-card-chip">AI-powered</span>
              </div>
              <div class="hero-card-title">Ask. Understand. Follow up.</div>
              <p>Pick a subject, ask a question, and get a real AI explanation with follow-up context.</p>
              <div class="skeleton w90"></div>
              <div class="skeleton w75"></div>
              <div class="skeleton w60"></div>
              <div class="hero-card-row">
                <span class="mini-tag">Subject context</span>
                <span class="mini-tag">Follow-ups</span>
                <span class="mini-tag">Clear answers</span>
                <span class="mini-tag">Free tier</span>
              </div>
              <div class="hero-card-foot"><span>AI chat (when configured)</span><span>6 subjects</span></div>
            </aside>
          </div>
        </section>
        """
    )

    st.html('<div id="workspace" class="anchor"></div>')
    st.html(
        section_head(
            "Study workspace",
            "Ask or analyze.",
            "Choose one of the six subjects, then ask a question in the chat or analyze a topic to build a "
            "structured learning blueprint. Follow-up questions keep the same subject context.",
        )
    )

    with st.container(border=True, key="workspace_card"):
        selected_subject = st.selectbox("Subject", options=names, key=SUBJECT_KEY)
        selected = get_subject_by_name(selected_subject, subjects)
        description = selected.description if selected else ""
        st.html(
            '<div class="selected-subject"><span class="dot"></span><div>'
            f"<strong>{esc(selected_subject)}</strong> &nbsp;|&nbsp; {esc(description)}"
            "</div></div>"
        )

        # Conversation history. Bodies are rendered with native Streamlit
        # Markdown (never unsafe HTML); the keyed containers preserve the
        # approved chat-bubble styling without hand-building model HTML.
        messages = st.session_state.get(MESSAGES_KEY, [])
        if isinstance(messages, list) and messages:
            with st.container(key="chat_history"):
                for index, msg in enumerate(messages):
                    role = msg.get("role")
                    content = str(msg.get("content", ""))
                    if not content.strip():
                        continue
                    if role not in {"user", "assistant"}:
                        continue
                    label = "You" if role == "user" else "StudyMate AI"
                    with st.container(key=f"chat_msg_{index}"):
                        st.html(f'<div class="chat-role">{label}</div>')
                        if role == "user":
                            # The student's own words stay literal.
                            st.html(f'<div class="chat-bubble">{esc(content)}</div>')
                        else:
                            with st.container(key=f"chat_bubble_assistant_{index}"):
                                _render_chat_markdown(content)
                            # Phase 7 Stage 2: deterministic Phase 6 visual, when
                            # one was selected for this answer.
                            render_chat_visual(
                                get_assistant_visual(st.session_state, index),
                                index=index,
                            )
        else:
            st.html(
                '<div class="chat-empty">No conversation yet. Ask a question below to start.</div>'
            )

        # Read-aloud control for the latest answer (browser speech synthesis).
        render_read_aloud()

        # Optional multimodal inputs. Both must render before the question box
        # so a fresh transcription/extraction can update its session value.
        render_voice_input(settings, on_transcribed=_on_ask)
        render_image_input()

        st.text_area(
            "Your question",
            key=TOPIC_KEY,
            height=120,
            placeholder=(
                "Ask a question, such as: What is a Binary Search Tree? "
                "Then follow up with: Explain insertion with an example."
            ),
        )

        button_col, reset_col = st.columns([2, 1], gap="small")
        with button_col:
            st.button("Ask StudyMate AI", type="primary", key="ask_btn", on_click=_on_ask, width="stretch")
        with reset_col:
            st.button("Reset chat", key="reset_btn", on_click=reset_workspace, args=(st.session_state,), width="stretch")

        # The on_click callback runs before widget instantiation, so it can safely clear sm_topic.
        pending_subject = st.session_state.pop(PENDING_SUBJECT_KEY, None)

        clear_stale_error(
            st.session_state,
            max_topic_length=settings.max_input_chars,
        )

        # Error display
        if st.session_state.get(ERROR_KEY):
            err_role = "alert" if st.session_state.get(STATUS_KEY) in {STATUS_INVALID, STATUS_ERROR} else "status"
            st.html(
                f'<div class="sm-alert" role="{err_role}"><span class="alert-mark">!</span>'
                f"<div>{esc(st.session_state[ERROR_KEY])}</div></div>"
            )

        # Provider call after UI state is prepared
        if pending_subject is not None and st.session_state.get(STATUS_KEY) == STATUS_THINKING:
            if not settings.has_groq_key:
                set_ai_error(st.session_state, AIConfigurationError().user_message)
                st.rerun()
            with st.spinner("StudyMate AI is thinking..."):
                try:
                    history = list(st.session_state.get(MESSAGES_KEY, []))
                    teaching_plan = build_teaching_plan(pending_subject, history)

                    # Decide the visual before generation so the model can refer
                    # to it naturally. Selection is deterministic and never uses
                    # model-generated diagram code.
                    previous_visual = latest_visual_before(st.session_state, len(history) - 1)
                    visual_plan = plan_conversation_visual(
                        pending_subject.name,
                        history[-1]["content"] if history else "",
                        previous_question=_previous_user_question(history),
                        previous_visual=previous_visual,
                    )
                    if visual_plan.has_diagram:
                        teaching_plan = replace(
                            teaching_plan,
                            visual_expected=True,
                            visual_title=visual_plan.title,
                        )

                    service = AIService(settings=settings)
                    response = service.generate_reply(
                        subject=pending_subject,
                        history=history,
                        teaching_plan=teaching_plan,
                    )
                    assistant_index = len(st.session_state.get(MESSAGES_KEY, []))
                    set_assistant_response(st.session_state, response.text)
                    if visual_plan.mode != "none":
                        set_assistant_visual(st.session_state, assistant_index, visual_plan)
                    st.rerun()
                except StudyMateAIError as exc:
                    set_ai_error(st.session_state, exc.user_message)
                    st.rerun()
                except Exception:
                    set_ai_error(
                        st.session_state,
                        "Something went wrong while contacting the AI provider. Please try again.",
                    )
                    st.rerun()

        # Non-blocking notice when an attached image could not be used. Shown
        # after the AI call so a rerun does not wipe it before it is read.
        image_notice = st.session_state.pop(IMAGE_NOTICE_KEY, None)
        if image_notice:
            st.info(image_notice)

        # Phase 3: explicit topic analysis workflow (separate from the chat).
        render_topic_analysis(
            subjects=subjects,
            settings=settings,
            selected_subject=selected,
        )

        # Phase 6: standalone visual learning section (blueprint-derived).
        render_visual_learning(selected_subject=selected)

        # Phase 4: academic research for the completed blueprint.
        render_research(
            settings=load_research_settings(),
            selected_subject=selected,
        )

        # Phase 5: study notes for the completed research.
        render_notes(settings=settings, selected_subject=selected)

    subject_cards = render_subject_cards(subjects)
    st.html('<div id="subjects" class="anchor"></div>')
    st.html(
        f"""
        <section class="sm-section" aria-labelledby="subjects-title">
          {section_head(
              "Subjects",
              "Six focused subjects.",
              "Every subject is supported as a focused tutoring context. No course catalogue, no distractions.",
          ).replace('<h2 class="section-title">', '<h2 class="section-title" id="subjects-title">')}
          <div class="subject-grid">{subject_cards}</div>
        </section>
        """
    )

    st.html('<div id="about" class="anchor"></div>')
    st.html(
        """
        <section class="sm-section" aria-labelledby="about-title">
          <div class="about-grid">
            <div>
              <div class="eyebrow">About StudyMate AI</div>
              <h2 class="section-title" id="about-title">A calmer way to study.</h2>
            </div>
            <div>
              <p class="section-sub">
                StudyMate AI helps you understand university topics through clear, conversational explanations.
                It is built for students who want depth without noise, with a strict zero-cost project constraint.
              </p>
              <ul class="about-list">
                <li>Exactly six subjects, each treated as a first-class course.</li>
                <li>Real AI explanations with follow-up conversation context.</li>
                <li>Designed to stay free: no billing, no paywalls, no paid fallback.</li>
              </ul>
            </div>
          </div>
        </section>
        """
    )

    st.html('<div id="features" class="anchor"></div>')
    st.html(
        f"""
        <section class="sm-section" aria-labelledby="features-title">
          {section_head(
              "Planned capabilities",
              "Everything you need to study deeply.",
              "Real AI conversation is active now. The broader study-material features below remain planned for later phases.",
          ).replace('<h2 class="section-title">', '<h2 class="section-title" id="features-title">')}
          <div class="feature-grid">{render_feature_cards()}</div>
        </section>
        """
    )

    steps = [
        ("01", "Select your subject", "Pick one of the six supported subjects so answers stay aligned with your course."),
        ("02", "Ask your question", "Type any question or topic. Ask follow-ups to go deeper."),
        ("03", "Learn with context", "Get a clear AI explanation and continue the conversation in the same subject context."),
    ]
    step_cards = "".join(
        f"""
        <article class="step-card">
          <div class="step-num">{number}</div>
          <h3>{title}</h3>
          <p>{description}</p>
        </article>
        """
        for number, title, description in steps
    )

    st.html('<div id="how-it-works" class="anchor"></div>')
    st.html(
        f"""
        <section class="sm-section" aria-labelledby="how-title">
          {section_head(
              "How it works",
              "Three steps. No clutter.",
              "A short, predictable flow from subject and question to understanding.",
          ).replace('<h2 class="section-title">', '<h2 class="section-title" id="how-title">')}
          <div class="steps-grid">{step_cards}</div>
        </section>
        """
    )

    footer_subjects = "".join(f"<span>{esc(name)}</span>" for name in names)
    st.html(
        f"""
        <footer class="sm-footer">
          <div class="footer-top">
            <div class="footer-brand">
              {brand_html()}
              <p>
                Your personal university-level academic tutor. Built as a zero-cost,
                subject-focused study companion.
              </p>
            </div>
            <div>
              <div class="footer-heading">Supported subjects</div>
              <div class="footer-subjects">{footer_subjects}</div>
            </div>
          </div>
          <div class="footer-bottom">
            <span>© 2026 StudyMate AI. All rights reserved.</span>
            <span>Phase 2 AI integration | free-tier provider | no paid fallback</span>
          </div>
        </footer>
        """
    )
