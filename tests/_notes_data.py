"""Shared builders for Phase 5 notes tests (not a test module)."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from _phase3_data import TOPIC, valid_in_scope_payload
from _research_data import run_pipeline
from studymate.ai.base import ProviderResponse
from studymate.analysis.models import TopicAnalysis
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.settings import AISettings
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.notes.models import StudyNotes
from studymate.notes.service import NotesService

SUBJECTS = load_subjects()
DS = get_subject_by_name("Data Structures", SUBJECTS)
assert DS is not None


def blueprint() -> TopicAnalysis:
    return validate_topic_analysis(valid_in_scope_payload(), subject=DS, original_topic=TOPIC)


def research():
    return run_pipeline()


def settings() -> AISettings:
    return AISettings(
        provider="groq",
        groq_api_key="fake-unit-test-key",
        groq_model="openai/gpt-oss-20b",
        request_timeout_seconds=5.0,
        max_input_chars=2000,
        max_history_messages=12,
        max_context_chars=18000,
        max_completion_tokens=1024,
        app_request_limit=40,
        analysis_max_completion_tokens=4096,
        notes_max_sections=5,
        notes_max_completion_tokens=2500,
        notes_synthesis_max_completion_tokens=2000,
    )


def section_payload(
    *,
    finding_ids: tuple[str, ...] = (),
    title: str = "Test section",
    example_kind: str = "",
    code: str = "",
    expected_output: str = "",
    formula_expression: str = "",
    explanation: tuple[str, ...] = (
        "A meaningful explanation paragraph for the covered blueprint item.",
        "A second paragraph connecting the concept to its academic context.",
    ),
    key_points: tuple[str, ...] = ("First key point.", "Second key point."),
    complexity_note: str = "",
) -> dict[str, Any]:
    return {
        "title": title,
        "explanation": list(explanation),
        "key_points": list(key_points),
        "finding_ids": list(finding_ids),
        "complexity_note": complexity_note,
        "example": {
            "kind": example_kind,
            "description": "A worked example." if example_kind else "",
            "code": code,
            "expected_output": expected_output,
        },
        "formula": {
            "expression": formula_expression,
            "explanation": "The formula explanation." if formula_expression else "",
            "variables": [{"symbol": "n", "meaning": "input size"}] if formula_expression else [],
        },
    }


def synthesis_payload() -> dict[str, Any]:
    return {
        "introduction": "This topic introduces the core ideas and connects them to practice.",
        "faqs": [
            {
                "question": f"What is a key idea in FAQ question {index}?",
                "answer": f"The first sentence answers question {index}. The second sentence adds useful context.",
            }
            for index in range(1, 8)
        ],
        "viva_questions": [f"Viva question number {index}?" for index in range(1, 11)],
    }


class FakeNotesAIService:
    """Deterministic AI stand-in that answers section and synthesis calls."""

    name = "fake"
    model = "fake-model"

    def __init__(
        self,
        section_payloads: list[Any] | None = None,
        synthesis: Any | None = None,
        *,
        override: dict[int, Any] | None = None,
    ) -> None:
        self.section_payloads = list(section_payloads or [])
        self.synthesis = synthesis if synthesis is not None else synthesis_payload()
        self.override = dict(override or {})
        self.calls: list[dict[str, Any]] = []

    def generate_reply(self, **kwargs):
        self.calls.append(kwargs)
        call_index = len(self.calls)
        if call_index in self.override:
            outcome = self.override[call_index]
            if isinstance(outcome, Exception):
                raise outcome
            if isinstance(outcome, ProviderResponse):
                return outcome
            return ProviderResponse(
                text=outcome if isinstance(outcome, str) else json.dumps(outcome),
                model=self.model,
                provider=self.name,
                finish_reason="stop",
            )
        response_format = kwargs.get("response_format") or {}
        schema = (response_format.get("json_schema") or {}).get("schema") or {}
        is_synthesis = "introduction" in (schema.get("properties") or {})
        payload = self.synthesis if is_synthesis else (
            self.section_payloads.pop(0) if self.section_payloads else section_payload()
        )
        if isinstance(payload, Exception):
            raise payload
        return ProviderResponse(
            text=payload if isinstance(payload, str) else json.dumps(payload),
            model=self.model,
            provider=self.name,
            finish_reason="stop",
        )


def run_notes(ai_service: FakeNotesAIService, *, blueprint_in: TopicAnalysis | None = None, research_in=None) -> StudyNotes:
    service = NotesService(ai_service=ai_service, settings=settings())
    return service.run(blueprint_in or blueprint(), research_in or research())


@lru_cache(maxsize=1)
def valid_notes() -> StudyNotes:
    """A fully valid StudyNotes built by the real service with a fake AI."""
    from studymate.notes.digest import build_digest
    from studymate.notes.outline import build_outline

    topic = blueprint()
    research_result = research()
    outline = build_outline(topic)
    digests = build_digest(topic, research_result, outline)
    payloads = [
        section_payload(finding_ids=digests[section.section_id].finding_ids[:1])
        for section in outline.sections
    ]
    return run_notes(
        FakeNotesAIService(section_payloads=payloads),
        blueprint_in=topic,
        research_in=research_result,
    )
