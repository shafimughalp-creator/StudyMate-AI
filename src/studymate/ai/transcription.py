"""Speech-to-text transcription via Groq Whisper (free tier).

The same Groq API key used for chat also grants free-tier access to the
Whisper transcription models, so voice input costs nothing extra.
No paid fallback, no automatic provider switching.

Recorded audio is sent once to Groq for transcription and is never stored
by the application.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

from studymate.ai.errors import (
    AIAuthenticationError,
    AIConfigurationError,
    AINetworkError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIRequestTooLargeError,
    AIResponseError,
    StudyMateAIError,
)

DEFAULT_WHISPER_MODEL = "whisper-large-v3-turbo"
# Groq's free tier caps audio uploads at 25 MB; keep a margin below it.
DEFAULT_MAX_AUDIO_BYTES = 24 * 1024 * 1024


class AITranscriptionError(StudyMateAIError):
    """Raised when recorded audio cannot be transcribed."""

    user_message = (
        "StudyMate AI could not transcribe that recording. Please record your question "
        "again, a little closer to the microphone."
    )


@dataclass(frozen=True, slots=True)
class TranscriptionService:
    """Transcribe recorded audio with Groq's free Whisper endpoint."""

    api_key: str
    model: str = DEFAULT_WHISPER_MODEL
    timeout_seconds: float = 60.0
    max_audio_bytes: int = DEFAULT_MAX_AUDIO_BYTES
    base_url: str = "https://api.groq.com/openai/v1"

    def is_configured(self) -> bool:
        return bool((self.api_key or "").strip())

    def transcribe(
        self,
        audio_bytes: bytes,
        *,
        filename: str = "question.wav",
        content_type: str = "audio/wav",
    ) -> str:
        """Return the spoken text for one recording.

        Raises typed ``StudyMateAIError`` subclasses on configuration,
        network, size, provider, or response failures.
        """
        if not self.is_configured():
            raise AIConfigurationError()
        if not audio_bytes:
            raise AITranscriptionError("No audio was recorded.")
        if len(audio_bytes) > self.max_audio_bytes:
            raise AIRequestTooLargeError(
                "The recording is too long for the free transcription limit.",
                user_message=(
                    "That recording is too long for the free transcription limit. "
                    "Keep your spoken question short and try again."
                ),
            )

        # The key is sent only in the header and is never logged.
        headers = {"Authorization": f"Bearer {self.api_key.strip()}"}
        files = {"file": (filename or "question.wav", audio_bytes, content_type or "audio/wav")}
        data = {"model": self.model, "response_format": "json"}

        try:
            response = requests.post(
                f"{self.base_url.rstrip('/')}/audio/transcriptions",
                headers=headers,
                files=files,
                data=data,
                timeout=self.timeout_seconds,
            )
        except requests.Timeout as exc:
            raise AINetworkError("Groq transcription request timed out.") from exc
        except requests.RequestException as exc:
            raise AINetworkError("Groq transcription request failed.") from exc

        if response.status_code >= 400:
            self._raise_for_error(response)

        try:
            payload: Any = response.json()
        except ValueError as exc:
            raise AIResponseError("Groq returned a non-JSON transcription response.") from exc

        text = payload.get("text") if isinstance(payload, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise AIResponseError("Groq returned an empty transcription.")

        # Whisper may return newlines; questions read best as one paragraph.
        return " ".join(text.split())

    def _raise_for_error(self, response: requests.Response) -> None:
        status = response.status_code
        if status in (401, 403):
            raise AIAuthenticationError(f"Groq transcription auth failed ({status}).")
        if status == 429:
            raise AIRateLimitError(f"Groq transcription rate limit hit ({status}).")
        if status == 413:
            raise AIRequestTooLargeError(f"Groq rejected the audio size ({status}).")
        if 500 <= status <= 599:
            raise AIProviderUnavailableError(f"Groq transcription unavailable ({status}).")
        if status == 400:
            raise AITranscriptionError(f"Groq rejected the transcription request ({status}).")
        raise AIProviderUnavailableError(f"Groq transcription request failed ({status}).")
