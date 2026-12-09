"""StudyMate AI - Phase 2 application entry point.

This is the real application shell. It preserves the approved visual design
while wiring the UI to modular config, validation, session-state, and AI code.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
SRC_DIR = APP_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from studymate.config.subjects import SubjectConfigError, load_subjects  # noqa: E402
from studymate.ui.layout import render_page  # noqa: E402
from studymate.utils.errors import user_message_for_exception  # noqa: E402
from studymate.utils.paths import STYLES_PATH  # noqa: E402


def _inject_styles() -> None:
    css_path = STYLES_PATH
    if not css_path.is_file():
        st.error("The application stylesheet could not be found. Please check assets/styles/main.css.")
        return
    st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(
        page_title="StudyMate AI - University-Level Academic Tutor",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    _inject_styles()

    try:
        subjects = load_subjects()
    except SubjectConfigError as exc:
        st.error(
            "StudyMate AI could not load its subject configuration. "
            "Please check `config/subjects.json` and try again."
        )
        st.caption(f"Details: {exc}")
        st.stop()
    except Exception as exc:  # defensive: never leak tracebacks to the UI
        st.error(user_message_for_exception(exc))
        st.stop()

    try:
        render_page(subjects)
    except Exception as exc:  # defensive: never leak tracebacks to the UI
        st.error(user_message_for_exception(exc))


if __name__ == "__main__":
    main()
