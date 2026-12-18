"""Image question input: attach a study image to the next question.

Uploading is deliberately silent: the image is only previewed. When the
student sends their next question (by voice or by typing), the attached
image is converted to text locally with the optional Tesseract OCR stack and
merged into that question, then the attachment is cleared (one-shot).

The configured chat model is text-only, so OCR is what lets it "read" an
image. Nothing is uploaded to any provider; only the extracted text is sent.
"""

from __future__ import annotations

from typing import Any, MutableMapping

import streamlit as st

from studymate.imaging.ocr import (
    OcrError,
    OcrUnavailableError,
    extract_text,
    load_image,
)
from studymate.utils.question_input import merge_question_text

IMAGE_UPLOAD_KEY = "sm_image_upload"
# The uploader's widget key includes a generation counter: bumping it after a
# question is sent abandons the old widget (with its file) and renders a fresh,
# empty one. Widget session state itself is read-only in Streamlit.
IMAGE_GENERATION_KEY = "sm_image_generation"
# Non-blocking notice shown after a question was sent with an unusable image.
IMAGE_NOTICE_KEY = "sm_image_notice"


def _active_upload_key(state: MutableMapping[str, Any]) -> str:
    return f"{IMAGE_UPLOAD_KEY}_{int(state.get(IMAGE_GENERATION_KEY, 0))}"


def render_image_input() -> None:
    """Render the image uploader above the question box (preview only)."""
    with st.expander("🖼️ Attach an image to your question", expanded=False):
        uploaded = st.file_uploader(
            "Upload a photo of your notes, a slide, or a textbook page",
            key=_active_upload_key(st.session_state),
        )
        if uploaded is None:
            return

        try:
            image = load_image(uploaded.getvalue())
        except OcrError as exc:
            st.error(exc.user_message)
            return

        st.image(image, caption=uploaded.name, width=300)
        st.caption("Attached. Ask about it by voice or by typing below.")


def consume_attached_image(
    state: MutableMapping[str, Any],
    topic: str,
) -> tuple[str, str | None]:
    """Merge the attached image's text into a question before it is sent.

    Detaches the image (by moving to a fresh uploader generation) so it is
    included exactly once. Returns the updated question and an optional
    notice when the image could not be used.
    """
    uploaded = state.get(_active_upload_key(state))
    if uploaded is None:
        return topic, None

    # One-shot attachment: the next render creates an empty uploader.
    state[IMAGE_GENERATION_KEY] = int(state.get(IMAGE_GENERATION_KEY, 0)) + 1

    try:
        data = uploaded.getvalue()
    except Exception:
        return topic, "The attached image could not be read and was not included."

    try:
        text = extract_text(data)
    except (OcrUnavailableError, OcrError) as exc:
        return topic, exc.user_message

    return merge_question_text(topic, text), None
