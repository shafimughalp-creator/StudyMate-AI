"""Content applicability policy derived only from Phase 3 blueprint data.

No subject is hardcoded: the blueprint's own technical content, exam focus, and
structure decide which optional note elements are requested.
"""

from __future__ import annotations

from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis


@dataclass(frozen=True, slots=True)
class ContentPolicy:
    include_code_example: bool = False
    include_numerical_example: bool = False
    include_formula: bool = False
    include_complexity: bool = False
    include_diagram: bool = False
    include_exam_focus: bool = False
    rationale: tuple[str, ...] = ()


def derive_content_policy(blueprint: TopicAnalysis) -> ContentPolicy:
    technical = blueprint.technical_content
    exam_text = " ".join(blueprint.exam_focus).casefold()
    reasons: list[str] = []

    include_code = bool(technical.programming)
    if include_code:
        reasons.append("The blueprint lists programming content.")

    include_numerical = bool(technical.mathematical)
    if include_numerical:
        reasons.append("The blueprint lists mathematical content.")

    include_formula = bool(technical.mathematical)
    if include_formula:
        reasons.append("The blueprint lists mathematical content, so a formula may apply.")

    include_complexity = bool(technical.algorithmic) or "complex" in exam_text
    if include_complexity:
        reasons.append("The blueprint lists algorithmic content or exam focus on complexity.")

    include_diagram = len(blueprint.core_concepts) >= 2
    if include_diagram:
        reasons.append("The blueprint has at least two core concepts to relate.")

    include_exam_focus = bool(blueprint.exam_focus)
    if include_exam_focus:
        reasons.append("The blueprint provides exam focus.")

    return ContentPolicy(
        include_code_example=include_code,
        include_numerical_example=include_numerical,
        include_formula=include_formula,
        include_complexity=include_complexity,
        include_diagram=include_diagram,
        include_exam_focus=include_exam_focus,
        rationale=tuple(reasons),
    )
