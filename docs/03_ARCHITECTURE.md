# 03 — Architecture

**Status:** Phase 2 implemented; Phase 3 design only (not implemented)  
**Last updated:** 2026-12-07

## 1. Overview

StudyMate AI is a single-page Streamlit application with a layered internal
design. Phase 0 built the foundation, Phase 1 built the application skeleton and
structural validation, and Phase 2 added the conversational AI tutor. Phase 3
(Intelligent Topic Analysis Engine) is planned but has **not** been implemented.

The only configured AI provider is **Groq Cloud Free plan** using the model
`openai/gpt-oss-20b`. There is no automatic fallback and no paid provider.

## 2. Current Layers (implemented)

```
┌──────────────────────────────────────────────────────────┐
│                     Streamlit UI                          │
│  Header/hero · Subject picker · Chat · Validation · Cards │
│  src/studymate/ui/layout.py, components.py, content.py    │
└───────────────────────────┬──────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────┐
│             State, validation, and services               │
│  session.py · scope_guard.py · AIService · prompts.py     │
└───────────────────────────┬──────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────┐
│                  Provider abstraction                     │
│  AIProvider protocol → get_ai_provider() → GroqProvider   │
│  No paid fallback; no silent provider switching           │
└───────────────────────────┬──────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────┐
│              Configuration and secrets                    │
│  config/subjects.json · settings.py · .env / st.secrets   │
└──────────────────────────────────────────────────────────┘
```

### 2.1 Presentation (`src/studymate/ui/`)

- `layout.py` renders the approved single-page design and the Phase 2 chat
  workspace.
- Chat messages are rendered as escaped HTML bubbles; model output is never
  treated as trusted HTML.
- Provider status, privacy note, validation errors, loading state, and reset are
  shown in the workspace.
- The approved prototype under `prototype/` remains the visual reference and is
  not modified.

### 2.2 State and validation (`src/studymate/state/`, `src/studymate/validation/`)

- `session.py` owns subject/topic/messages/status/request-count state across
  Streamlit reruns. Changing subject clears the previous subject's conversation.
- `scope_guard.py` performs **structural** validation only: approved subject,
  non-empty topic, and a bounded length. It deliberately does not classify
  semantic subject relevance; there is no topic whitelist.

### 2.3 AI layer (`src/studymate/ai/`)

- `base.py` defines `ChatMessage`, `ProviderResponse`, and the `AIProvider`
  protocol.
- `providers/groq_provider.py` calls Groq's OpenAI-compatible chat-completions
  endpoint over HTTPS with `requests`.
- `provider_factory.py` selects Groq only. An unknown provider or missing key
  raises a safe configuration error. There is no automatic fallback.
- `service.py` builds the subject-aware system prompt, trims history/context,
  calls the provider, rejects empty text, and normalises unexpected failures.
- `errors.py` maps provider failures to safe user-facing messages.
- `prompts.py` builds the conversational tutoring system prompt.

### 2.4 Configuration (`src/studymate/config/`)

- `subjects.json` is the authoritative six-subject source.
- `subjects.py` validates schema, uniqueness, order, and exact approved names.
- `settings.py` loads AI settings and resolves secrets from environment, local
  `.env`, or Streamlit secrets. The key is never logged.
- `python-dotenv` is an optional import; if unavailable, environment/secrets
  lookup still works.

## 3. Actual Package Layout

```
src/studymate/
├── __init__.py
├── ai/
│   ├── base.py
│   ├── errors.py
│   ├── prompts.py
│   ├── provider_factory.py
│   ├── service.py
│   └── providers/
│       └── groq_provider.py
├── config/
│   ├── settings.py
│   └── subjects.py
├── state/session.py
├── ui/
│   ├── components.py
│   ├── content.py
│   └── layout.py
├── utils/
│   ├── errors.py
│   └── paths.py
└── validation/scope_guard.py
```

## 4. Current Request Flow (Phase 2)

1. The student selects one of the six subjects and enters a question.
2. The Ask callback structurally validates the subject/topic before widget state
   is rewritten.
3. The user message is appended and the provider call is queued.
4. `AIService` builds the system prompt for the selected subject, trims history
   and context, and calls the configured provider.
5. The provider response is normalized into `ProviderResponse`.
6. The assistant text is escaped and rendered in the chat workspace.
7. Follow-up questions reuse the same subject context; changing subject or using
   Reset clears the conversation.

## 5. Phase 3 Planned Architecture (not implemented)

Phase 3 will add a sibling analysis service rather than change the conversational
tutor's behavior. Analysis will be an explicit user action, not an automatic
call before every chat answer.

```
Streamlit UI
  ├── existing chat flow (unchanged)
  └── planned "Analyze topic" flow
          ↓
  analysis session-state helpers
          ↓
  TopicAnalysisService
      ├── existing scope guard (structural input)
      ├── analysis prompts (subject-aware)
      ├── existing AI provider (Groq, strict JSON Schema)
      ├── strict JSON parser
      └── local validation of untrusted output
          ↓
  typed TopicAnalysis blueprint
          ↓
  escaped HTML rendering in the approved UI
```

Design rules:

- Reuse the existing Groq integration, settings, error hierarchy, and subject
  configuration.
- Keep the conversational behavior unchanged.
- Preserve the student's original topic.
- Support all six subjects and previously unseen topics.
- Use strict JSON Schema structured output, then parse and validate locally.
- Reject malformed, truncated, empty, duplicate, or meaningless output with a
  safe error; never silently repair it into a successful analysis.
- Make analysis depth proportional to the topic; do not force fixed minimum
  counts.
- Control token usage; no automatic retry loop and no paid fallback.
- Do not implement research, citations, full notes, diagrams, exports, auth,
  database, persistence, or deployment.

The detailed model, field rules, parsing strategy, classification strategy, and
test matrix are recorded in `docs/PHASE_3_PRE_IMPLEMENTATION_AUDIT.md`.

## 6. Failure Strategy (current and planned)

Current Phase 2:

- Missing/invalid key → safe configuration error; no provider call.
- 401/403 → safe authentication error.
- 429/quota → safe rate-limit message; no paid fallback.
- Timeout/network → safe network error.
- 5xx/provider outage → safe unavailable message.
- Empty/invalid provider response → safe response error.
- Unexpected internal failure → generic safe message; no stack trace or secret.

Planned Phase 3 additions:

- Malformed/non-JSON model output → parse error.
- Valid JSON that fails schema/type/enum/content checks → validation error.
- `finish_reason=length` or non-stop completion → incomplete-analysis error.
- Out-of-scope topic → specific, understandable user-input error.
- Ambiguous topic → do **not** produce a definitive blueprint; require student
  clarification (explicit interpretations + clarification question); no automatic
  loop; only proceed with a definitive blueprint after clarification. See
  `docs/PHASE_3_IMPLEMENTATION_SPEC.md` and the acceptance matrix.

## 7. Boundaries

- Phase 2 is complete and approved; preserve its behavior.
- Phase 3 is not implemented. No analysis module, parser, prompt, model, or UI
  exists yet.
- Phase 4+ remains blocked.
- The project is zero-cost and uses one free provider only.
