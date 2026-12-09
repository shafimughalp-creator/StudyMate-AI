"""Registry for subject visual engines."""

from __future__ import annotations

from studymate.visualization.engines.base import VisualEngine
from studymate.visualization.engines.civics_economy import CivicsEconomyEngine
from studymate.visualization.engines.computer_assembly import ComputerAssemblyEngine
from studymate.visualization.engines.data_structures import DataStructuresEngine
from studymate.visualization.engines.professional_practices import ProfessionalPracticesEngine
from studymate.visualization.engines.programming_ai import ProgrammingAIEngine
from studymate.visualization.engines.software_engineering import SoftwareEngineeringEngine


def default_engines() -> tuple[VisualEngine, ...]:
    return (
        ProgrammingAIEngine(),
        SoftwareEngineeringEngine(),
        ComputerAssemblyEngine(),
        ProfessionalPracticesEngine(),
        CivicsEconomyEngine(),
        DataStructuresEngine(),
    )


def engine_for_subject(subject: str, engines: tuple[VisualEngine, ...] | None = None) -> VisualEngine | None:
    for engine in engines or default_engines():
        if engine.subject == subject:
            return engine
    return None
