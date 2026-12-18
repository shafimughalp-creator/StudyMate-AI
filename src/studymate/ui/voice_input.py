"""Voice question input: record audio and transcribe it for free.

Uses Streamlit's built-in microphone recorder and Groq's free Whisper
endpoint (the same free-tier key as the chat model). Recording is optional:
when no key is configured the widget explains how to enable it.
"""

from __future__ import annotations

import hashlib
from typing import Callable

import streamlit as st

from studymate.ai.errors import StudyMateAIError
from studymate.ai.transcription import TranscriptionService
from studymate.config.settings import AISettings
from studymate.state.session import TOPIC_KEY
from studymate.utils.question_input import merge_question_text

VOICE_AUDIO_KEY = "sm_voice_audio"
VOICE_LAST_TRANSCRIBED_KEY = "sm_voice_last_transcribed"


def render_voice_input(
    settings: AISettings,
    *,
    topic_key: str = TOPIC_KEY,
    on_transcribed: Callable[[], None] | None = None,
) -> None:
    """Render the microphone recorder above the question box.

    Must be called before the question text area is instantiated so a fresh
    transcription can safely update its session-state value.

    When ``on_transcribed`` is supplied it is called right after the transcript
    is placed in the question box, which lets the caller submit the question
    immediately instead of waiting for the Ask button.
    """
    with st.expander("🎤 Ask by voice", expanded=False):
        if not settings.has_groq_key:
            st.caption(
                "Voice input needs the free Groq key. Add `GROQ_API_KEY` to `.env` "
                "(or Streamlit secrets) and restart the app."
            )
            return

        audio = st.audio_input("Record your question", key=VOICE_AUDIO_KEY)
        st.caption(
            "Your recording is transcribed by Groq Whisper on the free tier and is not stored. "
            + ("The question is sent automatically once transcribed." if on_transcribed else "")
        )
        if audio is None:
            return

        data = audio.getvalue()
        if not data:
            return

        # The widget returns the same recording on every rerun; transcribe each
        # recording exactly once.
        fingerprint = hashlib.sha256(data).hexdigest()
        if st.session_state.get(VOICE_LAST_TRANSCRIBED_KEY) == fingerprint:
            return

        service = TranscriptionService(
            api_key=settings.groq_api_key,
            model=settings.whisper_model,
            max_audio_bytes=settings.voice_max_audio_bytes,
        )
        try:
            with st.spinner("Transcribing your question..."):
                text = service.transcribe(
                    data,
                    filename=getattr(audio, "name", "") or "question.wav",
                    content_type=getattr(audio, "type", "") or "audio/wav",
                )
        except StudyMateAIError as exc:
            # Remember the failed recording so reruns do not retry it in a loop.
            st.session_state[VOICE_LAST_TRANSCRIBED_KEY] = fingerprint
            st.error(exc.user_message)
            return

        st.session_state[VOICE_LAST_TRANSCRIBED_KEY] = fingerprint
        st.session_state[topic_key] = merge_question_text(
            st.session_state.get(topic_key, ""), text
        )
        if on_transcribed is not None:
            # Send the spoken question immediately; the chat shows the result.
            on_transcribed()
        else:
            st.success("Transcribed. Edit the question below if needed, then ask.")
