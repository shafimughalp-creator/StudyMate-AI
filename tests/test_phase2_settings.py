"""Config/settings tests for Phase 2."""

from __future__ import annotations

from studymate.config.settings import load_ai_settings, masked_secret_status


def test_masked_secret_status() -> None:
    assert masked_secret_status("") == "missing"
    assert masked_secret_status("abc") == "configured"


def test_load_ai_settings_defaults(monkeypatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("STUDYMATE_AI_PROVIDER", raising=False)
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    monkeypatch.delenv("STUDYMATE_AI_MAX_INPUT_CHARS", raising=False)
    s = load_ai_settings()
    assert s.provider == "groq"
    assert s.groq_model == "openai/gpt-oss-20b"
    assert s.max_input_chars == 2000
    assert s.has_groq_key is False
