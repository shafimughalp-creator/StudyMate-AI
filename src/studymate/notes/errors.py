"""Notes-specific errors.

They extend the existing :class:`StudyMateAIError` hierarchy so the UI keeps
showing safe ``user_message`` text.
"""

from __future__ import annotations

from studymate.ai.errors import StudyMateAIError


class NotesError(StudyMateAIError):
    """Base error for the Phase 5 study notes engine."""

    user_message = "StudyMate AI could not generate study notes right now. Please try again."


class NotesInputError(NotesError):
    user_message = "Analyze a topic and complete research before generating study notes."


class NotesGenerationError(NotesError):
    user_message = "The study notes could not be generated completely. Please try again."


class NotesParseError(NotesError):
    user_message = "The AI returned unreadable study notes. Please try again."


class NotesIncompleteError(NotesError):
    user_message = "The AI response was cut off before the study notes finished. Please try again."


class NotesValidationError(NotesError):
    user_message = "The generated study notes were incomplete or inconsistent and were not displayed."
