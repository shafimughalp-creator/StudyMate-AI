# Phase 7 Stage 0 Diagnostic Report — StudyMate AI Response Quality and Rendering

**Stage:** Phase 7 Stage 0 — read-only diagnostic investigation  
**Date:** 2026-12-09  
**Project:** `D:\AI CHATBOT PROJECT/StudyMate_AI`  
**Baseline application:** `http://localhost:8512` (left running from Phase 6 on Data Structures / AVL)  
**Phase status at Stage 0 time:** Phase 6 was implemented and browser-accepted but pending owner approval; Phase 7 Stage 1 had not started. This report does **not** declare owner approval.

> **Status update (2026-12-09, after this diagnostic):** the owner personally inspected and
> approved/closed Phase 6, then explicitly opened Phase 7 Stage 1 (Ask rendering correction).
> Stage 1 implementation and acceptance are recorded in
> `docs/PHASE_7_STAGE_1_FINAL_REPORT.md`. The findings below remain the Stage 0 evidence
> snapshot and are not rewritten.

---

## 1. Purpose and boundaries

This report diagnoses the reported weakness of **Ask StudyMate AI** chat answers without changing the implementation.

User-reported symptoms under investigation:

- visible raw Markdown markers such as `###`, `**`, pipes `|`, and repeated backslashes;
- broken math/code spacing or literal Markdown tables/code fences;
- weak structure and poor follow-up teaching behaviour;
- Analyze Topic output appearing cleaner than Ask output.

### Stage 0 constraints honoured

- **Read-only code investigation:** no source, test, CSS, config, prompt, settings, or requirements files were edited.
- **This report is the only new file created** during Stage 0. The target path was confirmed absent before writing.
- **No live Groq / AI API request** was made. No new API quota was consumed.
- **No `.env` access:** file contents, keys, secrets, and Streamlit secrets were not read or printed.
- **No Git operations, deployment, publishing, installation, or new dependencies.**
- **No tests were run in Stage 0.** The `724 passed, 0 failed` figure below is the preserved Phase 6 baseline, not a new Stage 0 run.
- **No Stage 1 implementation** was started.

### Evidence status

The raw-Markdown/formatting symptoms are **user-reported**, not independently reproduced in Stage 0 because reproducing a live answer would require a live Groq request. The conclusion about the rendering mechanism is nevertheless **high confidence** because the full static path from model text to DOM is visible in the code and contains no Markdown/code/math renderer.

---

## 2. Executive conclusion

The Ask StudyMate AI answer path is a **plain escaped-text pipeline**, not a Markdown-aware rendering pipeline. The provider’s raw text is preserved almost verbatim (`strip()` only), escaped with `html.escape`, injected into a `<div class="chat-bubble">` via `st.html`, and displayed with CSS `white-space: pre-wrap`. Therefore any Markdown headings, emphasis markers, table pipes, code fences, LaTeX escapes, or backslashes emitted by the model remain visible as literal characters. This is the primary root cause of the reported `###`, `**`, `|`, repeated-backslash, math, and code-spacing symptoms.

The same path is also **pedagogically generic**: the chat system prompt asks for clear, structured answers and follow-up context, but it contains no answer-schema contract, no adaptive teaching loop, no learner model, no check-for-understanding step, no misconception handling rule, and no connection to the structured analysis/research/notes artifacts. Context memory is a bounded recent-message buffer only; it is not a topic summary or learner profile.

Analyze Topic appears cleaner for an architectural reason: it uses strict JSON structured output, strict parsing/validation, and semantic field-by-field DOM rendering. Notes and Visual Learning are similarly structured or deterministic. The problem is therefore concentrated in the **Ask chat output contract and rendering design**, with secondary context/teaching and test-coverage gaps. It is **not** evidenced as a Groq transport corruption, secret leak, escaping/XSS defect, or failure of the structured Phase 3–6 pipeline.

---

## 3. Full Ask StudyMate AI pipeline trace

### 3.1 Input → validation → session state

