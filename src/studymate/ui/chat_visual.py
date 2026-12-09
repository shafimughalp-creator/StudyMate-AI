"""Render a deterministic visual inside one Ask StudyMate AI answer.

The visual itself is produced by the approved Phase 6 subject engines.  This
module only places it in the conversation and provides a caption and accessible
textual outline.  It never uses ``unsafe_allow_html`` for model output.
"""

from __future__ import annotations

import logging

import streamlit as st

from studymate.ui.scene_player import render_scene_experience
from studymate.ui.visual_section import render_html_experience

LOGGER = logging.getLogger("studymate.ui.chat_visual")


def render_chat_visual(plan, *, index: int, height: int = 600) -> None:
    """Render one stored conversational visual plan."""
    if plan is None:
        return
    mode = getattr(plan, "mode", "none")
    if mode == "none":
        return

    with st.container(key=f"chat_visual_{index}"):
        if mode == "unsupported":
            st.caption(str(getattr(plan, "reason", "") or "No specialized diagram is available for this topic."))
            return

        for experience in getattr(plan, "experiences", ()):
            st.markdown(f"**{experience.title}**")
            rendered = False
            try:
                if experience.kind == "html_svg" and experience.renderer == "scene_player":
                    render_scene_experience(experience, height=height)
                    rendered = True
                elif experience.kind == "html_svg" and experience.renderer == "ds_step_player":
                    render_html_experience(experience, height=520)
                    rendered = True
                elif experience.kind == "graphviz" and experience.dot_source:
                    st.graphviz_chart(experience.dot_source, use_container_width=True, alt=experience.alt_text)
                    rendered = True
            except Exception:
                LOGGER.exception("Conversational visual rendering failed for %s", experience.experience_id)
            if not rendered:
                st.caption("The interactive visual could not be rendered; the textual outline below describes it.")
            st.caption(experience.caption)
            with st.expander(f"Textual outline: {experience.title}", expanded=False):
                st.code(experience.textual_outline, language="text")


__all__ = ["render_chat_visual"]
