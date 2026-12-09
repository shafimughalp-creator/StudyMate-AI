"""Provider factory. Selects the configured provider.

No paid fallback. No silent provider switching.
"""

from __future__ import annotations

from studymate.ai.base import AIProvider
from studymate.ai.errors import AIConfigurationError
from studymate.ai.providers.groq_provider import GroqProvider
from studymate.config.settings import AISettings, load_ai_settings


def get_ai_provider(settings: AISettings | None = None) -> AIProvider:
    """Return the configured AI provider instance."""
    settings = settings or load_ai_settings()

    provider_name = (settings.provider or "groq").lower().strip()
    if provider_name != "groq":
        raise AIConfigurationError(
            f"Unsupported AI provider configured: {provider_name!r}.",
            user_message=(
                "The configured AI provider is not supported in this version. "
                "Set STUDYMATE_AI_PROVIDER=groq (free tier) or leave it unset."
            ),
        )

    provider = GroqProvider(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        timeout_seconds=settings.request_timeout_seconds,
        max_completion_tokens=settings.max_completion_tokens,
    )

    if not provider.is_configured():
        raise AIConfigurationError()
    return provider
