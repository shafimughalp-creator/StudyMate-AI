"""Unit tests for the data-driven content applicability policy."""

from __future__ import annotations

from dataclasses import replace

from _notes_data import blueprint
from studymate.analysis.models import AcademicDepth, TechnicalContent
from studymate.notes.content_policy import derive_content_policy


def test_programming_content_enables_code_examples() -> None:
    topic = replace(
        blueprint(),
        technical_content=TechnicalContent(programming=("Python example",)),
    )
    policy = derive_content_policy(topic)
    assert policy.include_code_example is True
    assert any("programming" in reason for reason in policy.rationale)


def test_no_technical_content_disables_optional_sections() -> None:
    topic = replace(
        blueprint(),
        technical_content=TechnicalContent(),
        exam_focus=(),
    )
    policy = derive_content_policy(topic)
    assert policy.include_code_example is False
    assert policy.include_formula is False
    assert policy.include_numerical_example is False
    assert policy.include_complexity is False
    assert policy.include_exam_focus is False


def test_mathematical_content_enables_formula_and_numerical() -> None:
    topic = replace(
        blueprint(),
        technical_content=TechnicalContent(mathematical=("Summation",)),
    )
    policy = derive_content_policy(topic)
    assert policy.include_formula is True
    assert policy.include_numerical_example is True


def test_algorithmic_content_enables_complexity() -> None:
    topic = replace(
        blueprint(),
        technical_content=TechnicalContent(algorithmic=("Pseudocode",)),
    )
    assert derive_content_policy(topic).include_complexity is True


def test_exam_focus_on_complexity_enables_complexity() -> None:
    topic = replace(
        blueprint(),
        technical_content=TechnicalContent(),
        exam_focus=("Complexity of search",),
    )
    assert derive_content_policy(topic).include_complexity is True


def test_policy_is_deterministic() -> None:
    assert derive_content_policy(blueprint()) == derive_content_policy(blueprint())