| Step | Evidence | Observed behaviour |
|---|---|---|
| Subject selection | `src/studymate/ui/layout.py:139-147` | `st.selectbox` writes to `sm_subject`; selected subject name/description are escaped into the HTML. |
| Question input | `src/studymate/ui/layout.py:172-180` | `st.text_area` writes to `sm_topic`; placeholder explicitly invites a follow-up. |
| Ask callback | `src/studymate/ui/layout.py:53-65` | `_on_ask()` calls `submit_question(...)` with `max_input_chars` and `app_request_limit`, then sets `sm_pending_subject` and `STATUS_THINKING`. |
| Request validation | `src/studymate/state/session.py:142-183` | `submit_question()` enforces the local request cap, validates subject/topic via `validate_study_request`, appends a normalized `user` message, clears `sm_topic`, clears error, and increments `sm_request_count`. |
| Subject switch reset | `src/studymate/state/session.py:77-95` | Changing subject clears chat messages, topic, pending subject, error, status, request count, and Phase 3–5 artifacts. This prevents cross-subject context mixing by design. |
| Reset chat | `src/studymate/state/session.py:118-126` | Clears conversation/topic/error but keeps selected subject. |

### 3.2 Session history → prompt construction

| Step | Evidence | Observed behaviour |
|---|---|---|
| History passed to service | `src/studymate/ui/layout.py:205-217` | After pending state is popped, `AIService.generate_reply(subject=pending_subject, history=st.session_state.get(MESSAGES_KEY, []))` is called. The just-submitted user message is already in history. |
| Message assembly | `src/studymate/ai/service.py:66-83` | Builds `[system prompt] + user/assistant turns`. Only roles in `{"user", "assistant"}` with non-empty stripped content are included. |
| History trimming | `src/studymate/ai/service.py:21-48` | Preserves the first system message, keeps the most recent `max_history_messages` turns (default `12`), then removes oldest turns until the rough character budget is satisfied (default `18000`). No summarization or fact extraction occurs. |
| Context-size guard | `src/studymate/ai/service.py:94-97` | If total characters still exceed `max_context_chars`, raises `AIRequestTooLargeError`. |
| Chat system prompt | `src/studymate/ai/prompts.py:19-49` | Contains selected subject name/description and generic responsibilities/rules. It says “structured and student-friendly” but gives no concrete output format, no teaching sequence, no adaptive diagnostic rules, and no plain-text-only or Markdown-only contract. |

### 3.3 AI service → Groq provider → raw response

| Step | Evidence | Observed behaviour |
|---|---|---|
| Provider selection | `src/studymate/ai/provider_factory.py` | Only `groq` is supported; no paid fallback or silent provider switching. |
| Configuration gate | `src/studymate/ui/layout.py:206-208` | If `settings.has_groq_key` is false, shows the safe configuration error and never calls the provider. |
| Request payload | `src/studymate/ai/providers/groq_provider.py:65-85` | Sends model, messages, `temperature=0.3` for chat, `max_completion_tokens` (default `1024`), `stream=False`, over HTTPS. No `response_format` for chat. |
| Error mapping | `src/studymate/ai/providers/groq_provider.py:101-134` | Maps auth/rate-limit/context/network/server failures to safe user-facing AI errors. Provider error text is truncated/redacted. |
| Response parsing | `src/studymate/ai/providers/groq_provider.py:136-161` | Extracts `choices[0].message.content`, requires a string with non-whitespace text, and returns `text=content.strip()`. No other transformation. |
| Service validation | `src/studymate/ai/service.py:115-120` | Rejects empty text with a safe user message; otherwise returns the response unchanged. No Markdown sanitization, Markdown parsing, math conversion, code-fence handling, or citation verification. |

### 3.4 Raw response → sanitization → rendering

