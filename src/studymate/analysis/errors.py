"""Analysis-specific errors.

They extend the existing :class:`StudyMateAIError` hierarchy so the UI can keep
showing safe ``user_message`` text while provider failures continue to use the
Phase 2 AI errors.
"""

from __future__ import annotations

from studymate.ai.errors import StudyMateAIError


class TopicAnalysisError(StudyMateAIError):
    """Base error for the topic analysis engine."""

    user_message = "StudyMate AI could not analyse that topic right now. Please try again."


class TopicInputError(TopicAnalysisError):
    user_message = "Please enter a topic before analysing it."


class TopicOutOfScopeError(TopicAnalysisError):
    """Reserved for callers that require an in-scope blueprint.

    The default workflow returns an ``out_of_scope`` analysis object so the UI
    can explain the mismatch instead of raising.
    """

    user_message = "This topic does not appear to fit the selected subject."


class TopicAnalysisParseError(TopicAnalysisError):
    user_message = "The AI returned an unreadable analysis. Please try again."


class TopicAnalysisValidationError(TopicAnalysisError):
    user_message = "The AI returned an incomplete analysis. Please try again."


class TopicAnalysisIncompleteError(TopicAnalysisError):
    user_message = "The AI analysis was cut off before it finished. Please try again."
