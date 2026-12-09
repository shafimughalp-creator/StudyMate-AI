"""Service orchestration tests for Phase 3 topic analysis (mocked provider)."""

from __future__ import annotations

import json

import pytest

from _phase3_data import valid_in_scope_payload
from studymate.ai.base import ProviderResponse
from studymate.ai.errors import AIRateLimitError
from studymate.analysis.errors import (
    TopicAnalysisIncompleteError,
    TopicAnalysisParseError,
    TopicAnalysisValidationError,
    TopicInputError,
)
from studymate.analysis.schema import build_response_format
from studymate.analysis.service import TopicAnalysisService
from studymate.config.settings import AISettings, load_ai_settings
from studymate.config.subjects import get_subject_by_name, load_subjects

SUBJECTS = load_subjects()
DS = get_subject_by_name("Data Structures", SUBJECTS)
assert DS is not None


def _settings() -> AISettings:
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
    )


class FakeAIService:
    def __init__(self, *, payload=None, text: str | None = None, finish_reason="stop", error=None):
        self.settings = _settings()
        self.payload = payload
        self.text = text
        self.finish_reason = finish_reason
        self.error = error
        self.calls: list[dict] = []

    def generate_reply(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        text = self.text if self.text is not None else json.dumps(self.payload)
        return ProviderResponse(
            text=text,
            model="fake-model",
            provider="fake",
            finish_reason=self.finish_reason,
        )


def _service(fake: FakeAIService) -> TopicAnalysisService:
    return TopicAnalysisService(ai_service=fake, settings=fake.settings)


def test_valid_model_output_becomes_a_typed_analysis() -> None:
    fake = FakeAIService(payload=valid_in_scope_payload())
    analysis = _service(fake).analyze(DS, "How does a binary search tree maintain order?")
    assert analysis.is_in_scope is True
    assert analysis.subject == "Data Structures"
    assert len(fake.calls) == 1


def test_approved_response_format_is_forwarded() -> None:
    fake = FakeAIService(payload=valid_in_scope_payload())
    _service(fake).analyze(DS, "BST ordering")
    assert fake.calls[0]["response_format"] == build_response_format()


def test_analysis_token_budget_is_forwarded() -> None:
    fake = FakeAIService(payload=valid_in_scope_payload())
    _service(fake).analyze(DS, "BST ordering")
    assert fake.calls[0]["max_completion_tokens"] == 4096


def test_analysis_system_prompt_is_used() -> None:
    fake = FakeAIService(payload=valid_in_scope_payload())
    _service(fake).analyze(DS, "BST ordering")
    assert "Data Structures" in fake.calls[0]["system_prompt"]
    assert "JSON" in fake.calls[0]["system_prompt"]


def test_non_stop_finish_reason_is_an_incomplete_error() -> None:
    fake = FakeAIService(payload=valid_in_scope_payload(), finish_reason="length")
    with pytest.raises(TopicAnalysisIncompleteError):
        _service(fake).analyze(DS, "BST ordering")


def test_malformed_json_is_a_parse_error() -> None:
    fake = FakeAIService(text="not json at all")
    with pytest.raises(TopicAnalysisParseError):
        _service(fake).analyze(DS, "BST ordering")


def test_schema_valid_but_semantically_invalid_output_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["subject"] = "Civics and Economy"
    fake = FakeAIService(payload=payload)
    with pytest.raises(TopicAnalysisValidationError):
        _service(fake).analyze(DS, "BST ordering")


@pytest.mark.parametrize("topic", ["", "   ", None, 42])
def test_invalid_topic_input_never_calls_the_provider(topic) -> None:
    fake = FakeAIService(payload=valid_in_scope_payload())
    with pytest.raises(TopicInputError):
        _service(fake).analyze(DS, topic)
    assert fake.calls == []


def test_over_long_topic_is_rejected_before_the_provider() -> None:
    fake = FakeAIService(payload=valid_in_scope_payload())
    with pytest.raises(TopicInputError):
        _service(fake).analyze(DS, "x" * 2001)
    assert fake.calls == []


def test_over_long_clarification_is_rejected() -> None:
    fake = FakeAIService(payload=valid_in_scope_payload())
    with pytest.raises(TopicInputError):
        _service(fake).analyze(DS, "BST ordering", clarification="y" * 2001)


def test_provider_errors_propagate_unchanged() -> None:
    fake = FakeAIService(error=AIRateLimitError())
    with pytest.raises(AIRateLimitError):
        _service(fake).analyze(DS, "BST ordering")


def test_clarification_is_delimited_in_the_prompt() -> None:
    fake = FakeAIService(payload=valid_in_scope_payload())
    _service(fake).analyze(DS, "Machine learning", clarification="Focus on supervised learning")
    prompt = fake.calls[0]["history"][0]["content"]
    assert "<clarification>" in prompt
    assert "Focus on supervised learning" in prompt


def test_analysis_token_budget_default_and_override(monkeypatch) -> None:
    monkeypatch.delenv("STUDYMATE_AI_ANALYSIS_MAX_COMPLETION_TOKENS", raising=False)
    assert load_ai_settings().analysis_max_completion_tokens == 4096
    monkeypatch.setenv("STUDYMATE_AI_ANALYSIS_MAX_COMPLETION_TOKENS", "1500")
    assert load_ai_settings().analysis_max_completion_tokens == 1500


# ---------------------------------------------------------------------------
# Bounded corrective generation (Issue A)
# ---------------------------------------------------------------------------


class QueueAIService:
    """Returns queued outcomes (payload dict, raw text, Exception, or ProviderResponse)."""

    def __init__(self, outcomes) -> None:
        self.settings = _settings()
        self.outcomes = list(outcomes)
        self.calls: list[dict] = []

    def generate_reply(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        if isinstance(outcome, ProviderResponse):
            return outcome
        text = outcome if isinstance(outcome, str) else json.dumps(outcome)
        return ProviderResponse(
            text=text, model="fake-model", provider="fake", finish_reason="stop"
        )


def test_corrective_attempt_recovers_from_provider_schema_rejection() -> None:
    from studymate.ai.errors import AIResponseError

    fake = QueueAIService([AIResponseError("schema mismatch"), valid_in_scope_payload()])
    service = _service(fake)
    analysis = service.analyze(DS, "BST ordering")
    assert analysis.is_in_scope is True
    assert len(fake.calls) == 2
    assert service.corrective_attempts_used == 1


def test_corrective_attempt_recovers_from_malformed_json() -> None:
    fake = QueueAIService(["not json at all", valid_in_scope_payload()])
    service = _service(fake)
    analysis = service.analyze(DS, "BST ordering")
    assert analysis.is_in_scope is True
    assert len(fake.calls) == 2


def test_corrective_attempt_recovers_from_local_validation_error() -> None:
    invalid = valid_in_scope_payload()
    invalid["subject"] = "Civics and Economy"
    fake = QueueAIService([invalid, valid_in_scope_payload()])
    service = _service(fake)
    analysis = service.analyze(DS, "BST ordering")
    assert analysis.subject == "Data Structures"
    assert len(fake.calls) == 2


def test_corrective_attempt_is_bounded_to_one() -> None:
    from studymate.ai.errors import AIResponseError

    fake = QueueAIService([AIResponseError("bad"), AIResponseError("still bad")])
    service = _service(fake)
    with pytest.raises(AIResponseError):
        service.analyze(DS, "BST ordering")
    assert len(fake.calls) == 2
    assert service.corrective_attempts_used == 1


def test_rate_limit_is_never_retried() -> None:
    fake = QueueAIService([AIRateLimitError(), valid_in_scope_payload()])
    service = _service(fake)
    with pytest.raises(AIRateLimitError):
        service.analyze(DS, "BST ordering")
    assert len(fake.calls) == 1
    assert service.corrective_attempts_used == 0


def test_truncation_is_never_retried() -> None:
    truncated = ProviderResponse(
        text=valid_in_scope_payload().__repr__(),
        model="fake-model",
        provider="fake",
        finish_reason="length",
    )
    fake = QueueAIService([truncated, valid_in_scope_payload()])
    service = _service(fake)
    with pytest.raises(TopicAnalysisIncompleteError):
        service.analyze(DS, "BST ordering")
    assert len(fake.calls) == 1


def test_corrective_prompt_states_the_previous_response_was_invalid() -> None:
    from studymate.ai.errors import AIResponseError

    fake = QueueAIService([AIResponseError("bad"), valid_in_scope_payload()])
    _service(fake).analyze(DS, "BST ordering")
    first_prompt = fake.calls[0]["history"][0]["content"]
    second_prompt = fake.calls[1]["history"][0]["content"]
    assert second_prompt.startswith(first_prompt)
    assert "previous response did not conform" in second_prompt


def test_failed_correction_never_returns_a_partial_blueprint() -> None:
    invalid = valid_in_scope_payload()
    invalid["learning_objectives"] = []
    fake = QueueAIService([invalid, invalid])
    with pytest.raises(TopicAnalysisValidationError):
        _service(fake).analyze(DS, "BST ordering")


def test_auth_error_is_never_retried() -> None:
    from studymate.ai.errors import AIAuthenticationError

    fake = QueueAIService([AIAuthenticationError(), valid_in_scope_payload()])
    service = _service(fake)
    with pytest.raises(AIAuthenticationError):
        service.analyze(DS, "BST ordering")
    assert len(fake.calls) == 1
    assert service.corrective_attempts_used == 0


def test_network_error_is_never_retried() -> None:
    from studymate.ai.errors import AINetworkError

    fake = QueueAIService([AINetworkError(), valid_in_scope_payload()])
    service = _service(fake)
    with pytest.raises(AINetworkError):
        service.analyze(DS, "BST ordering")
    assert len(fake.calls) == 1
    assert service.corrective_attempts_used == 0


def test_configuration_error_is_never_retried() -> None:
    from studymate.ai.errors import AIConfigurationError

    fake = QueueAIService([AIConfigurationError(), valid_in_scope_payload()])
    service = _service(fake)
    with pytest.raises(AIConfigurationError):
        service.analyze(DS, "BST ordering")
    assert len(fake.calls) == 1
    assert service.corrective_attempts_used == 0


def test_corrective_attempt_reuses_the_same_strict_response_format() -> None:
    from studymate.ai.errors import AIResponseError

    fake = QueueAIService([AIResponseError("bad"), valid_in_scope_payload()])
    _service(fake).analyze(DS, "BST ordering")
    assert fake.calls[0]["response_format"] == fake.calls[1]["response_format"]
    assert fake.calls[0]["response_format"] == build_response_format()


def test_corrective_logging_does_not_expose_credential_like_text(caplog) -> None:
    import logging

    from studymate.ai.errors import AIResponseError

    caplog.set_level(logging.WARNING, logger="studymate.analysis")
    fake = QueueAIService(
        [AIResponseError("provider echoed gsk_live_secret_abc123"), valid_in_scope_payload()]
    )
    _service(fake).analyze(DS, "BST ordering")
    assert "gsk_live_secret_abc123" not in caplog.text


def test_safe_error_text_redacts_credentials_and_bearer_tokens() -> None:
    from studymate.utils.errors import safe_error_text

    text = safe_error_text(
        "key gsk_live_secret_abc123 and Bearer abc.def-123 and AIzaSyExample and sk-proj-999"
    )
    assert "gsk_live_secret_abc123" not in text
    assert "abc.def-123" not in text
    assert "AIzaSyExample" not in text
    assert "sk-proj-999" not in text
    assert "[REDACTED]" in text
    # Ordinary words that merely contain a prefix substring are preserved.
    assert safe_error_text("risk-management") == "risk-management"
