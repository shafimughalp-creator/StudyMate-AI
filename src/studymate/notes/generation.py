"""Bounded AI generation for Phase 5 study notes.

Hard budget: at most 6 initial requests, at most one corrective attempt per
request, and at most 12 HTTP requests in total. Authentication, rate-limit,
network, and configuration failures are never retried.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable

from studymate.ai.base import ProviderResponse
from studymate.ai.errors import AIResponseError
from studymate.ai.service import AIService
from studymate.analysis.models import TopicAnalysis
from studymate.config.settings import AISettings
from studymate.config.subjects import Subject
from studymate.notes.content_policy import ContentPolicy
from studymate.notes.digest import SectionDigest
from studymate.notes.errors import (
    NotesGenerationError,
    NotesIncompleteError,
    NotesParseError,
    NotesValidationError,
)
from studymate.notes.outline import PlannedSection
from studymate.notes.prompts import (
    build_section_system_prompt,
    build_section_user_prompt,
    build_synthesis_system_prompt,
    build_synthesis_user_prompt,
)
from studymate.notes.schema import (
    build_section_response_format,
    build_synthesis_response_format,
)
from studymate.notes.validation import validate_section_payload, validate_synthesis_payload

LOGGER = logging.getLogger("studymate.notes")

MAX_HTTP_REQUESTS = 12

CORRECTIVE_NOTE = (
    "The previous response was invalid: it did not match the schema or the validation "
    "rules. Return the complete JSON object again, including every required field. "
    "For FAQs: exactly 7 answers, each exactly two sentences. For viva: exactly 10 questions."
)

_RECOVERABLE_FAILURES = (
    AIResponseError,
    NotesParseError,
    NotesValidationError,
    NotesIncompleteError,
)


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant is not allowed: {value}")


def parse_notes_json(text: object) -> dict[str, Any]:
    """Parse exactly one JSON object with no fences, prose, or repair."""
    if not isinstance(text, str) or not text.strip():
        raise NotesParseError("The model returned an empty response.")
    stripped = text.strip()
    if stripped.startswith("```"):
        raise NotesParseError("The model wrapped its JSON in a markdown fence.")
    try:
        data = json.loads(stripped, parse_constant=_reject_constant)
    except ValueError as exc:
        raise NotesParseError("The model returned malformed JSON.") from exc
    if not isinstance(data, dict):
        raise NotesParseError("The model did not return a JSON object.")
    return data


class NotesGenerator:
    """Owns the bounded request budget and the corrective-attempt policy."""

    def __init__(self, ai_service: AIService, settings: AISettings) -> None:
        self.ai_service = ai_service
        self.settings = settings
        self.ai_requests = 0
        self.corrective_attempts = 0

    def _request(
        self,
        *,
        subject: Subject,
        system_prompt: str,
        user_prompt: str,
        response_format: dict[str, Any],
        max_tokens: int,
    ) -> ProviderResponse:
        if self.ai_requests >= MAX_HTTP_REQUESTS:
            raise NotesGenerationError("The AI request budget for this generation was exhausted.")
        # Respect the free tier's tokens-per-minute limit between calls.
        if self.ai_requests > 0 and self.settings.notes_inter_request_delay_seconds > 0:
            time.sleep(self.settings.notes_inter_request_delay_seconds)
        self.ai_requests += 1
        response = self.ai_service.generate_reply(
            subject=subject,
            history=[{"role": "user", "content": user_prompt}],
            response_format=response_format,
            max_completion_tokens=max_tokens,
            system_prompt=system_prompt,
        )
        if response.finish_reason != "stop":
            raise NotesIncompleteError(
                f"The response did not finish cleanly (finish_reason={response.finish_reason!r})."
            )
        return response

    def _generate(
        self,
        *,
        subject: Subject,
        system_prompt: str,
        user_prompt: str,
        response_format: dict[str, Any],
        max_tokens: int,
        validator: Callable[[dict[str, Any]], None],
    ) -> dict[str, Any]:
        try:
            response = self._request(
                subject=subject,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_format=response_format,
                max_tokens=max_tokens,
            )
            payload = parse_notes_json(response.text)
            validator(payload)
            return payload
        except _RECOVERABLE_FAILURES as first_error:
            if self.ai_requests >= MAX_HTTP_REQUESTS:
                raise
            self.corrective_attempts += 1
            LOGGER.warning(
                "Notes generation call failed (%s); making 1 corrective attempt.",
                type(first_error).__name__,
            )
            response = self._request(
                subject=subject,
                system_prompt=system_prompt,
                user_prompt=f"{user_prompt}\n\n{CORRECTIVE_NOTE}",
                response_format=response_format,
                max_tokens=max_tokens,
            )
            payload = parse_notes_json(response.text)
            validator(payload)
            return payload

    def generate_section(
        self,
        blueprint: TopicAnalysis,
        subject: Subject,
        section: PlannedSection,
        digest: SectionDigest,
        policy: ContentPolicy,
    ) -> dict[str, Any]:
        allowed = digest.finding_ids
        return self._generate(
            subject=subject,
            system_prompt=build_section_system_prompt(subject),
            user_prompt=build_section_user_prompt(
                blueprint, subject, section, digest, policy, allowed
            ),
            response_format=build_section_response_format(allowed),
            max_tokens=self.settings.notes_max_completion_tokens,
            validator=lambda payload: validate_section_payload(
                payload, allowed_finding_ids=allowed
            ),
        )

    def generate_synthesis(
        self,
        blueprint: TopicAnalysis,
        subject: Subject,
        research_context: str,
    ) -> dict[str, Any]:
        return self._generate(
            subject=subject,
            system_prompt=build_synthesis_system_prompt(subject),
            user_prompt=build_synthesis_user_prompt(blueprint, subject, research_context),
            response_format=build_synthesis_response_format(),
            max_tokens=self.settings.notes_synthesis_max_completion_tokens,
            validator=validate_synthesis_payload,
        )
