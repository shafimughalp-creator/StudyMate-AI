# 05 — AI Provider Strategy

**Status:** Phase 2 implemented and closed; Phase 3 planning only  
**Last updated:** 2026-12-07  
**Constraint:** PKR 0. No billing, no card, no paid fallback.

## 1. Current Decision

StudyMate AI uses **one** provider:

| Item | Value |
| --- | --- |
| Provider | Groq Cloud Free plan |
| Model | `openai/gpt-oss-20b` |
| Endpoint | `POST https://api.groq.com/openai/v1/chat/completions` |
| Transport | `requests` (existing dependency) |
| Authentication | `GROQ_API_KEY` from local `.env`, environment, or Streamlit secrets |
| Paid fallback | **None** |
| Automatic provider switching | **None** |
| Billing / payment card | **Not required and not activated** |

There is no paid fallback and no silent provider switching. If Groq fails or the
free quota is exhausted, StudyMate AI shows a safe error and stops.

## 2. Free-Tier Limits

Published Groq Free-plan limits for the configured model at the time of writing:

- **30 requests per minute (RPM)**
- **1,000 requests per day (RPD)**
- **8,000 tokens per minute (TPM)**
- **200,000 tokens per day (TPD)**

These limits are provider-controlled and can change. They are not a guarantee.
The app keeps a separate local per-session request cap as a safeguard; it does
not replace the provider's limits.

## 3. Implemented Behavior

- `settings.py` resolves `GROQ_API_KEY` and safe defaults.
- `provider_factory.py` rejects unknown providers and missing keys.
- `GroqProvider` handles auth, rate-limit/quota, request-size, server, network,
  timeout, and invalid-response failures with typed errors.
- `AIService` builds the subject-aware prompt, trims history/context, rejects
  empty text, and normalises unexpected failures.
- No key is logged, rendered, or written to documentation.
- No model output is treated as trusted HTML.

## 4. Testing and Live Checks

- The pytest suite is hermetic: `tests/conftest.py` hides `GROQ_API_KEY` and
  blocks outbound network access. A local `.env` cannot cause a live call during
  tests.
- Live checks are **not** part of pytest. `scripts/live_smoke.py` makes one small
  request through the real service path and prints only safe metadata (provider,
  model, finish reason, token counts, pass/fail).
- Never report a mocked test as a live integration test.

## 5. Phase 3 Planning Note (not implemented)

Groq's official documentation states that `openai/gpt-oss-20b` supports strict
JSON Schema Structured Outputs. The Phase 3 plan uses that capability, then
parses and validates the returned JSON locally. This capability has been verified
in the provider documentation; it has **not** been implemented or live-tested in
this phase because Phase 3 implementation is not authorised.

No new SDK or paid dependency is required. The existing `requests` transport can
send the `response_format` field.

## 6. Evaluated Alternatives (not configured)

These were considered during earlier research and are recorded for context. None
of them is active in the current implementation.

### 6.1 Google Gemini free tier — not adopted

- Free-tier availability and terms vary by region and model.
- Free-tier content may be used to improve Google products and may be
  human-reviewed.
- Not configured in StudyMate AI; no Gemini key or client exists.

### 6.2 OpenRouter free models — not adopted

- Free limits are tight and account-dependent.
- Would add another provider path and potential fallback complexity.
- Not configured.

### 6.3 Mistral — excluded

- API access requires prepaid credits or a paid plan; requests can fail with
  HTTP 402.
- Excluded because it requires payment to function via API.

### 6.4 Cerebras — excluded as mandatory

- Trial credits are time-limited and require a verified payment method.
- Not a permanent free tier; excluded.

## 7. Data-Handling Rules

- Never send secrets, credentials, or sensitive personal data to the provider.
- The UI shows a privacy note explaining that submitted content is processed by
  the configured free provider.
- Do not promise confidentiality on free tiers.
- Keep prompts limited to subject content.
- Do not log student topics or full model responses.

## 8. Key Management

- Local: `.env` (git-ignored and private).
- Cloud (future): Streamlit `st.secrets` (git-ignored `secrets.toml`).
- `.env.example` contains empty placeholders only.
- One key; rotate immediately if exposed.
- Tests must never use the real key.

## 9. Voice and Image Input (owner-approved, 2026-12-18)

The project owner explicitly asked for ChatGPT-style voice and image input in
the study workspace. Both additions stay at PKR 0.

### 9.1 Voice questions

- Recorder: Streamlit's built-in `st.audio_input` widget (browser microphone).
- Transcription: Groq Whisper, `whisper-large-v3-turbo` by default
  (`GROQ_WHISPER_MODEL`), on the same free-tier key as chat.
- Endpoint: `POST https://api.groq.com/openai/v1/audio/transcriptions`.
- The transcript is appended to the editable question box; the student still
  presses "Ask StudyMate AI", so existing validation and request caps apply.
- Audio is sent once for transcription and is never stored by the app.
- Uploads are capped locally (`STUDYMATE_VOICE_MAX_AUDIO_BYTES`, default 24 MB)
  below Groq's 25 MB free-tier limit.
- Read-aloud replies use the browser's built-in speech synthesis: no TTS
  service, no dependency, no cost, and the text never leaves the browser.

### 9.2 Images

- The configured chat model `openai/gpt-oss-20b` is text-only and does not
  accept image input, so images are converted to text **locally** with
  Tesseract OCR (`pytesseract` wrapper; engine binary via `packages.txt` on
  Streamlit Cloud or a local install).
- No image leaves the machine. Uploading only previews the image; when the
  student sends their next question (by voice or typing) the text is
  extracted and merged into it, and the attachment is cleared (one-shot).
- When the OCR stack is not installed, the upload stays silent and a single
  notice explains the situation after the question is sent. The rest of the
  app keeps working normally.

## 10. Sources

- Groq rate limits: https://console.groq.com/docs/rate-limits
- Groq structured outputs: https://console.groq.com/docs/structured-outputs
- Groq model page: https://console.groq.com/docs/model/openai/gpt-oss-20b
- Gemini pricing: https://ai.google.dev/gemini-api/docs/pricing
- Gemini rate limits: https://ai.google.dev/gemini-api/docs/rate-limits
- OpenRouter limits: https://openrouter.ai/docs/api-reference/limits
