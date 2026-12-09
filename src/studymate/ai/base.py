"""Provider-agnostic AI interfaces and data models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, Sequence


@dataclass(frozen=True, slots=True)
class ChatMessage:
    """A single conversation message."""

    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass(frozen=True, slots=True)
class ProviderResponse:
    """Normalized provider response."""

    text: str
    model: str
    provider: str
    finish_reason: str | None = None
    usage: dict[str, Any] = field(default_factory=dict)
    raw_id: str | None = None


class AIProvider(Protocol):
    """Contract every AI provider must satisfy."""

    name: str
    model: str

    def is_configured(self) -> bool:
        """Return True when required credentials/config are present."""

    def generate(
        self,
        messages: Sequence[ChatMessage],
        *,
        response_format: dict[str, Any] | None = None,
        max_completion_tokens: int | None = None,
    ) -> ProviderResponse:
        """Generate a response from a conversation.

        ``response_format`` optionally enables strict JSON Schema structured
        output. ``max_completion_tokens`` optionally overrides the provider cap.
        Both default to the existing Phase 2 behaviour when omitted.
        """
