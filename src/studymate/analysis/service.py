"""Orchestration service for the Phase 3 topic analysis engine.

It reuses the existing Phase 2 ``AIService``/provider stack: strict schema,
strict parsing, local validation. A failed structured response (provider-side
schema rejection, parse error, or local validation error) gets **at most one**
corrective generation attempt with the same provider and model. Other failures
(auth, rate limit, network, truncation, configuration) are never retried.
"""

from __future__ import annotations

import logging

from studymate.ai.errors import AIResponseError
from studymate.ai.prompts import build_analysis_system_prompt, build_analysis_user_prompt
from studymate.ai.service import AIService
from studymate.analysis.errors import (
    TopicAnalysisIncompleteError,
    TopicAnalysisParseError,
    TopicAnalysisValidationError,
    TopicInputError,
)
from studymate.analysis.models import TopicAnalysis
from studymate.analysis.parser import parse_topic_analysis_json
from studymate.analysis.schema import build_response_format
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.settings import AISettings, load_ai_settings
from studymate.config.subjects import Subject
from studymate.utils.errors import safe_error_text

LOGGER = logging.getLogger("studymate.analysis")

MAX_CORRECTIVE_ATTEMPTS = 1

CORRECTIVE_NOTE = (
    "The previous response did not conform to the required schema or validation rules. "
    "Return the complete JSON object again, including every required top-level and nested field. "
    "Use [] for arrays that do not apply and never omit a field."
)

_RECOVERABLE_FAILURES = (AIResponseError, TopicAnalysisParseError, TopicAnalysisValidationError)


class TopicAnalysisService:
    """Turns a subject + topic into a validated :class:`TopicAnalysis`."""

    def __init__(
        self,
        ai_service: AIService | None = None,
        settings: AISettings | None = None,
    ) -> None:
        self.settings = settings or (ai_service.settings if ai_service is not None else load_ai_settings())
        self.ai_service = ai_service or AIService(settings=self.settings)
        # Observable API usage: 0 or 1 extra request per analyze() call.
        self.corrective_attempts_used = 0

    def _validate_input(self, topic: object, clarification: object) -> tuple[str, str | None]:
        if not isinstance(topic, str) or not topic.strip():
            raise TopicInputError("Please enter a topic before analysing it.")
        normalized_topic = topic.strip()
        if len(normalized_topic) > self.settings.max_input_chars:
            raise TopicInputError(
                f"Please keep the topic under {self.settings.max_input_chars} characters."
            )

        normalized_clarification: str | None = None
        if clarification is not None:
            if not isinstance(clarification, str):
                raise TopicInputError("The clarification must be text.")
            normalized_clarification = clarification.strip() or None
            if (
                normalized_clarification is not None
                and len(normalized_clarification) > self.settings.max_input_chars
            ):
                raise TopicInputError(
                    f"Please keep the clarification under {self.settings.max_input_chars} characters."
                )
        return normalized_topic, normalized_clarification

    def _run_once(
        self,
        subject: Subject,
        topic: str,
        clarification: str | None,
        *,
        corrective: bool = False,
    ) -> TopicAnalysis:
        user_prompt = build_analysis_user_prompt(subject, topic, clarification)
        if corrective:
            user_prompt = f"{user_prompt}\n\n{CORRECTIVE_NOTE}"

        response = self.ai_service.generate_reply(
            subject=subject,
            history=[{"role": "user", "content": user_prompt}],
            response_format=build_response_format(),
            max_completion_tokens=self.settings.analysis_max_completion_tokens,
            system_prompt=build_analysis_system_prompt(subject),
        )

        if response.finish_reason != "stop":
            raise TopicAnalysisIncompleteError(
                f"The analysis did not finish cleanly (finish_reason={response.finish_reason!r})."
            )

        data = parse_topic_analysis_json(response.text)
        return validate_topic_analysis(data, subject=subject, original_topic=topic)

    def analyze(
        self,
        subject: Subject,
        topic: object,
        *,
        clarification: object = None,
    ) -> TopicAnalysis:
        """Run the analysis, with at most one corrective generation attempt."""
        normalized_topic, normalized_clarification = self._validate_input(topic, clarification)
        self.corrective_attempts_used = 0

        try:
            return self._run_once(subject, normalized_topic, normalized_clarification)
        except _RECOVERABLE_FAILURES as first_error:
            LOGGER.warning(
                "Topic analysis failed (%s: %s); making %d corrective attempt(s).",
                type(first_error).__name__,
                safe_error_text(str(first_error)),
                MAX_CORRECTIVE_ATTEMPTS,
            )
            self.corrective_attempts_used = MAX_CORRECTIVE_ATTEMPTS
            return self._run_once(
                subject,
                normalized_topic,
                normalized_clarification,
                corrective=True,
            )
