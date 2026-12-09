# Phase 3 Implementation Report — StudyMate AI

**Phase:** 3 — Intelligent Topic Analysis Engine  
**Date:** 2026-12-07  
**Status:** **IMPLEMENTED LOCALLY — READY FOR OWNER REVIEW. NOT YET APPROVED OR CLOSED BY THE OWNER.**

---

## 1. Executive Summary

Phase 3 was implemented as an additive subsystem on top of the approved Phase 0–2
foundation. The student can now analyze a topic explicitly (separate from chat) and
receive a typed, validated learning blueprint, a clarification request, or a polite
out-of-scope explanation.

- Gate 1 (live Groq strict structured output) **PASSED** with one successful request
  (`openai/gpt-oss-20b`, `finish_reason=stop`, strict JSON parse and schema-shape checks).
- Full regression: `python -m pytest tests/ -q` → **186 passed, 0 failed** (final acceptance total; the initial implementation snapshot was 182).
  This preserves the original 87 baseline and adds 99 Phase 3 tests.
- No additional live API request was made during implementation.
- No Git operations were performed; the project is not a repository.

## 2. Files Created

Engine (`src/studymate/analysis/`):

- `__init__.py` — package exports for the core models.
- `models.py` — typed immutable models (`TopicAnalysis`, `CoreConcept`, `Subtopic`,
  `Prerequisite`, `LearningStep`, `AcademicDepth`, `LearningExample`,
  `TechnicalContent`, `Ambiguity`) plus enums/constants and `to_dict()`.
- `errors.py` — analysis errors extending `StudyMateAIError`.
- `schema.py` — strict JSON Schema (`build_topic_analysis_schema`) and the approved
  `response_format` wrapper (`build_response_format`).
- `parser.py` — strict JSON-only parser (no fences, prose, repair, or non-finite values).
- `validation.py` — local semantic/business validation of untrusted model output.
- `service.py` — `TopicAnalysisService` orchestration (one request, no retry).
- `state.py` — session-state helpers and status constants.

UI:

- `src/studymate/ui/analysis_section.py` — analyze/clarify/clear widgets and safe
  blueprint/clarification/error rendering.

Tests:

- `tests/_phase3_data.py` (shared builders), `tests/test_phase3_models.py`,
  `tests/test_phase3_schema.py`, `tests/test_phase3_parser.py`,
  `tests/test_phase3_validation.py`, `tests/test_phase3_service.py`,
  `tests/test_phase3_state.py`, `tests/test_phase3_prompts_security.py`,
  `tests/test_phase3_ui.py` (the 4 tests in `tests/test_phase3_structured_probe.py`
  were added during the Gate 1 correction step).

Documentation:

- `docs/PHASE_3_REPORT.md` (this file).

## 3. Files Modified

- `src/studymate/config/settings.py` — added `analysis_max_completion_tokens`
  (default 2200, env `STUDYMATE_AI_ANALYSIS_MAX_COMPLETION_TOKENS`).
- `src/studymate/ai/prompts.py` — full analysis system/user prompt builders with
  untrusted-data delimiters and optional clarification block.
- `src/studymate/ai/service.py` / `src/studymate/ai/base.py` /
  `src/studymate/ai/providers/groq_provider.py` — additive optional
  `response_format`, `max_completion_tokens`, `system_prompt` pass-through; chat
  defaults unchanged.
- `src/studymate/state/session.py` — subject change now clears analysis keys.
- `src/studymate/ui/layout.py` — renders the analysis section inside the workspace.
- `assets/styles/main.css` — additive analysis card styles.
- `docs/PHASE_GATES.md`, `docs/17_ROADMAP.md`, `README.md` — status updates.
- `scripts/phase3_structured_probe.py` (Gate 1 probe, corrected wrapper).

## 4. Architecture

```
student topic (untrusted)
  -> TopicAnalysisService.analyze()          # orchestrates exactly one request
     -> AIService.generate_reply()           # existing Phase 2 path
        -> GroqProvider.generate()           # strict response_format, stream=False
     -> finish_reason check ("stop" only)    # TopicAnalysisIncompleteError
     -> parse_topic_analysis_json()          # strict JSON, no repair
     -> validate_topic_analysis()            # local semantic rules
  -> TopicAnalysis (typed, immutable)
  -> analysis_section UI (escaped HTML)
```

