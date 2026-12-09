# Phase 3 Implementation Specification — StudyMate AI

**Status:** FINAL specification (supersedes earlier Phase 3 design drafts; see addendum in `PHASE_3_PRE_IMPLEMENTATION_AUDIT.md`).  
**Phase:** 3 — Intelligent Topic Analysis Engine  
**Date:** 2026-12-07  
**Authority:** Final readiness gate outcome — `PHASE_3_FINAL_READINESS_AUDIT.md`.  
**Implementation status:** **NOT STARTED — BLOCKED pending explicit owner approval.**

---

## 1. Scope and Non-Goals

### 1.1 In scope (design only, to be implemented after owner approval)

1. Add a user-facing **Analyze topic** action that reuses the existing chat state,
   validation, error hierarchy, provider abstraction, and subject configuration.
2. Add an analysis orchestration service that produces a typed `TopicAnalysis`.
3. Add strict JSON Schema structured output via the existing Groq provider path.
4. Add strict JSON parsing and local validation of untrusted model output.
5. Add three-way relevance classification and ambiguity clarification behaviour.
6. Add proportional content rules and safe rendering.

### 1.2 Out of scope (Phase 3 must not implement)

- Research, citations, references, DOIs, URLs, papers, books.
- Full notes generation / flashcard / practice-question packages.
- Diagrams, visualisations, exports, auth, database, persistence, deployment, voice.
- New paid providers, fallbacks, or billing.

### 1.3 Design constraint

Phase 3 must be **additive**: conversational tutor behaviour stays unchanged; the
analysis is an explicit action, not an automatic pre-answer step.

---

## 2. Input Contract

| Aspect | Rule |
| --- | --- |
| Subject | Must be one of the six approved subjects (existing structural validation). |
| Topic | Non-empty string; max length configured for Phase 2 UI (`STUDYMATE_AI_MAX_INPUT_CHARS`, default 2000); structural validation only at input. |
| Prompt injection | Topic text is untrusted data; system instructions take precedence; no instruction hierarchy within user content. |
| Context | Analysis uses selected subject context only; no personal data. |

---

## 3. Typed Output Contract (`TopicAnalysis`)

### 3.1 Mandatory fields

- `schema_version`
- `subject`
- `original_topic` (set by the app from the student input; never from the model)
- `interpreted_topic`
- `scope_status` (`in_scope` | `ambiguous` | `out_of_scope`)
- `scope_notes`
- `topic_summary`
- `academic_scope`
- `learning_objectives` (required only when `in_scope`; ≥ 1 item; no arbitrary higher minimum)
- `core_concepts` (required only when `in_scope`; ≥ 1 item; no arbitrary higher minimum)
- `learning_sequence` (required only when `in_scope`; ≥ 1 ordered meaningful step)
- `academic_depth` (`foundational` | `intermediate` | `advanced` + rationale)
- `boundaries` (required only when `in_scope`; ≥ 1 exclusion; no padding)
- `assumptions` (may be empty)
- `ambiguity` (required when `scope_status == ambiguous`)

### 3.2 Conditional / optional fields

- `subtopics` (optional; may be empty)
- `prerequisites` (optional; may be empty when genuinely none apply)
- `relevant_examples` (optional; may be empty)
- `recommended_visualisations` (optional; may be empty)
- `technical_content` (optional object with `mathematical`, `algorithmic`,
  `programming` lists; each may be empty; include only when relevant)
- `exam_focus` (optional; may be empty when not meaningful)

### 3.3 Nested records (design)

- `CoreConcept(name, description, importance)`
- `Subtopic(title, description, learning_goal)`
- `Prerequisite(concept, why_needed)`
- `LearningStep(concept, rationale)` — array order = learning order
- `AcademicDepth(level, rationale, exam_focus)`
- `LearningExample(kind, description)`
- `TechnicalContent(mathematical, algorithmic, programming)`
- `Ambiguity(is_ambiguous, notes, alternative_interpretations)`

### 3.4 `to_dict` and validation rules

- `original_topic` is overwritten from student input; never trusted from model.
- Placeholders such as `"N/A"` rejected for required narrative fields.
- Duplicates (after case-folding + whitespace normalisation) rejected.
- All strings/lists bounded to protect token usage.
- Out-of-scope: no fabricated blueprint content required.

---

## 4. Three-Way Classification and Ambiguity Workflow

### 4.1 Statuses and rules

| Status | Meaning | Required behaviour |
| --- | --- | --- |
| `in_scope` | Defensible academic relationship. | Produce blueprint per proportionality rules. |
| `ambiguous` | Multiple interpretations / interdisciplinary / broad / insufficient specificity. | **No definitive blueprint.** Produce ambiguity record + clarification question; student clarifies; at most one follow-up analysis after clarification; no automatic loop. |
| `out_of_scope` | No reasonable academic relationship. | Safe user-input error path; no fabricated blueprint. |

### 4.2 Ambiguity state machine (design)

```
analysis: idle
   -> user clicks Analyze
   -> analysis: running
   -> provider returns structured result
   -> validation
   -> status = in_scope|ambiguous|out_of_scope
   -> ambiguous? -> state: needs_clarification (no blueprint rendered)
        -> student selects an interpretation (or provides narrowed direction)
        -> analysis: running (clarified_direction supplied)
        -> result
        -> if still ambiguous -> state: needs_clarification again (bounded; no loop beyond design bound)
        -> if in_scope -> blueprint -> analysis: complete
```

- No blueprint is rendered in the `needs_clarification` state.
- Clarification choices come from the model's bounded `ambiguity.alternative_interpretations`
  plus an open-text option; the student may pick one or type a narrower topic.
