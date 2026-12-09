"""Base protocol for subject visual engines."""

from __future__ import annotations

from typing import Protocol

from studymate.analysis.models import TopicAnalysis
from studymate.visualization.models import VisualExperienceSpec


class VisualEngine(Protocol):
    subject: str

    def supports(self, blueprint: TopicAnalysis) -> bool:
        ...

    def plan(self, blueprint: TopicAnalysis) -> list[VisualExperienceSpec]:
        ...