| Step | Evidence | Observed behaviour |
|---|---|---|
| Assistant storage | `src/studymate/state/session.py:186-189` | `set_assistant_response()` stores the raw response text as an `assistant` message and resets status/error. |
| Message rendering | `src/studymate/ui/layout.py:149-170` | Iterates all messages; for assistant messages, calls `content = esc(msg.get("content", ""))` and injects `<div class="chat-bubble">{content}</div>` with `st.html`. |
| Escape helper | `src/studymate/ui/components.py:11-12` | `esc()` is `html.escape(str(value))`. It escapes HTML-significant characters; it does **not** interpret or remove Markdown, backslashes, pipes, code fences, or LaTeX markers. |
| Chat CSS | `assets/styles/main.css:1380-1401` | `.chat-bubble` uses `white-space: pre-wrap` and `word-wrap: break-word`. Newlines are preserved; Markdown is not rendered. |

**Critical distinction:** escaping protects the DOM from executable injected markup, but it also guarantees that Markdown syntax is displayed literally. There is no safe-Markdown renderer, no KaTeX/MathJax step, and no code-block reconstruction in the Ask chat path.

---

## 4. Comparison with Analyze Topic and the structured pipelines

| Dimension | Ask StudyMate AI | Analyze Topic | Study Notes | Visual Learning |
|---|---|---|---|---|
| Output contract | Free-form chat text; system prompt only says “structured” | Strict JSON Schema (`src/studymate/analysis/schema.py`) with `response_format` and `additionalProperties: false` | Strict JSON per section/synthesis with bounded corrective attempts | Deterministic blueprint-derived specs/experiences; no free-form model answer rendered directly |
| Parsing | None beyond non-empty text and `.strip()` | Strict JSON parser rejects fences/prose (`src/studymate/analysis/parser.py`) | Strict parse/validation with `NotesValidationError` | Local validation against blueprint and renderer rules |
| Validation | None for answer structure/quality | Local schema/scope/field validation; one bounded corrective attempt for schema/parse/validation failures | Extensive structural, attribution, FAQ/viva, diagram, and budget checks (`src/studymate/notes/validation.py`) | Node/label/edge/caption/alt validation; unsupported topics use honest fallback |
| Rendering | Escaped raw text in `.chat-bubble` | Structured fields → semantic `<div>/<h4>/<ul>/<li>` HTML in `analysis_section._blueprint_html()` | Structured fields → semantic notes HTML, `<pre>` code, links, FAQ/viva blocks, citations | Graphviz or self-contained scene player; all model-derived text escaped |
| Untrusted-data delimiting | Chat turns sent as raw user/assistant message content | `<student_topic>` / `<clarification>` blocks with closing-tag neutralization | `<student_topic>`, `<blueprint_data>`, `<research_digest>` blocks with neutralization | Not prompt-driven; deterministic local generation |
| Clarification/adaptation | No clarification or assessment loop | Ambiguous topics trigger bounded clarification UI | Not applicable; generated after research | Not applicable |
| Visual result | Raw text may contain literal Markdown/math/code markers | Cleaner because model returns JSON fields, not Markdown | Cleaner because fields are mapped to DOM/CSS | Visual/step-based by construction |

This comparison explains the user observation: Analyze Topic is not using the same free-form rendering path, so its output is naturally cleaner and more predictable.

---

## 5. Findings and root-cause classification

Severity describes user/product impact if Stage 1 addresses the area. Confidence describes confidence in the Stage 0 diagnosis from static evidence.

### P7-S0-01 — Chat renderer is plain escaped text, so raw Markdown/math/code markers are visible

- **Severity:** High
- **Confidence:** High
- **Category:** UI/renderer design mismatch; prompt/output-contract ambiguity
- **Evidence:** `layout.py:149-170`, `components.py:11-12`, `main.css:1391-1399`, `prompts.py:40-49`, `groq_provider.py:154-155`, `service.py:115-120`
- **Root cause:** The model is allowed to emit free-form Markdown-like prose, but the UI deliberately renders all text as escaped plain text. `html.escape()` does not transform `###`, `**`, `|`, backslashes, or code fences; `white-space: pre-wrap` preserves them visually. The prompt does not instruct the model to avoid such syntax or to produce a renderer-compatible format.
- **Not supported by evidence:** Groq transport corruption, double escaping by application code, CSS hiding real headings, or a sanitizer removing intended formatting.
- **Acceptance criteria for any future Stage 1:**
  1. A canned assistant response containing headings, emphasis, lists, a table, a code block, and math delimiters renders as intentional structure, not literal markers, **or** the prompt reliably prevents those markers and the UI remains plain text by explicit product decision.
  2. All model text remains escaped/sanitized; no `<script>`, event handler, unsafe URL, or arbitrary HTML can execute.
  3. Code and math spacing are stable at the actual supported viewport.
  4. Regression tests cover raw markers, HTML/script injection, and DOM output.

