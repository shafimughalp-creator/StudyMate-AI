"""Research-specific errors.

They extend the existing :class:`StudyMateAIError` hierarchy so the UI keeps
showing safe ``user_message`` text while provider failures stay contained.
"""

from __future__ import annotations

from studymate.ai.errors import StudyMateAIError


class ResearchError(StudyMateAIError):
    """Base error for the Phase 4 research engine."""

    user_message = "StudyMate AI could not complete the research request right now. Please try again."


class ResearchInputError(ResearchError):
    user_message = "Analyze a topic first, then start research from the resulting blueprint."


class ResearchProviderError(ResearchError):
    """One external research provider failed (the pipeline may continue)."""

    user_message = "One or more academic sources were unavailable. Partial results may be shown."

    def __init__(self, provider: str, message: str) -> None:
        super().__init__(f"{provider}: {message}")
        self.provider = provider


class ResearchParseError(ResearchError):
    user_message = "An academic source returned unreadable data. Please try again."


class ResearchValidationError(ResearchError):
    user_message = "The research result was incomplete or inconsistent. Please try again."


class ResearchUnavailableError(ResearchError):
    user_message = (
        "No academic source service could be reached. Check your internet connection and try again."
    )
