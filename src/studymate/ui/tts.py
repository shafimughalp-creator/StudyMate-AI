"""Read-aloud support using the browser's built-in speech synthesis.

Zero cost and zero dependencies: text never leaves the browser and no audio
is generated on the server. Browsers without speech support simply do
nothing when the buttons are pressed.
"""

from __future__ import annotations

import base64
import re

import streamlit as st

from studymate.state.session import MESSAGES_KEY

MAX_SPOKEN_CHARS = 4000


def speakable_text(markdown_text: str, *, max_chars: int = MAX_SPOKEN_CHARS) -> str:
    """Flatten a Markdown answer into plain text suitable for speech."""
    text = str(markdown_text or "")
    # Code is noisy when spoken; keep a short marker instead.
    text = re.sub(r"```.*?```", " (code example omitted) ", text, flags=re.DOTALL)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # images
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # links keep their label
    text = re.sub(r"https?://\S+", "", text)  # bare URLs
    text = re.sub(r"^[\s#>*+\-]+", "", text, flags=re.MULTILINE)  # headings/quotes/bullets
    text = re.sub(r"[*_~]{1,3}", "", text)  # emphasis markers
    text = text.replace("|", " ")  # table pipes
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_chars:
        text = text[:max_chars].rsplit(" ", 1)[0].rstrip() + " …"
    return text


def _latest_assistant_text() -> str:
    messages = st.session_state.get(MESSAGES_KEY, [])
    if not isinstance(messages, list):
        return ""
    for msg in reversed(messages):
        if isinstance(msg, dict) and msg.get("role") == "assistant":
            return speakable_text(msg.get("content", ""))
    return ""


def render_read_aloud() -> None:
    """Render a small read-aloud control for the latest assistant answer."""
    latest = _latest_assistant_text()
    if not latest:
        return

    # Base64 keeps the model-generated text out of the HTML/JS source: the
    # alphabet has no quotes, angle brackets, or backslashes, so it cannot
    # break out of the string or the script element.
    payload = base64.b64encode(latest.encode("utf-8")).decode("ascii")
    st.iframe(
        f"""
        <div style="display:flex; gap:8px; font-family:inherit;">
          <button id="sm-speak" style="cursor:pointer; border:1px solid #d0d5dd; border-radius:8px; background:#fff; padding:6px 12px; font-size:0.85rem;">🔊 Read the last answer aloud</button>
          <button id="sm-stop" style="cursor:pointer; border:1px solid #d0d5dd; border-radius:8px; background:#fff; padding:6px 12px; font-size:0.85rem;">⏹ Stop</button>
        </div>
        <script>
        const smText = new TextDecoder().decode(
          Uint8Array.from(atob("{payload}"), (c) => c.charCodeAt(0))
        );
        document.getElementById('sm-speak').addEventListener('click', () => {{
          if (!('speechSynthesis' in window)) return;
          window.speechSynthesis.cancel();
          window.speechSynthesis.speak(new SpeechSynthesisUtterance(smText));
        }});
        document.getElementById('sm-stop').addEventListener('click', () => {{
          if ('speechSynthesis' in window) window.speechSynthesis.cancel();
        }});
        </script>
        """,
        height=52,
    )