### P7-S0-02 — No adaptive teaching contract in the Ask system prompt

- **Severity:** Medium
- **Confidence:** High
- **Category:** Prompt/product-specification gap
- **Evidence:** `src/studymate/ai/prompts.py:19-49`
- **Root cause:** The prompt lists generic responsibilities (“clear”, “structured”, “examples”, “follow-up context”) but never defines an instructional sequence, learner-level inference, prerequisite check, misconception handling, check-for-understanding question, or adaptation rule. There is no measurable answer rubric for the model to follow.
- **Observed consequence:** The model can produce a technically valid but pedagogically thin answer. Weak follow-up teaching is consistent with this missing contract; it is not evidenced as a provider defect.
- **Acceptance criteria for any future Stage 1:**
  1. The chat prompt has an explicit, testable teaching contract appropriate to a university tutor.
  2. Deterministic prompt tests assert that follow-ups require prior-answer awareness and an adaptive next step.
  3. A bounded live/manual acceptance can evaluate at least one multi-turn teaching scenario without inventing citations or claiming verified research.

### P7-S0-03 — Context retention is a recent-message buffer, not topic memory

- **Severity:** Medium
- **Confidence:** High
- **Category:** Context/architecture limitation
- **Evidence:** `service.py:21-48`, `service.py:79-83`, `session.py:77-95`, `config/settings.py:78-81`
- **Root cause:** The service preserves the system prompt and most recent history only (default `12` messages / `18000` characters). There is no rolling topic summary, no extracted learner goal, no misconception memory, and no artifact-level memory. Subject switch intentionally clears all context.
- **Observed consequence:** Long conversations can lose the original question or constraints. Follow-ups may become generic once older turns are trimmed. Cross-subject leakage is prevented, but continuity within a subject is limited to recent turns.
- **Acceptance criteria for any future Stage 1:**
  1. Older-but-relevant topic facts survive beyond the raw history window or the limitation is explicitly accepted and documented.
  2. Subject switching still clears cross-subject context and Phase 3–5 artifacts.
  3. Bounded memory has a documented size/privacy policy and cannot grow without limit in session state.

### P7-S0-04 — Ask does not consume the structured Analyze/Research/Notes/Visual artifacts

- **Severity:** Medium
- **Confidence:** High
- **Category:** Workflow-integration boundary (intentional current design)
- **Evidence:** `layout.py:211-215` passes only subject + chat history; `prompts.py:19-49` includes only subject name/description; `analysis_section.py`, `research_section.py`, `notes_section.py`, and `visual_section.py` store separate session artifacts.
- **Root cause:** Ask was deliberately kept additive and separate from Analyze Topic. It cannot currently ground an answer in a validated blueprint, research findings, note section, citation mapping, or generated visual. The system prompt also forbids invented/fabricated citations and claims.
- **Observed consequence:** Ask can look less “academic” than Notes even when a blueprint exists, because it has no access to that evidence. This is a product boundary decision rather than a proven bug.
- **Acceptance criteria for any future Stage 1:**
  1. If owner-approved, only compatible, current, validated artifacts may enter the chat prompt.
  2. Stale or mismatched subject/topic artifacts must be excluded with the same freshness discipline used by `visuals_are_current()`.
  3. If no verified evidence is available, the answer must not imply research/citation verification.
  4. API-call counts and zero-cost constraints remain documented; no automatic doubling of requests.

### P7-S0-05 — Chat input/history lacks the explicit untrusted-data delimiters used by structured workflows

