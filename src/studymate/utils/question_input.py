"""Helpers for composing the question text from multiple inputs.

Kept pure and Streamlit-free so they can be unit-tested without a runtime.
"""

from __future__ import annotations


def merge_question_text(existing: str, addition: str) -> str:
    """Append a transcription or OCR extraction to the current question text.

    The existing question is preserved; the addition is placed on a new line.
    Empty or non-string values are ignored.
    """
    base = existing.strip() if isinstance(existing, str) else ""
    extra = addition.strip() if isinstance(addition, str) else ""
    if not extra:
        return base
    if not base:
        return extra
    return f"{base}\n{extra}"
