"""Tests for bounded AI generation and the request budget."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from _notes_data import (
    DS,
    FakeNotesAIService,
    blueprint,
    research,
    section_payload,
    settings,
    synthesis_payload,
)
from studymate.ai.base import ProviderResponse
from studymate.ai.errors import (
    AIAuthenticationError,
    AIConfigurationError,
    AINetworkError,
    AIRateLimitError,
    AIResponseError,
)
from studymate.notes.content_policy import derive_content_policy
from studymate.notes.digest import build_digest
from studymate.notes.errors import NotesGenerationError, NotesValidationError
from studymate.notes.generation import MAX_HTTP_REQUESTS, NotesGenerator
from studymate.notes.outline import build_outline


def _context():
    topic = blueprint()
    outline = build_outline(topic)
    digest = build_digest(topic, research(), outline)[outline.sections[0].section_id]
    return topic, outline.sections[0], digest, derive_content_policy(topic)


def _generate(ai: FakeNotesAIService):
    topic, section, digest, policy = _context()
    generator = NotesGenerator(ai, settings())
    payload = generator.generate_section(topic, DS, section, digest, policy)
    return generator, payload


def test_successful_section_generation_uses_one_request() -> None:
    generator, payload = _generate(FakeNotesAIService(section_payloads=[section_payload()]))
    assert payload["title"] == "Test section"
    assert generator.ai_requests == 1
    assert generator.corrective_attempts == 0


def test_malformed_json_gets_one_corrective_attempt() -> None:
    ai = FakeNotesAIService(
        section_payloads=[section_payload()],
        override={1: "not json at all"},
    )
    generator, payload = _generate(ai)
    assert payload["title"] == "Test section"
    assert generator.ai_requests == 2
    assert generator.corrective_attempts == 1


def test_locally_invalid_payload_gets_one_corrective_attempt() -> None:
    invalid = section_payload(explanation=())
    ai = FakeNotesAIService(section_payloads=[section_payload()], override={1: invalid})
    generator, _payload = _generate(ai)
    assert generator.ai_requests == 2
    assert generator.corrective_attempts == 1


@pytest.mark.parametrize(
    "error",
    [AIRateLimitError(), AINetworkError(), AIConfigurationError(), AIAuthenticationError()],
)
def test_prohibited_error_categories_are_never_retried(error) -> None:
    ai = FakeNotesAIService(override={1: error})
    with pytest.raises(type(error)):
        _generate(ai)
    assert len(ai.calls) == 1


def test_truncated_response_may_receive_one_corrective_attempt() -> None:
    truncated = ProviderResponse(
        text="{}", model="fake-model", provider="fake", finish_reason="length"
    )
    ai = FakeNotesAIService(section_payloads=[section_payload()], override={1: truncated})
    generator, _payload = _generate(ai)
    assert generator.ai_requests == 2
    assert generator.corrective_attempts == 1


def test_second_invalid_response_fails_safely() -> None:
    invalid = section_payload(explanation=())
    ai = FakeNotesAIService(override={1: invalid, 2: invalid})
    with pytest.raises(NotesValidationError):
        _generate(ai)
    assert len(ai.calls) == 2


def test_provider_schema_rejection_gets_one_corrective_attempt() -> None:
    ai = FakeNotesAIService(
        section_payloads=[section_payload()],
        override={1: AIResponseError("Generated JSON does not match the expected schema")},
    )
    generator, _payload = _generate(ai)
    assert generator.ai_requests == 2


def test_absolute_http_request_cap_is_enforced() -> None:
    ai = FakeNotesAIService()
    generator = NotesGenerator(ai, settings())
    for _ in range(MAX_HTTP_REQUESTS):
        generator._request(
            subject=DS,
            system_prompt="system",
            user_prompt="user",
            response_format={},
            max_tokens=10,
        )
    assert generator.ai_requests == MAX_HTTP_REQUESTS
    with pytest.raises(NotesGenerationError):
        generator._request(
            subject=DS,
            system_prompt="system",
            user_prompt="user",
            response_format={},
            max_tokens=10,
        )


def test_synthesis_requires_exactly_seven_faqs() -> None:
    bad = synthesis_payload()
    bad["faqs"] = bad["faqs"][:6]
    topic = blueprint()
    ai = FakeNotesAIService(override={1: bad, 2: synthesis_payload()})
    generator = NotesGenerator(ai, settings())
    payload = generator.generate_synthesis(topic, DS, "No findings.")
    assert len(payload["faqs"]) == 7
    assert generator.corrective_attempts == 1


def test_synthesis_requires_two_sentence_answers() -> None:
    bad = synthesis_payload()
    bad["faqs"][0]["answer"] = "Only one sentence."
    topic = blueprint()
    ai = FakeNotesAIService(override={1: bad, 2: bad})
    generator = NotesGenerator(ai, settings())
    with pytest.raises(NotesValidationError):
        generator.generate_synthesis(topic, DS, "No findings.")


def test_synthesis_requires_ten_viva_questions() -> None:
    bad = synthesis_payload()
    bad["viva_questions"] = bad["viva_questions"][:9]
    topic = blueprint()
    ai = FakeNotesAIService(override={1: bad, 2: synthesis_payload()})
    generator = NotesGenerator(ai, settings())
    payload = generator.generate_synthesis(topic, DS, "No findings.")
    assert len(payload["viva_questions"]) == 10


def test_inter_request_delay_is_applied_between_calls_only(monkeypatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr("studymate.notes.generation.time.sleep", lambda seconds: sleeps.append(seconds))
    paced_settings = replace(settings(), notes_inter_request_delay_seconds=10.0)
    ai = FakeNotesAIService()
    generator = NotesGenerator(ai, paced_settings)
    for _ in range(3):
        generator._request(
            subject=DS,
            system_prompt="system",
            user_prompt="user",
            response_format={},
            max_tokens=10,
        )
    assert sleeps == [10.0, 10.0]


def test_section_response_format_is_the_approved_wrapper() -> None:
    """Regression: the bare schema must never be sent as response_format."""
    ai = FakeNotesAIService()
    _generate(ai)
    response_format = ai.calls[0]["response_format"]
    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["name"] == "notes_section"
    assert response_format["json_schema"]["strict"] is True
    assert "properties" in response_format["json_schema"]["schema"]


def test_synthesis_response_format_is_the_approved_wrapper() -> None:
    ai = FakeNotesAIService()
    generator = NotesGenerator(ai, settings())
    generator.generate_synthesis(blueprint(), DS, "No findings.")
    response_format = ai.calls[0]["response_format"]
    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["name"] == "notes_synthesis"
    assert response_format["json_schema"]["strict"] is True