- **Severity:** Medium
- **Confidence:** Medium
- **Category:** Prompt-injection/data-boundary hardening gap
- **Evidence:** `prompts.py:91-108` and `notes/prompts.py:18-20` show delimited/neutralized untrusted blocks for analysis and notes; `service.py:66-83` sends chat turns as plain `role`/`content` messages.
- **Root cause:** The chat prompt relies on role separation and general rules rather than explicit data delimiters or closing-tag neutralization. No adversarial chat-history test was found.
- **Important limitation:** No prompt injection was successfully demonstrated in Stage 0, and no live request was made. HTML output is escaped, so this is a prompt-boundary/test gap, not evidence of stored XSS or credential exposure.
- **Acceptance criteria for any future Stage 1:**
  1. Adversarial user/history text cannot change the system role or override safety/scope rules.
  2. Tests cover injected closing tags, “ignore previous instructions”, fake system/assistant turns, and secret-extraction attempts using fake values only.
  3. Rendered HTML remains escaped and inert.

### P7-S0-06 — Failed provider attempts still consume the local request count

- **Severity:** Low
- **Confidence:** High
- **Category:** Reliability/accounting detail
- **Evidence:** `session.py:156-183` increments `sm_request_count` on valid submit before the provider call; `layout.py:218-226` leaves the user message in history and sets a safe error on failure.
- **Root cause:** Request counting is tied to validated submission rather than successful completion.
- **Observed consequence:** Repeated configuration/network/rate-limit failures can exhaust the local 40-request safeguard even though no successful answer was produced.
- **Acceptance criteria for any future Stage 1:** Decide and document whether the cap counts attempts or successful answers; test the chosen policy without live calls.

### P7-S0-07 — Existing tests do not cover Ask answer rendering quality or formatting

- **Severity:** Medium
- **Confidence:** High
- **Category:** Test-coverage gap
- **Evidence:** `tests/test_phase2_ai_service.py` uses a one-sentence fake answer and checks message assembly/trim; `tests/test_phase2_workflows.py` uses `Mock answer about {subject}.` and checks state/history/errors/key non-render; `tests/test_phase2_provider.py` checks HTTP parsing/error mapping; no test named in `tests/` asserts chat Markdown/math/code DOM rendering or adaptive teaching content.
- **Root cause:** Phase 2 acceptance focused on wiring, context passing, reset, subject isolation, and safe errors. Later phases added strong tests for structured JSON, notes security, citations, and visuals, but the free-form chat renderer was not revisited.
- **Acceptance criteria for any future Stage 1:**
  1. Add hermetic rendering/prompt tests using canned model outputs; no live API and no real key.
  2. Add a golden-DOM or equivalent assertion for the chosen formatting policy.
  3. Add injection/XSS regression tests for assistant content.
  4. Preserve the network-blocked and credential-isolated `tests/conftest.py` guarantees.

---

## 6. Focused audits

### 6.1 Adaptive teaching and academic quality

**Verdict:** Weak contract in Ask; comparatively strong structure elsewhere.

- Ask prompt rules are generic and non-measurable (`prompts.py:29-49`).
- No learner-level inference, prerequisite diagnostic, misconception check, Socratic step, exam-focus adaptation, or end-of-answer comprehension check exists in the chat path.
- Notes have a content policy, section planning, technical example/formula checks, and honest verification statuses (`notes/validation.py:377-398`).
- External factual truth is not automatically verified in Notes either; the validation docstring explicitly says it proves structural integrity and attribution links, not factual correctness (`notes/validation.py:1-6`). This should remain clearly disclosed if chat is later grounded in notes.

### 6.2 Context and memory

**Verdict:** Session-only, bounded, subject-isolated; no semantic memory.

- Within a subject, raw prior turns are passed until trimming limits apply.
- Subject switch clears messages, topic, request count, analysis, research, and notes (`session.py:77-95`).
- Reset chat clears conversation but preserves selected subject and separate Phase 3–5 artifacts (`session.py:118-126`).
- No database, account, or persistent cross-session memory exists.

