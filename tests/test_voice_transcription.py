"""Unit tests for Groq Whisper transcription (mocked requests)."""

from __future__ import annotations

import pytest

from studymate.ai.errors import (
    AIAuthenticationError,
    AIConfigurationError,
    AINetworkError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIRequestTooLargeError,
    AIResponseError,
)
from studymate.ai.transcription import (
    DEFAULT_WHISPER_MODEL,
    AITranscriptionError,
    TranscriptionService,
)

AUDIO = b"RIFF....WAVEfake-audio"


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


def test_missing_key_is_not_configured():
    service = TranscriptionService(api_key="")
    assert service.is_configured() is False


def test_missing_key_raises_configuration_error():
    service = TranscriptionService(api_key="")
    with pytest.raises(AIConfigurationError):
        service.transcribe(AUDIO)


def test_success_sends_multipart_request(monkeypatch):
    service = TranscriptionService(api_key="secret")

    def fake_post(url, headers, files, data, timeout):
        assert url.endswith("/audio/transcriptions")
        assert headers["Authorization"] == "Bearer secret"
        assert files["file"][0] == "question.wav"
        assert files["file"][1] == AUDIO
        assert data["model"] == DEFAULT_WHISPER_MODEL
        return FakeResponse(200, {"text": "  What is a binary\nsearch tree?  "})

    monkeypatch.setattr("studymate.ai.transcription.requests.post", fake_post)
    assert service.transcribe(AUDIO) == "What is a binary search tree?"


def test_empty_audio_rejected_without_network(monkeypatch):
    def fail(*_args, **_kwargs):
        raise AssertionError("network must not be used for empty audio")

    monkeypatch.setattr("studymate.ai.transcription.requests.post", fail)
    with pytest.raises(AITranscriptionError):
        TranscriptionService(api_key="secret").transcribe(b"")


def test_oversized_audio_rejected_without_network(monkeypatch):
    def fail(*_args, **_kwargs):
        raise AssertionError("network must not be used for oversized audio")

    monkeypatch.setattr("studymate.ai.transcription.requests.post", fail)
    service = TranscriptionService(api_key="secret", max_audio_bytes=len(AUDIO) - 1)
    with pytest.raises(AIRequestTooLargeError):
        service.transcribe(AUDIO)


def test_auth_error(monkeypatch):
    monkeypatch.setattr(
        "studymate.ai.transcription.requests.post",
        lambda *a, **k: FakeResponse(401, {"error": {"message": "bad key"}}),
    )
    with pytest.raises(AIAuthenticationError):
        TranscriptionService(api_key="secret").transcribe(AUDIO)


def test_rate_limit_error(monkeypatch):
    monkeypatch.setattr(
        "studymate.ai.transcription.requests.post",
        lambda *a, **k: FakeResponse(429, {"error": {"message": "rate limit"}}),
    )
    with pytest.raises(AIRateLimitError):
        TranscriptionService(api_key="secret").transcribe(AUDIO)


def test_size_error(monkeypatch):
    monkeypatch.setattr(
        "studymate.ai.transcription.requests.post",
        lambda *a, **k: FakeResponse(413, {}),
    )
    with pytest.raises(AIRequestTooLargeError):
        TranscriptionService(api_key="secret").transcribe(AUDIO)


def test_server_error(monkeypatch):
    monkeypatch.setattr(
        "studymate.ai.transcription.requests.post",
        lambda *a, **k: FakeResponse(503, {}),
    )
    with pytest.raises(AIProviderUnavailableError):
        TranscriptionService(api_key="secret").transcribe(AUDIO)


def test_bad_request(monkeypatch):
    monkeypatch.setattr(
        "studymate.ai.transcription.requests.post",
        lambda *a, **k: FakeResponse(400, {}),
    )
    with pytest.raises(AITranscriptionError):
        TranscriptionService(api_key="secret").transcribe(AUDIO)


def test_timeout_becomes_network_error(monkeypatch):
    import requests

    def fake_post(*_args, **_kwargs):
        raise requests.Timeout("slow")

    monkeypatch.setattr("studymate.ai.transcription.requests.post", fake_post)
    with pytest.raises(AINetworkError):
        TranscriptionService(api_key="secret").transcribe(AUDIO)


def test_non_json_response(monkeypatch):
    monkeypatch.setattr(
        "studymate.ai.transcription.requests.post",
        lambda *a, **k: FakeResponse(200, ValueError("not json")),
    )
    with pytest.raises(AIResponseError):
        TranscriptionService(api_key="secret").transcribe(AUDIO)


def test_empty_text_response(monkeypatch):
    monkeypatch.setattr(
        "studymate.ai.transcription.requests.post",
        lambda *a, **k: FakeResponse(200, {"text": "   "}),
    )
    with pytest.raises(AIResponseError):
        TranscriptionService(api_key="secret").transcribe(AUDIO)