- The system must not present an uncertain interpretation as established fact.

---

## 5. Strict JSON Parsing and Validation Behaviour

1. Request strict JSON Schema structured output:
   `response_format = {"type": "json_schema", "json_schema": {"name": "...", "strict": true, "schema": {...}}}`
2. Non-streaming only (streaming unsupported with structured outputs on
   `openai/gpt-oss-20b` per Groq docs).
3. Check `finish_reason` before parsing; only `stop` is acceptable; `length` or other
   values → safe incomplete-analysis error.
4. Reject empty/whitespace content.
5. Content must be exactly one JSON object; arrays/scalars rejected.
6. **No** Markdown fence stripping, **no** prose stripping, **no** repair.
7. Reject `NaN` / `Infinity`.
8. Distinguish parse error vs validation error; never convert failure to success.
9. No automatic retry loop.
10. Best-effort fallback: not used if strict supported; strict path is the design.

---

## 6. Provider Integration Design (Phase 3)

- Reuse `AIProvider` protocol, `GroqProvider`, `AIService`, errors, settings.
- Additive changes only:
  - provider supports optional `response_format`, `max_completion_tokens`, and
    deterministic temperature controls with current defaults preserved.
  - service exposes `generate_structured` style path or parameterised generation.
  - settings gain `analysis_max_completion_tokens` (design default 2200) and
    analysis prompt/model selection.
- Groq parameters for analysis request (design):
  - `model: openai/gpt-oss-20b`
  - `response_format: {"type": "json_schema", "json_schema": {"name": "topic_analysis", "strict": true, "schema": <strict schema>}}`
  - `max_completion_tokens: 2200` (design)
  - non-streaming (`stream: false`)
- Live verification protocol (post-approval, maximum 2 live requests):
  - success criteria: HTTP 200, `finish_reason=stop`, `choices[0].message.content`
    parses via strict `json.loads`, top-level object, required fields present,
    additionalProperties not present, enum values valid, content passes local
    validation.
  - failure criteria: HTTP 400 with "Generated JSON does not match..." → record and
    stop (or adjust design before any retry logic).
  - safety: never print key, tokens, or raw response; print only safe metadata.

---

## 7. Prompt Strategy (design)

- System prompt: role, six-subject context, anti-hallucination, no research claims,
  uncertainty/clarification rules, JSON-only contract.
- User prompt: subject context + topic inside delimited data block.
- Generation settings: deterministic where supported; bounded tokens; no retry.

---

## 8. Error Model (design additions)

- `TopicInputError`
- `TopicOutOfScopeError`
- `TopicAnalysisParseError`
- `TopicAnalysisValidationError`
- `TopicAnalysisIncompleteError`
- Existing errors reused for provider failures.

Rules: no raw output; no stack traces; safe user messages; no fabricated success.

---

## 9. Security Boundaries (design)

- System/user separation; strict schema; bounded sizes; types/length validation;
- safe rendering of every model string (`esc()`); no model HTML.
- No automatic URL opening; no secrets in prompts/logs/errors/browser content.
- Safe error messages; no raw provider payload exposure.

---

## 10. UI Integration Design (design)

- Secondary **Analyze topic** action; helper caption differentiating Ask vs Analyze.
- Reuse subject selector + topic input; same validation.
- Render blueprint / clarification card below workspace, before Subjects.
- **Clear analysis** action; clear on subject change; keep on Reset chat.
- Disclaimer: AI-generated planning aid, not verified research/citations.
- Additive CSS only; no redesign.

---

## 11. Test Strategy Summary (summary; full matrix in separate doc)

- Unit: models, schema, prompts, parser, validation, errors, ambiguity state.
- Integration: service + fake provider; provider options forwarded; AIService
  compatibility (chat path unchanged).
- UI: AppTest fake service; analyze/clarify/clear; safe errors; escaping.
- Security: hermetic; no live key; no network; key rendering; injection text.
- Live: post-approval structured probe.
- Regression: existing 87 tests remain green.

---

## 12. Acceptance Criteria for Phase 3 Implementation

1. Typed, validated blueprint for all six subjects and unseen topics.
2. Strict JSON Schema via Groq strict mode on `openai/gpt-oss-20b`.
3. Original topic and subject preserved/validated.
4. `in_scope | ambiguous | out_of_scope` handled distinctly; ambiguous → clarification.
5. Malformed/truncated/empty/duplicate/meaningless output rejected safely.
6. Depth proportional; optional lists may be empty; no arbitrary minimums.
7. UI preserves approved design; analyze/clarify/clear/subject-change works.
8. Desktop/mobile checks pass; no console errors/overflow.
9. Existing 87 tests green; new Phase 3 tests green.
10. One small live structured-output request succeeds with strict criteria.
11. Docs updated honestly; no Phase 4+ features; no commit/push/deploy.
12. Zero cost maintained; no paid fallback.

---

## 13. Failure Handling and Rollback

- Fail closed; no retry loop; no repair.
- Additive implementation enables rollback by removal (no chat behaviour change).
- Local safeguards: max tokens, request caps, timeouts.

---

## 14. Zero-Cost and Constraint Confirmation

- No new dependencies (JSON handling via stdlib `json`; no Pydantic reliance).
- Groq Free only; `openai/gpt-oss-20b`; no fallback; PKR 0.

---

## 15. Final Recommendation

The Phase 3 implementation specification is **complete and internally consistent** as
of 2026-12-07, pending:
- explicit owner approval, and
- execution of the live structured-output verification gate after approval.

Proceed only with owner approval.
