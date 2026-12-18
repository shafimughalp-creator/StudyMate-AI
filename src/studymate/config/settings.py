"""Configuration helpers for AI provider integration."""

from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except Exception:  # optional dependency at runtime in some environments
    load_dotenv = None

# Load local .env if present (no-op when absent). Real secrets must never be committed.
if load_dotenv is not None:
    load_dotenv(override=False)


def _clean(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def get_secret(name: str) -> str:
    """Read a secret from environment, then Streamlit secrets (if available)."""
    env_value = _clean(os.getenv(name))
    if env_value:
        return env_value

    # Streamlit secrets are optional and only available in Streamlit runtime.
    try:
        import streamlit as st  # type: ignore

        secrets = getattr(st, "secrets", None)
        if secrets is not None and name in secrets:
            return _clean(secrets[name])
    except Exception:
        # Never fail config lookup because Streamlit secrets are unavailable.
        return ""
    return ""


def get_setting(name: str, default: str = "") -> str:
    value = _clean(os.getenv(name))
    return value or default


@dataclass(frozen=True, slots=True)
class AISettings:
    provider: str
    groq_api_key: str
    groq_model: str
    request_timeout_seconds: float
    max_input_chars: int
    max_history_messages: int
    max_context_chars: int
    max_completion_tokens: int
    app_request_limit: int
    analysis_max_completion_tokens: int = 4096
    notes_max_sections: int = 5
    notes_max_completion_tokens: int = 2500
    notes_synthesis_max_completion_tokens: int = 2000
    notes_inter_request_delay_seconds: float = 0.0
    # Voice input: Groq Whisper runs on the same free-tier key as chat.
    whisper_model: str = "whisper-large-v3-turbo"
    voice_max_audio_bytes: int = 24 * 1024 * 1024

    @property
    def has_groq_key(self) -> bool:
        return bool(self.groq_api_key)


def load_ai_settings() -> AISettings:
    """Load AI settings with safe defaults."""
    return AISettings(
        provider=get_setting("STUDYMATE_AI_PROVIDER", "groq").lower() or "groq",
        groq_api_key=get_secret("GROQ_API_KEY"),
        groq_model=get_setting("GROQ_MODEL", "openai/gpt-oss-20b"),
        request_timeout_seconds=float(get_setting("STUDYMATE_AI_TIMEOUT_SECONDS", "30")),
        max_input_chars=int(get_setting("STUDYMATE_AI_MAX_INPUT_CHARS", "2000")),
        max_history_messages=int(get_setting("STUDYMATE_AI_MAX_HISTORY_MESSAGES", "12")),
        max_context_chars=int(get_setting("STUDYMATE_AI_MAX_CONTEXT_CHARS", "18000")),
        max_completion_tokens=int(get_setting("STUDYMATE_AI_MAX_COMPLETION_TOKENS", "1024")),
        app_request_limit=int(get_setting("STUDYMATE_AI_APP_REQUEST_LIMIT", "40")),
        analysis_max_completion_tokens=int(
            get_setting("STUDYMATE_AI_ANALYSIS_MAX_COMPLETION_TOKENS", "4096")
        ),
        notes_max_sections=int(get_setting("STUDYMATE_NOTES_MAX_SECTIONS", "5")),
        notes_max_completion_tokens=int(get_setting("STUDYMATE_NOTES_MAX_COMPLETION_TOKENS", "2500")),
        notes_synthesis_max_completion_tokens=int(
            get_setting("STUDYMATE_NOTES_SYNTHESIS_MAX_COMPLETION_TOKENS", "2000")
        ),
        notes_inter_request_delay_seconds=float(
            get_setting("STUDYMATE_NOTES_INTER_REQUEST_DELAY_SECONDS", "30")
        ),
        whisper_model=get_setting("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo"),
        voice_max_audio_bytes=int(
            get_setting("STUDYMATE_VOICE_MAX_AUDIO_BYTES", str(24 * 1024 * 1024))
        ),
    )


def masked_secret_status(value: str) -> str:
    """Return a non-sensitive presence indicator."""
    return "configured" if _clean(value) else "missing"


@dataclass(frozen=True, slots=True)
class ResearchSettings:
    """Settings for the Phase 4 research engine (free, keyless providers)."""

    request_timeout_seconds: float = 15.0
    max_results_per_provider: int = 5
    max_queries: int = 3
    enabled_providers: tuple[str, ...] = ("openalex", "crossref", "arxiv")
    max_full_text_sources: int = 3
    arxiv_min_interval_seconds: float = 3.0


def load_research_settings() -> ResearchSettings:
    """Load research settings with safe defaults (no credentials required)."""
    providers_raw = get_setting("STUDYMATE_RESEARCH_PROVIDERS", "openalex,crossref,arxiv")
    enabled = tuple(
        name.strip().lower() for name in providers_raw.split(",") if name.strip()
    )
    return ResearchSettings(
        request_timeout_seconds=float(get_setting("STUDYMATE_RESEARCH_TIMEOUT_SECONDS", "15")),
        max_results_per_provider=int(get_setting("STUDYMATE_RESEARCH_MAX_RESULTS", "5")),
        max_queries=int(get_setting("STUDYMATE_RESEARCH_MAX_QUERIES", "3")),
        enabled_providers=enabled or ("openalex", "crossref", "arxiv"),
        max_full_text_sources=int(get_setting("STUDYMATE_RESEARCH_MAX_FULL_TEXT", "3")),
        arxiv_min_interval_seconds=float(
            get_setting("STUDYMATE_RESEARCH_ARXIV_INTERVAL_SECONDS", "3")
        ),
    )