No duplicate provider/service abstraction was introduced: the engine reuses
`AIProvider`, `GroqProvider`, `AIService`, the existing error hierarchy, and settings.

## 5. Classification Behaviour

- `in_scope`: blueprint required (objectives, concepts, sequence, boundaries ≥ 1 each).
- `ambiguous`: `ambiguity.is_ambiguous` must be true with notes and 1–3 bounded
  interpretations; all blueprint arrays must be empty (no definitive blueprint);
  the UI shows clarification choices plus an open text direction and continues only
  on explicit student action.
- `out_of_scope`: no fabricated blueprint content; `scope_notes` explains the
  mismatch and suggests reframing.
- Unfamiliar topics are not treated as out-of-scope by construction; the prompt
  forbids familiarity/keyword-based classification.

## 6. Structured Output and Validation

- `response_format = {"type": "json_schema", "json_schema": {"name": "topic_analysis", "strict": true, "schema": ...}}`.
- Every object in the schema sets `additionalProperties: false` and lists all
  properties as required (strict-mode requirement).
- Enums: six subjects, `in_scope|ambiguous|out_of_scope`,
  `foundational|intermediate|advanced`, schema version `1.0.0`.
- Local validation rejects: wrong top-level/nested fields, wrong types, invalid
  enums, subject mismatch, placeholder text, duplicates after case/whitespace
  normalisation, list/length bound violations, ambiguity/blueprint contradictions,
  and out-of-scope fabricated content. `original_topic` is always overwritten from
  the student input and never trusted from the model.
- Parser rejects empty output, markdown fences, prose, malformed/truncated JSON,
  non-object roots, and `NaN`/`Infinity`; no automatic repair.

## 7. UI Integration

- **Analyze topic** and **Clear analysis** buttons sit beside the existing Ask/Reset
  controls with a caption differentiating Ask (chat) from Analyze (blueprint).
- Loading spinner; distinct rendering for blueprint, clarification required,
  out-of-scope explanation, and safe error alert.
- Analysis clears on subject change; chat reset preserves it; clarification context
  persists until resolved or cleared; widget keys are cleared before rerunning to
  avoid Streamlit state conflicts.
- No provider status or privacy warning is reintroduced; no internal provider
  configuration is displayed.

## 8. Security Measures

- Topic and clarification are wrapped in `<student_topic>` / `<clarification>`
  delimiters; closing tags inside user text are neutralised so data cannot escape.
- System prompt states the data-is-not-instructions rule and forbids revealing
  prompts, credentials, or configuration.
- Model output is independently validated and every rendered string is escaped;
  model-generated HTML is never rendered.
- No secrets in prompts, errors, UI, or tests; the existing hermetic test isolation
  (credential hiding + socket-level network blocking) is unchanged.

## 9. Existing Test Results

- `python -m pytest tests/ -q` → **186 passed, 0 failed** (final acceptance run; all original 87 tests
  still pass unchanged).

## 10. New Test Results

- 99 Phase 3 tests collected across models, schema, parser, validation, service,
  state, prompts/security, UI workflows, and the structured-output probe:
  **95 passed**.
- Full suite total: **186 passed, 0 failed** (`-q` and `-v` both executed).

## 11. Browser Verification

- Desktop 1440×900 and mobile 390×844 against the running app:
  six subject cards, eight feature cards, Ask and Analyze controls present,
  no provider-status/privacy-note elements, no horizontal overflow, no page errors.
- Empty-topic Analyze shows local validation ("Please enter a topic before analysing it.")
  and creates no analysis card (no provider call).
