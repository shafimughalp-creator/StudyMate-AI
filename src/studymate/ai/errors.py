"""Application-level AI errors with safe user-facing messages."""

from __future__ import annotations


class StudyMateAIError(Exception):
    """Base AI error."""

    user_message: str = "StudyMate AI could not complete that request right now."

    def __init__(self, message: str | None = None, *, user_message: str | None = None):
        super().__init__(message or self.user_message)
        if user_message:
            self.user_message = user_message


class AIConfigurationError(StudyMateAIError):
    user_message = (
        "The AI provider is not configured yet. Add a valid GROQ_API_KEY in a local .env file "
        "(or Streamlit secrets when deployed later) and restart the app."
    )


class AIAuthenticationError(StudyMateAIError):
    user_message = (
        "The AI provider rejected the API credentials. Check that your GROQ_API_KEY is valid."
    )


class AIRateLimitError(StudyMateAIError):
    user_message = (
        "The free AI quota/rate limit was reached. Please wait a moment and try again. "
        "StudyMate AI will not switch to a paid provider."
    )


class AIProviderUnavailableError(StudyMateAIError):
    user_message = (
        "The AI provider is temporarily unavailable. Please try again in a moment."
    )


class AINetworkError(StudyMateAIError):
    user_message = (
        "StudyMate AI could not reach the AI provider. Check your internet connection and try again."
    )


class AIResponseError(StudyMateAIError):
    user_message = (
        "The AI provider returned an invalid or empty response. Please try again."
    )


class AIRequestTooLargeError(StudyMateAIError):
    user_message = (
        "This conversation is too large for the current free-provider limit. "
        "Reset the conversation or shorten your question, then try again."
    )
