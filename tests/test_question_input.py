"""Unit tests for the question-text merge helper."""

from __future__ import annotations

from studymate.utils.question_input import merge_question_text


def test_empty_existing_returns_addition():
    assert merge_question_text("", "  Hello  ") == "Hello"


def test_existing_is_preserved_and_addition_appended():
    assert merge_question_text("First question", "Second part") == "First question\nSecond part"


def test_empty_addition_keeps_existing():
    assert merge_question_text("Keep me", "   ") == "Keep me"


def test_both_empty():
    assert merge_question_text("", "") == ""


def test_non_string_values_are_ignored():
    assert merge_question_text(None, "text") == "text"  # type: ignore[arg-type]
    assert merge_question_text("text", None) == "text"  # type: ignore[arg-type]
