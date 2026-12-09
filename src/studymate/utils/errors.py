"""User-safe error helpers."""

from __future__ import annotations

import logging
import re

LOGGER = logging.getLogger("studymate")

# Redact whole credential-like tokens, not just their prefix.
_CREDENTIAL_PATTERN = re.compile(r"\b(?:gsk_|AIza|sk-)[A-Za-z0-9_\-]*")
_BEARER_PATTERN = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]+")


def user_message_for_exception(exc: Exception) -> str:
    """Return a safe message for unexpected errors."""
    LOGGER.exception("Unexpected application error")
    return (
        "Something went wrong while loading this part of StudyMate AI. "
        "Please refresh the page. If the problem continues, check the local app logs."
    )


def safe_error_text(message: object) -> str:
    """Sanitize error text shown to users/logs (no secrets)."""
    text = str(message or "")
    text = _CREDENTIAL_PATTERN.sub("[REDACTED]", text)
    text = _BEARER_PATTERN.sub("Bearer [REDACTED]", text)
    return text[:500]
