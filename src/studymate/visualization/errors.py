"""Errors for the Phase 6 visual learning engine."""

from __future__ import annotations

from studymate.ai.errors import StudyMateAIError


class VisualizationError(StudyMateAIError):
    user_message = "StudyMate AI could not build the visual explanations right now."


class VisualizationInputError(VisualizationError):
    user_message = "Analyze a topic first so the visual learning section has a blueprint to work from."


class VisualizationValidationError(VisualizationError):
    user_message = "A generated diagram failed its structural checks and was not displayed."