### 6.3 Notes, FAQ, viva, and citations

**Verdict:** Strong structural controls; not integrated into Ask.

- Exactly 7 FAQs and 10 viva questions are enforced, with unique questions and exactly two-sentence FAQ answers (`notes/validation.py:180-205`, `notes/validation.py:346-364`).
- Reference IDs, citation numbering, verbatim quotations, and internal-ID leakage are validated (`notes/validation.py:262-344`).
- Rendering maps citation numbers to numbered references and only emits links for `http://`/`https://` URLs (`notes_section.py:43-161`).
- Tests cover citation correctness, internal-ID removal, escaping, and non-HTTP link suppression (`tests/test_notes_citations.py`, `tests/test_notes_security.py`).
- These controls do **not** apply to Ask chat answers because Ask has no citation schema.

### 6.4 Visuals

**Verdict:** Deterministic and validated; unaffected by the chat rendering defect.

- Visual Learning runs from the Phase 3 blueprint, validates specs, and supports subject engines plus Graphviz fallback (`visualization/service.py`, `ui/visual_section.py`).
- Unsupported specialized topics produce honest fallback text rather than unrelated animations; Phase 6 browser evidence confirms this (`artifacts/phase6/final_acceptance/results.json:114-140`).
- Phase 6 final acceptance: 8/8 visual scenarios PASS, 0 console errors, 0 horizontal overflow.
- Visual limitations are blueprint-grounded, not external fact verification; this is documented in `docs/PHASE_6_REPORT.md`.

### 6.5 Security and reliability

**Verdict:** Escaping/secret handling are sound; prompt-boundary and failed-attempt accounting are secondary gaps.

- All model/user text in chat, analysis, notes, and research UI helpers is escaped before HTML injection; `esc()` uses `html.escape`.
- Provider headers never log the key; error text is redacted/truncated (`groq_provider.py:48-53`, `groq_provider.py:120-134`).
- `utils/errors.py` redacts credential-like tokens and bearer tokens.
- `tests/conftest.py` hides the real Groq key from tests and blocks outbound network access; `tests/test_live_guard.py` proves dry-run live scripts do not call the network.
- Existing workflow tests prove the configured fake key is not rendered (`test_phase2_workflows.py:271-285`).
- No Stage 0 evidence of secret exposure, unsafe raw HTML in chat, or provider switching to a paid service.
- Chat prompt-injection robustness is less explicit than analysis/notes and untested; see P7-S0-05.

### 6.6 Test coverage and baseline

- Preserved baseline from Phase 6: **724 passed, 0 failed in 28.48s** (`artifacts/phase6/final_acceptance/test_run.txt`, command `python -m pytest -q` with `PYTHONPATH=src;tests`).
- This number was not re-run in Stage 0.
- Coverage exists for AI service assembly/trim, provider HTTP/error mapping, workflow state, subject switching/reset, error safety, analysis structured output, notes security/citations/FAQ/viva, research escaping, and visuals.
- Coverage gaps: Ask formatting/Markdown/math/code rendering, adaptive teaching quality, prompt-injection in chat, and failed-attempt request accounting.

---

## 7. Explicit non-causes ruled out by available evidence

1. **Not a Groq SDK/HTTP parsing corruption:** `GroqProvider._parse_response()` only strips the content string; mocked provider tests verify parsing and error mapping.
2. **Not caused by `html.escape()` adding backslashes or pipes:** `esc()` only escapes HTML-significant characters. Literal Markdown/LaTeX markers pass through unchanged.
3. **Not a CSS layout overflow issue:** Phase 6 browser evidence reports 0 page and 0 iframe horizontal overflow; the formatting complaint is about literal text syntax, not measured overflow.
4. **Not a Phase 3/5/6 structured-pipeline defect:** those pipelines have strict schemas, validation, escaping, and tests; Ask does not use them.
5. **Not caused by an owner-approved Phase 7 decision:** at Stage 0 time the phase gates showed Phase 6 pending owner review/approval and Phase 7+ blocked. This was later superseded by the owner closing Phase 6 and opening Stage 1.
6. **Not caused by Stage 0 activity:** no implementation, config, prompt, CSS, test, or live API change was made.

