"""Groq provider implementation using the existing requests dependency.

We use Groq's OpenAI-compatible chat completions endpoint via HTTPS.
No paid fallback, no automatic provider switching.
"""

from __future__ import annotations

from typing import Any, Sequence

import requests

from studymate.ai.base import AIProvider, ChatMessage, ProviderResponse
from studymate.ai.errors import (
    AIAuthenticationError,
    AINetworkError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIRequestTooLargeError,
    AIResponseError,
    AIConfigurationError,
)


class GroqProvider(AIProvider):
    name = "groq"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "openai/gpt-oss-20b",
        timeout_seconds: float = 30.0,
        max_completion_tokens: int = 1024,
        base_url: str = "https://api.groq.com/openai/v1",
        response_format: dict[str, Any] | None = None,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_completion_tokens = max_completion_tokens
        self.base_url = base_url.rstrip("/")
        self.response_format = response_format

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _headers(self) -> dict[str, str]:
        # Never log or expose this value.
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def generate(
        self,
        messages: Sequence[ChatMessage],
        *,
        response_format: dict[str, Any] | None = None,
        max_completion_tokens: int | None = None,
    ) -> ProviderResponse:
        if not self.is_configured():
            raise AIConfigurationError()

        fmt = response_format if response_format is not None else self.response_format
        tokens = max_completion_tokens if max_completion_tokens is not None else self.max_completion_tokens

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            # Strict JSON structured output expects deterministic sampling.
            "temperature": 0.0 if fmt is not None else 0.3,
            "max_completion_tokens": tokens,
            "stream": False,
        }
        if fmt is not None:
            payload["response_format"] = fmt

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
                timeout=self.timeout_seconds,
            )
        except requests.Timeout as exc:
            raise AINetworkError("Groq request timed out.") from exc
        except requests.RequestException as exc:
            raise AINetworkError("Groq request failed.") from exc

        if response.status_code >= 400:
            self._raise_for_error(response)

        try:
            data = response.json()
        except ValueError as exc:
            raise AIResponseError("Groq returned non-JSON response.") from exc

        return self._parse_response(data)

    def _raise_for_error(self, response: requests.Response) -> None:
        status = response.status_code
        message = self._safe_error_message(response)
        lower = message.lower()

        if status in (401, 403):
            raise AIAuthenticationError(f"Groq auth failed ({status}).")
        if status == 429:
            raise AIRateLimitError(f"Groq rate/quota limit hit ({status}).")
        if status == 413 or "too large" in lower or "context" in lower and "length" in lower:
            raise AIRequestTooLargeError(f"Groq request too large ({status}).")
        if status == 400 and ("context" in lower or "token" in lower or "too long" in lower):
            raise AIRequestTooLargeError(f"Groq rejected request size ({status}).")
        if 500 <= status <= 599:
            raise AIProviderUnavailableError(f"Groq unavailable ({status}).")
        if status == 400:
            raise AIResponseError(f"Groq rejected request ({status}). {message}")
        raise AIProviderUnavailableError(f"Groq request failed ({status}).")

    @staticmethod
    def _safe_error_message(response: requests.Response) -> str:
        """Extract a safe error string without leaking secrets."""
        try:
            data = response.json()
        except Exception:
            return f"HTTP {response.status_code}"
        err = data.get("error")
        if isinstance(err, dict):
            msg = err.get("message")
            if isinstance(msg, str):
                # Redact anything that looks like a key.
                cleaned = msg.replace("Bearer ", "Bearer [REDACTED]")
                return cleaned[:300]
        return f"HTTP {response.status_code}"

    def _parse_response(self, data: dict[str, Any]) -> ProviderResponse:
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise AIResponseError("Groq response missing choices.")

        first = choices[0] if isinstance(choices[0], dict) else None
        if not first:
            raise AIResponseError("Groq response choice was invalid.")

        message = first.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise AIResponseError("Groq returned an empty message.")

        usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        model = str(data.get("model") or self.model)
        finish = first.get("finish_reason") if isinstance(first.get("finish_reason"), str) else None
        raw_id = str(data.get("id")) if data.get("id") else None
        return ProviderResponse(
            text=content.strip(),
            model=model,
            provider=self.name,
            finish_reason=finish,
            usage=usage,
            raw_id=raw_id,
        )
