"""AI service layer used by the Streamlit UI.

The UI calls this service; it never talks to provider SDKs/HTTP directly.
"""

from __future__ import annotations

import logging
from typing import Any, Sequence

from studymate.ai.base import AIProvider, ChatMessage, ProviderResponse
from studymate.ai.errors import AIRequestTooLargeError, StudyMateAIError
from studymate.ai.prompts import build_system_prompt
from studymate.ai.provider_factory import get_ai_provider
from studymate.config.settings import AISettings, load_ai_settings
from studymate.config.subjects import Subject

LOGGER = logging.getLogger("studymate.ai")


def _trim_history(messages: Sequence[ChatMessage], *, max_messages: int, max_chars: int) -> list[ChatMessage]:
    """Keep recent context within conservative limits.

    Always preserves the first system message when present.
    """
    if not messages:
        return []

    system: list[ChatMessage] = []
    rest: list[ChatMessage] = list(messages)
    if rest and rest[0].role == "system":
        system = [rest[0]]
        rest = rest[1:]

    # Keep most recent messages first by count.
    if max_messages > 0 and len(rest) > max_messages:
        rest = rest[-max_messages:]

    # Then enforce a rough char budget (conservative, provider-agnostic).
    def total_chars(items: list[ChatMessage]) -> int:
        return sum(len(m.content) for m in items)

    trimmed = list(rest)
    while system + trimmed and total_chars(system + trimmed) > max_chars and len(trimmed) > 1:
        trimmed.pop(0)

    # If still too large (single huge message), let caller raise a clear error.
    return system + trimmed


class AIService:
    """Coordinates prompt construction, context trimming, and provider calls."""

    def __init__(self, provider: AIProvider | None = None, settings: AISettings | None = None):
        self.settings = settings or load_ai_settings()
        self.provider = provider or get_ai_provider(self.settings)

    @property
    def provider_name(self) -> str:
        return getattr(self.provider, "name", "unknown")

    @property
    def model_name(self) -> str:
        return getattr(self.provider, "model", "unknown")

    def build_messages(
        self,
        *,
        subject: Subject,
        history: Sequence[dict[str, str]],
        system_prompt: str | None = None,
        teaching_plan: object | None = None,
    ) -> list[ChatMessage]:
        messages: list[ChatMessage] = [
            ChatMessage(
                role="system",
                content=system_prompt or build_system_prompt(subject, teaching_plan=teaching_plan),
            )
        ]
        for item in history:
            role = str(item.get("role", "")).strip()
            content = str(item.get("content", "")).strip()
            if role in {"user", "assistant"} and content:
                messages.append(ChatMessage(role=role, content=content))
        return _trim_history(
            messages,
            max_messages=self.settings.max_history_messages,
            max_chars=self.settings.max_context_chars,
        )

    def generate_reply(
        self,
        *,
        subject: Subject,
        history: Sequence[dict[str, str]],
        response_format: dict[str, Any] | None = None,
        max_completion_tokens: int | None = None,
        system_prompt: str | None = None,
        teaching_plan: object | None = None,
    ) -> ProviderResponse:
        messages = self.build_messages(
            subject=subject,
            history=history,
            system_prompt=system_prompt,
            teaching_plan=teaching_plan,
        )
        total_chars = sum(len(m.content) for m in messages)
        if total_chars > self.settings.max_context_chars:
            raise AIRequestTooLargeError()

        try:
            if response_format is None and max_completion_tokens is None:
                response = self.provider.generate(messages)
            else:
                response = self.provider.generate(
                    messages,
                    response_format=response_format,
                    max_completion_tokens=max_completion_tokens,
                )
        except StudyMateAIError:
            raise
        except Exception as exc:
            # Do not leak provider/internal details.
            LOGGER.exception("Unexpected AI provider failure")
            raise StudyMateAIError("Unexpected AI failure.") from exc

        if not response.text.strip():
            raise StudyMateAIError(
                "Provider returned empty text.",
                user_message="The AI provider returned an empty response. Please try again.",
            )
        return response
