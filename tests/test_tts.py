"""Unit tests for the read-aloud text preparation (no browser needed)."""

from __future__ import annotations

from studymate.ui.tts import speakable_text


def test_plain_text_is_kept():
    assert speakable_text("A binary tree has at most two children.") == (
        "A binary tree has at most two children."
    )


def test_code_fence_becomes_marker():
    text = speakable_text("Example:\n```python\nprint('hi')\n```\nDone.")
    assert "print" not in text
    assert "code example omitted" in text
    assert "Done." in text


def test_links_keep_label_and_drop_urls():
    text = speakable_text("See [the docs](https://example.com/page) or https://example.com/raw")
    assert "the docs" in text
    assert "example.com" not in text


def test_markdown_markers_removed():
    text = speakable_text("## Title\n\n- **bold** item\n> quote")
    assert "#" not in text
    assert "*" not in text
    assert "bold" in text


def test_whitespace_is_collapsed():
    assert speakable_text("a\n\n   b\t c") == "a b c"


def test_long_text_truncated_on_word_boundary():
    text = speakable_text("word " * 2000, max_chars=20)
    assert len(text) <= 22
    assert text.endswith("…")
    assert "  " not in text
    assert text.startswith("word word")


def test_empty_input():
    assert speakable_text("") == ""
    assert speakable_text(None) == ""  # type: ignore[arg-type]