---

## 8. Evidence index

### Source

- `src/studymate/ui/layout.py` — Ask UI, message rendering, provider call.
- `src/studymate/state/session.py` — conversation state, trim/reset/subject-switch policy.
- `src/studymate/ai/service.py` — message construction/history trimming/response guard.
- `src/studymate/ai/prompts.py` — chat and analysis system prompts, untrusted blocks.
- `src/studymate/ai/providers/groq_provider.py` — payload, HTTP, error mapping, response parsing.
- `src/studymate/ai/base.py`, `src/studymate/ai/provider_factory.py`, `src/studymate/ai/errors.py` — provider contract/factory/safe errors.
- `src/studymate/config/settings.py` — limits, model/timeouts/token defaults.
- `src/studymate/ui/components.py` — `esc()` helper.
- `assets/styles/main.css` — `.chat-bubble` and structured-card styling.
- `src/studymate/ui/analysis_section.py`, `src/studymate/ui/notes_section.py`, `src/studymate/ui/visual_section.py` — comparison rendering paths.
- `src/studymate/notes/validation.py`, `src/studymate/notes/prompts.py` — FAQ/viva/citation/prompt controls.
- `src/studymate/visualization/service.py` — deterministic visual orchestration/fallback.
- `src/studymate/utils/errors.py` — credential redaction.

### Tests and docs

- `tests/test_phase2_ai_service.py`, `tests/test_phase2_provider.py`, `tests/test_phase2_workflows.py`, `tests/test_phase2_settings.py`.
- `tests/conftest.py`, `tests/test_live_guard.py`.
- `tests/test_phase3_ui.py`, `tests/test_phase3_parser.py`, `tests/test_phase3_prompts_security.py`.
- `tests/test_notes_citations.py`, `tests/test_notes_security.py`, `tests/test_notes_validation.py`.
- `artifacts/phase6/final_acceptance/results.json`, `browser_console.txt`, `test_run.txt`, screenshots `01-08*.jpeg`.
- `docs/PHASE_2_REPORT.md`, `docs/PHASE_3_ARCHITECTURE/03_ARCHITECTURE.md` context (via `docs/03_ARCHITECTURE.md`), `docs/PHASE_6_REPORT.md`, `docs/PHASE_GATES.md`.

---

## 9. Recommended next decision gate (not performed)

Stage 0 stops here. If the owner chooses to open Stage 1, the first decision should be a product contract, not an immediate code change:

1. **Rendering policy:** safe Markdown rendering, or deliberately plain-text answers with a strict plain-text output contract?
2. **Teaching contract:** what minimum answer structure and follow-up adaptation are required?
3. **Context policy:** recent-window only, bounded topic summary, or owner-approved use of validated Phase 3–5 artifacts?
4. **Evidence/citation policy:** must Ask cite only verified research, or must it explicitly say that no verification was performed?
5. **Security test bar:** require adversarial chat-history and rendered-HTML regression tests before release.
6. **Zero-cost preservation:** no paid provider, no new paid dependency, no silent fallback, no `.env`/secret exposure, and no voice/audio work.

No requirement, settings value, prompt, CSS, test, or source file should be changed until the owner approves the Stage 1 plan.

> **Post-Stage-0 update (2026-12-09):** the owner opened Stage 1 by explicit instruction with a
> bounded rendering-correction scope. That scope excluded teaching-prompt/adaptive-memory work;
> see `docs/PHASE_7_STAGE_1_FINAL_REPORT.md`.

---

## 10. Final Stage 0 statement

- **Investigation completed:** yes.
- **Implementation performed:** no.
- **Live API calls performed:** no.
- **Tests run in Stage 0:** no.
- **Secrets/.env accessed:** no.
- **Git/deploy/publish performed:** no.
- **Files modified:** only this newly created diagnostic report.
- **Phase 7 Stage 1 started:** no.
- **Owner approval claimed:** no.
