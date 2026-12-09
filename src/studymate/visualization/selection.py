"""Deterministic visualization selection with recorded reasons."""

from __future__ import annotations

from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis
from studymate.visualization.profiles import SubjectVisualProfile

MAX_DIAGRAMS = 3


@dataclass(frozen=True, slots=True)
class SelectionOutcome:
    kinds: tuple[str, ...]
    reasons: tuple[str, ...]


def select_views(blueprint: TopicAnalysis, profile: SubjectVisualProfile) -> SelectionOutcome:
    """Choose at most three views and explain every inclusion and exclusion."""
    reasons: list[str] = []
    kinds: list[str] = []

    if len(blueprint.core_concepts) < 2:
        return SelectionOutcome(
            kinds=(),
            reasons=("Skipped all views: fewer than two core concepts are available.",),
        )

    kinds.append("hierarchy")
    reasons.append("Hierarchy selected: at least two core concepts are available.")

    if len(blueprint.learning_sequence) >= 2:
        kinds.append("sequence_flow")
        reasons.append("Sequence flow selected: the blueprint has at least two learning steps.")
    else:
        reasons.append("Sequence flow skipped: fewer than two learning steps.")

    if blueprint.prerequisites:
        kinds.append("prerequisite_map")
        reasons.append("Prerequisite map selected: the blueprint lists prerequisite knowledge.")
    else:
        reasons.append("Prerequisite map skipped: no prerequisites are listed.")

    if len(kinds) > MAX_DIAGRAMS:
        kinds = kinds[:MAX_DIAGRAMS]
        reasons.append(f"Capped at {MAX_DIAGRAMS} diagrams.")
    return SelectionOutcome(kinds=tuple(kinds), reasons=tuple(reasons))