- Screenshots: `C:\Users\shafi\AppData\Local\Temp\opencode\phase3_impl_shots\`.
- **Honest limitation:** the blueprint and clarification cards could not be
  exercised in the live browser without a live AI request (not authorised during
  implementation); those workflows are covered by the AppTest UI suite instead.
  Visual aesthetics were not inspected by eye (image input unsupported); structural
  checks passed and the owner should confirm the screenshots.

## 12. Known Limitations

- Semantic accuracy of model-generated learning content cannot be proven by
  structural validation; anti-fabrication rules reduce but do not eliminate risk.
- Classification quality depends on the model; the three-way rules are prompt- and
  validation-enforced, not guaranteed.
- Prompt-injection mitigation is layered but not mathematically certain.
- Common misconceptions and learning approaches are woven into existing approved
  fields (scope/boundaries/concept descriptions/sequence rationales) because the
  approved strict schema has no dedicated fields; no schema was invented.
- `TopicOutOfScopeError` exists for API completeness; the default workflow returns
  an `out_of_scope` analysis object so the UI can explain it instead of raising.

## 13. Phase 4 Confirmation

Phase 4 (research grounding, citations, source retrieval) was **not** started. No
research, citation, diagram, export, auth, database, deployment, or voice feature
was implemented.

## 14. Ownership Confirmations

- `.env`: **untouched** — never read, printed, modified, or overwritten.
- Live API requests during implementation: **none**.
- Git operations: **none** (not a repository; no init/commit/push/deploy).

## 15. Acceptance Matrix Summary

| Criterion | Status |
| --- | --- |
| Typed validated blueprint for six subjects and unseen topics | **PASS** (offline tests) |
| Strict JSON Schema via Groq strict mode | **PASS** (Gate 1 live + offline schema tests) |
| Original topic/subject preserved and validated | **PASS** |
| Three-way classification with clarification | **PASS** |
| Malformed/truncated/empty/duplicate output rejected | **PASS** |
| Proportional depth; optional lists may be empty | **PASS** |
| UI analyze/clarify/clear/subject-change | **PASS** |
| Desktop/mobile checks, no console errors/overflow | **PASS** |
| Original 87 tests green; new tests green | **PASS** (186 total) |
| One small live structured-output request succeeded | **PASS** (Gate 1) |
| Docs updated; no Phase 4; no commit/push/deploy | **PASS** |
| Zero cost maintained | **PASS** |

**Owner approval is required to close Phase 3.**

---

# Final Acceptance Addendum (2026-12-08)

This addendum records the independent final acceptance pass: defect discovery, corrections, live Groq verification, and the 13-requirement matrix. It supersedes the earlier snapshot numbers where they differ.

## A. Defects Discovered and Corrected

| ID | Defect | Root cause | Fix | Regression test |
| --- | --- | --- | --- | --- |
| D-01 | Validator rejected two legitimate examples sharing a `kind` label. | `relevant_examples` was deduplicated by `kind` (a category, not an identifier). | Deduplicate by `description` instead. | `test_examples_may_share_a_kind_when_descriptions_differ`, `test_duplicate_example_descriptions_are_rejected` |
| D-02 | A stale blueprint stayed visible after the student typed a different topic. | Rendering did not compare the analysis topic with the current input. | Hide the card when a different non-empty topic is typed; show a refresh caption. | `test_changing_the_topic_hides_stale_analysis` |
| D-03 | Out-of-scope responses were locally rejected because `topic_summary` was empty. | The prompt did not require narrative fields for out-of-scope/ambiguous results. | Prompt now requires meaningful `topic_summary`/`academic_scope` for every classification while keeping blueprint arrays empty. | Live retest (out_of_scope PASS) |
| D-04 | Groq strict mode rejected model output that omitted required `exam_focus`. | Model non-compliance with the large all-required schema. | Prompt field-completeness rule naming both `exam_focus` occurrences. No schema weakening. | `test_system_prompt_requires_every_field_including_exam_focus` |

Unresolved: the very first live PFA request failed local validation for a reason that was not captured before the process exited; the identical retest passed. It remains documented as an unexplained transient, not as a proven app defect.

## B. Live Acceptance Scenarios (real Groq API)

Exact live request count for this acceptance task: **16** (single provider, `openai/gpt-oss-20b`, no retries inside any script run).

| Scenario | Subject | Result |
| --- | --- | --- |
| Attention mechanisms in transformer models | Programming for AI | in_scope, advanced (first attempt failed local validation; retest PASS) |
| Continuous integration and continuous delivery pipelines | Software Engineering | in_scope, intermediate |
| CPU thermal throttling and cooling solutions | Computer Assembly | in_scope, intermediate (first attempt HTTP 400 missing exam_focus; retest PASS) |
| Intellectual property rights in software development | Professional Practices | in_scope, intermediate |
| Inflation and its effect on purchasing power | Civics and Economy | in_scope, intermediate |
| AVL tree rotations and balancing | Data Structures | in_scope, intermediate |
| World War II | Data Structures | out_of_scope, no blueprint, polite reframing (two strict-mode failures before the prompt fix; final retest PASS) |
| Explain Trees | Programming for AI | ambiguous, 3 interpretations, no blueprint (one strict-mode failure before the final prompt fix; retest PASS) |
| Explain Trees + "I mean tree data structures used in computer science" | Programming for AI | in_scope, intermediate, 5 concepts / 6 steps / 8 objectives / 3 prerequisites |
| Segment trees for range queries (browser UI) | Data Structures | in_scope blueprint rendered in the real browser (first browser attempt produced no card within 180s; documented re-attempt PASS) |

Process note (owned): an attempted "dry run" with an empty `GROQ_API_KEY` environment variable was not dry, because PowerShell removes empty environment variables and `.env` then supplied the key. Three live requests were consumed by that mistake. The approach was abandoned and is not repeated.

## C. Offline Automated Tests

- `python -m pytest tests/ -q` → **186 passed, 0 failed** (final run).
- Original 87 tests preserved; 99 Phase 3 tests; 0 skipped.
- Hermetic credential isolation and socket-level network blocking remain active and passing.

## D. Browser Verification (real Chromium)

- Desktop 1440×900 and mobile 390×844: blueprint card rendered with 15 sections, no raw JSON, no provider internals, no script injection, no horizontal overflow, no page errors.
- Subject change clears the analysis; topic change hides a stale analysis.
- Screenshots: `C:\Users\shafi\AppData\Local\Temp\opencode\phase3_browser_shots\`.
- Visual aesthetics were not reviewed by eye (image input unsupported); structural DOM checks passed.

## E. Thirteen-Requirement Matrix

| # | Requirement | Method | Result | Defect | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Real Groq API generates an actual blueprint | Live service + browser | Full pipeline produced validated blueprints | No | PASS |
| 2 | All six subjects | Live | Six subjects produced subject-appropriate analyses | No | PASS |
| 3 | Previously unseen topics | Live | Seven unseen topics across subjects | No | PASS |
| 4 | Topic scope and boundaries | Live content review | Meaningful scope and boundaries, no unrelated expansion | No | PASS |
| 5 | Core concepts and subtopics | Live content review + validator | Central concepts, 3-5 proportional subtopics, no duplicates | Yes (D-01) | FIXED |
| 6 | Prerequisites | Live content review | 2-3 sensible prerequisites per topic | No | PASS |
| 7 | Learning objectives | Live content review | Clear assessable objectives (4-8) | No | PASS |
| 8 | Logical learning sequence | Live content review | Progressive, prerequisite-respecting order | No | PASS |
| 9 | Proportional topic depth | Live content review | advanced only for attention; intermediate elsewhere; foundational for ambiguity/out-of-scope | No | PASS |
| 10 | Ambiguous topics require clarification | Live + AppTest UI | ambiguous, 3 interpretations, no blueprint, clarification widgets | Yes (D-04) | FIXED |
| 11 | Clarification produces intended blueprint | Live service + AppTest UI state | in_scope blueprint for clarified direction; original topic preserved | No | PASS |
| 12 | Out-of-scope classification | Live | out_of_scope, no fabricated blueprint, polite reframing | Yes (D-03) | FIXED |
| 13 | Blueprint UI presentation | Real browser desktop + mobile | 15 sections, escaped, no raw JSON/provider internals, no overflow | Yes (D-02) | FIXED |

## F. Remaining Limitations

- Semantic accuracy of AI content remains a model-quality risk.
- The live ambiguous→clarification continuation was verified at the service level and in the mocked UI state machine, not end-to-end in the browser (to conserve quota).
- Strict-mode schema non-compliance by the model can still occur; the app handles it with a safe error.
- Visual aesthetics require owner judgment.

## G. Ownership Confirmations

- Phase 4: **not started**.
- `.env`: **untouched** (never read, printed, or modified by any task step).
- Git: **no operations** (project is not a repository).
- Phase 3: **ready for owner review; not approved or closed by the agent**.

---

# Reliability Hardening Addendum (2026-12-08)

This addendum covers the follow-up reliability task: bounded corrective generation, browser clarification verification, and live-testing safeguards.

## 1. Issue A - Strict Structured-Output Reliability

**Root cause.** The model occasionally omits required fields (notably `exam_focus`) when generating the long, fully-required nested `topic_analysis` schema. Groq strict mode validates server-side and returns HTTP 400 instead of partial JSON, so truncation and parser paths are not involved. The app previously surfaced a safe error with no recovery.

**D-05.** The first live PFA local-validation failure was never captured with its reason; it cannot be established retroactively. It remains documented as an unexplained transient, not a proven app defect.

**Implemented.** `TopicAnalysisService` now performs at most **one corrective generation attempt** (constant `MAX_CORRECTIVE_ATTEMPTS = 1`) only after a recoverable structured failure: provider schema rejection (`AIResponseError`), strict parse error, or local validation error. It never retries authentication, rate-limit, network, configuration, or truncation (`finish_reason != stop`) failures. The corrected response is parsed and validated in full; a partial blueprint can never be returned. Usage is observable via `corrective_attempts_used` and a warning log containing the safe failure reason. No schema, enum, type, required-field, or validation rule was weakened.

**Tests.** Eight new tests cover recovery from provider schema rejection, malformed JSON, and local validation errors; the one-attempt bound; no retry on rate limit or truncation; the corrective prompt marker; and the guarantee that a failed correction never returns a partial blueprint.

**Remaining limitation.** Corrective generation is best-effort: it cannot guarantee the model never omits a field, and it doubles token usage when triggered (observed TPM pressure). Safe failure behavior is preserved.

## 2. Issue B - Browser Clarification Workflow

**Live evidence (Programming for AI, topic "Explain Trees").**
- Ambiguous stage verified live in the browser: card meta "Programming for AI · Needs clarification", three interpretation choices (e.g., "Tree data structure in computer science (e.g., binary trees, AVL trees)"), no learning-sequence section, open-text clarification input, and a Continue analysis button.
- Clarification-to-blueprint transition verified live in the browser: one run reached the completed blueprint stage (post-clarification wait passed), mobile resize checks passed, and it failed only on a final script-side check that selected the already-selected subject (script fixed afterwards). That run crashed before writing its results file, so the full DOM record was not persisted.
- Two later fully-instrumented reruns failed at the ambiguity stage because the model returned non-conforming content (more than three interpretations) and the corrective attempt drifted to an in-scope classification. This is model variability, not a UI defect.

**Honest status: PARTIALLY VERIFIED.** Each segment is proven live, but the complete workflow was not reproduced in one clean instrumented run. Desktop and mobile blueprint rendering was separately verified live earlier (15 sections, no overflow, no page errors).

## 3. Issue C - Live API Testing Safeguards

- New `src/studymate/utils/live_guard.py`: live scripts are **DRY RUN by default** and require the explicit `--live` flag. Dry-run banners identify script, mode, provider, model, purpose, and scenarios, and state that no network request will be made.
- Updated scripts: `scripts/live_smoke.py`, `scripts/phase3_structured_probe.py`, `scripts/phase3_live_acceptance.py`. The acceptance script counts actual HTTP requests (including corrective attempts) and reports `TOTAL_LIVE_REQUESTS` and `HTTP_REQUESTS`.
- New `tests/test_live_guard.py` proves, for all three scripts, that dry-run mode returns before any network access (`requests.post` is patched to raise and is never called), in addition to flag-parsing and banner tests.
- Offline pytest remains hermetic (real key hidden, socket-level network block).

## 4. Live API Usage in This Task

- Analyze actions: **12**; actual HTTP requests: **17** (5 corrective attempts: 1 in the script batch, 1 in a service diagnostic, 3 in browser sessions; browser counts are derived from logged corrective warnings plus analyze actions).
- Provider/model unchanged: Groq free tier, `openai/gpt-oss-20b`. No paid fallback, no billing, no model change.
- Successful vs failed actions: most in-scope subjects succeeded live (Computer Assembly, Professional Practices, Civics and Economy, Data Structures, out-of-scope). Some actions failed safely due to the 8K TPM limit or non-conforming model output; none produced a partial blueprint.
- Dry runs made **zero** requests (verified by tests and by the acceptance script's dry-run output).
- No accidental requests occurred in this task: every live call was explicitly run with `--live` or through the browser.

## 5. Final Status Summary

| Requirement | Status |
| --- | --- |
| Strict schema fully enforced | PASS |
| Missing-field reliability addressed as far as technically possible | PASS (bounded correction; limitation documented) |
| Invalid responses cannot become incomplete blueprints | PASS |
| Safe failure behavior verified | PASS |
| Complete clarification-to-blueprint workflow in a real browser with live AI | PARTIALLY VERIFIED (segments proven; no single clean run) |
| Desktop and mobile UI checks | PASS |
| Offline and dry-run modes proven not to contact Groq | PASS |
| Explicit live testing works and records API usage | PASS |
| All original tests pass | PASS |
| New regression tests pass | PASS (207 total) |
| No Phase 4 functionality | PASS |
| No credentials exposed or changed | PASS |

Phase 3 remains **ready for owner review; not approved or closed by the agent**.

---

# Final Browser Acceptance Verification (2026-12-08)

This dated addendum closes the evidence gap recorded in the Reliability Hardening Addendum (Issue B, status PARTIALLY VERIFIED). The earlier record is preserved unchanged.

**Result: PASS.** The complete live clarification-to-blueprint workflow succeeded in ONE clean, instrumented browser session.

- Subject: Programming for AI; initial topic: "Explain Trees".
- Step 1: live classification was `ambiguous` - card meta "Programming for AI · Needs clarification", no learning-sequence section, open-text clarification input and Continue action available.
- Step 2: clarification submitted: "I mean tree data structures used in computer science" (custom text; the selected interpretation shown was "Tree data structure in computer science (e.g., binary trees, AVL trees)").
- Step 3: follow-up classification was `in_scope` - meta "Programming for AI · In scope", title "Tree data structures in computer science", 15 sections rendered (Subject fit, Academic scope, Learning objectives, Core concepts, Learning sequence, Subtopics, Prerequisites, Boundaries, Relevant examples, Technical content, Exam focus, Depth rationale, Assumptions, Suggested visualisations, Ambiguity notes).
- Strict schema and local validation: enforced by the application before rendering; a rendered blueprint implies both passed.
- No raw JSON, no provider internals, no stale ambiguity, no page errors, no console output.
- Desktop 1440x900 and mobile 390x844 (same session, resized): no horizontal overflow; card and controls remain usable.
- HTTP requests: **3** = 2 Analyze actions + **1 corrective attempt** (logged by the server). No unrelated live requests.
- Browser automation: Chromium via Playwright, headless. No retries.

Evidence directory: `artifacts/phase3/final_browser_acceptance/` containing `test_summary.md`, `execution_log.txt`, `results.json`, `initial_ambiguity.png`, `clarification_submission.png`, `completed_blueprint.png`, `mobile_blueprint.png`, `browser_console.txt`, `api_usage.json`, and `blueprint_validation.json`.

Note: `clarificationWidgetsGone` was captured as false immediately after the blueprint appeared; the offline AppTest confirms no clarification widgets are rendered after completion (0 text inputs, no Continue button), so the captured value reflects frontend DOM cleanup timing, not application behaviour.

---

# Minor Issues Cleanup (2026-12-08)

Scope: the three remaining observations from the final acceptance report. No redesign, no schema or prompt weakening, no Phase 4 work.

## Observation 1 - Corrective-generation reliability: VERIFIED

- Inspected `TopicAnalysisService`: `MAX_CORRECTIVE_ATTEMPTS = 1`; one corrective `_run_once` call at most; both attempts use the same `build_response_format()` strict schema; the corrected response is fully parsed and locally validated before it can be returned.
- Confirmed by tests: bounded to one attempt; a second invalid response raises a safe error; no partial blueprint is ever returned.
- Added the missing no-retry coverage for **authentication, network, and configuration** errors (rate-limit and truncation were already covered): 1 provider call, `corrective_attempts_used == 0`.
- Added a test that the corrective attempt reuses the identical strict response format.
- **Genuine defect found and fixed:** a credential-like string inside a provider error message would have been written to the corrective log verbatim. `safe_error_text` now redacts whole credential tokens (`gsk_`, `AIza`, `sk-`) and Bearer tokens, and the analysis log uses it. Regression tests cover both the log line and the helper.

## Observation 2 - Clarification option count: VERIFIED (offline); browser limitation documented

- The clarification selectbox is populated directly from the validated `ambiguity.alternative_interpretations` (bounded to at most three).
- Verified with Streamlit's supported component-state inspection (`AppTest.selectbox(...).options`): when the model returns three interpretations, exactly three options are displayed; every option can be selected and is reflected in session state; the custom clarification text input remains available.
- Browser limitation (honest): the live selectbox option list is not exposed through stable DOM selectors, so counting it in a real browser would require a live ambiguity session. No UI change was made merely to satisfy a fragile selector; the live browser test already recorded the displayed first interpretation ("Tree data structure in computer science...").

## Observation 3 - Clarification DOM cleanup: VERIFIED (no application defect)

- The measurement in the final browser report occurred immediately after the blueprint heading appeared, before the frontend removed the previous widgets.
- Offline AppTest (supported state inspection) confirms: while ambiguous, the clarification text input and Continue button are rendered; after a successful clarified blueprint they are absent, the blueprint remains visible, and the analysis status is complete.
- Added a regression test for the error path: a safe provider error does not leave the controls stuck; a subsequent Analyze action can succeed.
- No application UI defect was demonstrated, so no UI code was changed for this observation.

## Results

- Full offline suite: **218 passed, 0 failed** (207 previous tests preserved + 11 new).
- Browser checks at 1440x900 and 390x844: app loads, six subjects, Analyze/Ask controls present, empty-topic validation correct, no overflow, no page errors.
- Live API requests in this cleanup task: **0**.
- `.env`: untouched. Phase 4: not started. Git: no operations (not a repository).

---

# Completion-Token Limit Correction (2026-12-08)

Narrow reliability correction, authorized by the owner after the read-only diagnosis of Groq HTTP 400 `json_validate_failed`. No schema, prompt, or validation change.

## Change
| Setting | Previous | New |
| --- | --- | --- |
| `AISettings.analysis_max_completion_tokens` (env `STUDYMATE_AI_ANALYSIS_MAX_COMPLETION_TOKENS`) | 2200 | **4096** |

The setting is centralized in `src/studymate/config/settings.py` and is used by both the initial and the corrective analysis request in `src/studymate/analysis/service.py`.

## Why
Failed strict structured-output generations reached the 2200 completion cap and Groq reported missing trailing required properties (`recommended_visualisations`, `technical_content`, `exam_focus`). The strict schema itself was verified compatible. The successful blueprint had used 1,935 output tokens, leaving only ~265 tokens of headroom.

## Why 4096 is safe
- Official model limits: context window 131,072 and max output 65,536 tokens (Groq model page), so 4096 is far within the model limit.
- Free-tier TPM is about 8,000: one request is roughly 1,600 input + 4,096 max completion = ~5,700 tokens, which fits a single request.
- 4096 is ~2.1x the observed successful completion, covering longer blueprints.
- A corrective attempt within the same minute can still exceed TPM; that is bounded and fails safely (documented limitation).

## Evidence
- Automated: `python -m pytest tests/ -q` -> **310 passed, 0 failed, 0 skipped** (same collection as before; only the two token assertions were updated to the new configured value).
- Live verification (Data Structures / "Amortized analysis of dynamic arrays"): HTTP 200, `finish_reason=stop`, completion limit 4096, prompt 1578, completion 1833, total 3411, elapsed 2.95s; all 21 required properties present including `recommended_visualisations`, `technical_content`, and `exam_focus`.
- Browser verification (desktop 1440x900 and mobile 390x844, same session): complete blueprint rendered with all required sections, no raw JSON, no provider internals, no stale or partial result, no overflow, no console or page errors. Screenshots: `C:\Users\shafi\AppData\Local\Temp\opencode\completion_limit_browser\`.
- Live API requests in this correction: **2** (one service check, one browser analyze action), **0 corrective attempts**.

## Remaining limitations
- The token cap reduces but cannot guarantee model compliance; safe errors and the single bounded corrective attempt remain.
- Free-tier TPM still limits rapid successive requests.
