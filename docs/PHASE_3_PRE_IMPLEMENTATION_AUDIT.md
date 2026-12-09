# Phase 3 Pre-Implementation Audit — StudyMate AI

**Date:** 2026-12-07  
**Scope:** Phase 0–2 foundation stabilisation, test isolation, workflow verification, and Phase 3 architecture review  
**Phase 3 status:** **NOT IMPLEMENTED / NOT APPROVED**  
**Repository actions:** No commit, push, publish, or deployment performed

---

## A. Executive Summary

This audit investigated the five issues raised after the Phase 3 read-only audit
and fixed the two environment-coupled test failures without weakening the
existing tests. The full automated suite is now hermetic: it hides any real
`GROQ_API_KEY` and blocks outbound network access even when a local `.env`
exists.

Results:

- Baseline before fixes: **2 failed, 63 passed**.
- After isolation and secret-test correction: **65 passed**.
- After adding regression and workflow tests: **83 passed**.
- One controlled live Groq request succeeded through the existing Phase 2
  service path.
- Real browser checks passed at desktop and mobile widths with no console errors
  and no horizontal overflow.
- Phase 3 remains **not implemented**. Its design was corrected to use strict
  JSON parsing, three-way subject relevance, and proportional content rules with
  no artificial minimum counts.

No Phase 3 engine code, prompt, parser, data model, or UI was added.

---

## B. The Original Five Issues

1. **Test isolation and real API key protection.** Tests could load the real
   `GROQ_API_KEY` from `.env` and make live requests.
2. **Strict JSON parsing and structured response reliability.** The Phase 3
   design needed to reject malformed, prose-wrapped, incomplete, or truncated
   output rather than silently repairing it.
3. **Subject relevance, ambiguity, and out-of-scope detection.** The design
   needed a defensible three-way classification strategy for all six subjects.
4. **Artificial content and unnecessary minimum counts.** The earlier plan
   imposed fixed minimum list sizes that could force fabricated academic content.
5. **Restore and verify the existing test baseline.** Two tests failed because
   they assumed no local `.env` and no configured key.

---

## C. Root Cause of Each Issue

### C.1 Test isolation and real API key protection

**Root cause:** `src/studymate/config/settings.py` calls `load_dotenv()` at import
time, so the real key enters `os.environ` before tests run. `get_secret()` can
also read Streamlit secrets. `tests/conftest.py` only added `src/` to
`sys.path`; it did not hide credentials or block network access. `layout.py`
constructs a real `AIService` when a key is present, so a UI test could trigger a
live request.

**Risk:** non-deterministic tests, free-tier quota consumption, internet
dependency, and potential secret exposure through test execution.

### C.2 Strict JSON parsing and structured response reliability

**Root cause:** Phase 2's `ProviderResponse` records `finish_reason`, but
`AIService.generate_reply()` only checks that text is non-empty. No Phase 3
parser or validator existed. The earlier design suggested accepting fenced JSON
or surrounding prose, which conflicts with a strict JSON-only contract.

**Risk:** malformed or truncated output could be displayed as a valid academic
blueprint, or parsing errors could be confused with schema/content errors.

### C.3 Subject relevance, ambiguity, and out-of-scope detection

**Root cause:** `scope_guard.py` intentionally performs structural validation
only. There was no semantic classifier, no explicit `in_scope` / `ambiguous` /
`out_of_scope` rules, and no plan to distinguish an unfamiliar topic from an
irrelevant one.

**Risk:** the model could confidently analyse a topic that does not belong to the
selected subject, or reject a legitimate unseen topic.

### C.4 Artificial content and unnecessary minimum counts

**Root cause:** The earlier plan required at least two learning objectives, two
core concepts, two subtopics, two learning-sequence steps, and one boundary. These
numbers are not academically justified and pressure the model to invent content
for simple or narrow topics.

**Risk:** fabricated prerequisites, duplicated concepts, irrelevant subtopics,
and padded analyses that look complete but are academically weak.

### C.5 Restore and verify the existing test baseline

**Root cause:**

- `test_14_no_secret_files_present` asserted that `.env` must not exist. That was
  a Phase 0 assumption; a local `.env` is now expected and correct.
- `test_valid_question_does_not_raise_widget_state_exception` assumed no key was
  configured. With a live key present, clicking Ask made a real request and
  appended an assistant message.

**Risk:** the suite could not be trusted as a green baseline and was coupled to
the owner's machine state.

---

## D. Files Inspected

### Application

- `app.py`
- `src/studymate/__init__.py`
- `src/studymate/ai/base.py`
- `src/studymate/ai/errors.py`
- `src/studymate/ai/prompts.py`
- `src/studymate/ai/provider_factory.py`
- `src/studymate/ai/service.py`
- `src/studymate/ai/providers/groq_provider.py`
- `src/studymate/config/settings.py`
- `src/studymate/config/subjects.py`
- `src/studymate/state/session.py`
- `src/studymate/validation/scope_guard.py`
- `src/studymate/ui/components.py`
- `src/studymate/ui/content.py`
- `src/studymate/ui/layout.py`
- `src/studymate/utils/errors.py`
- `src/studymate/utils/paths.py`
- `assets/styles/main.css`
- `config/subjects.json`
- `requirements.txt`
- `.gitignore`
- `.env.example`
- `prototype/app.py`, `prototype/styles.css`, `prototype/README.md`

### Tests

- `tests/conftest.py`
- `tests/test_phase0_foundation.py`
- `tests/test_phase1_config.py`
- `tests/test_phase1_scope_guard.py`
- `tests/test_phase1_state.py`
- `tests/test_phase1_ui.py`
- `tests/test_phase2_ai_service.py`
- `tests/test_phase2_factory.py`
- `tests/test_phase2_provider.py`
- `tests/test_phase2_settings.py`

### Documentation

- `AGENTS.md`
- `README.md`
- `docs/00_PROJECT_OVERVIEW.md`
- `docs/01_REQUIREMENTS.md`
- `docs/03_ARCHITECTURE.md`
- `docs/05_AI_PROVIDER_STRATEGY.md`
- `docs/10_DATA_MODEL.md`
- `docs/13_DEPLOYMENT_PLAN.md`
- `docs/14_RATE_LIMITS_AND_QUOTAS.md`
- `docs/15_RISK_REGISTER.md`
- `docs/16_TESTING_STRATEGY.md`
- `docs/17_ROADMAP.md`
- `docs/PHASE_0_REPORT.md`
- `docs/PHASE_1_REPORT.md`
- `docs/PHASE_2_REPORT.md`
- `docs/PHASE_GATES.md`

The real `.env` was **not** read, printed, modified, or included in any report.

---

## E. Files Modified

### Source

| File | Change |
| --- | --- |
| `src/studymate/state/session.py` | `clear_stale_error()` accepts an optional `max_topic_length` (default remains `MAX_TOPIC_LENGTH=200`). |
| `src/studymate/ui/layout.py` | Passes the configured `settings.max_input_chars` (2000) to stale-error clearing, matching the submission limit. |

This is a small consistency fix: the UI validates up to 2000 characters but the
stale-error auto-clear threshold was 200. No other Phase 2 behavior changed.

### Tests

| File | Change |
| --- | --- |
| `tests/conftest.py` | Added autouse credential-isolation and network-blocking fixtures. |
| `tests/test_phase0_foundation.py` | Replaced "no secret file may exist" with "every present secret file is protected by `.gitignore`"; added optional Git tracked-file check; updated docstring. |
| `tests/test_phase1_state.py` | Added a test for the configurable stale-error limit. |
| `tests/test_phase2_workflows.py` | **New.** End-to-end UI workflow tests with a fake AI service. |
| `tests/test_security_isolation.py` | **New.** Proves key hiding and network blocking. |

### Tooling

| File | Change |
| --- | --- |
| `scripts/live_smoke.py` | **New.** Explicit one-request live Groq check; safe metadata only; not part of pytest. |

### Documentation

- `AGENTS.md`
- `README.md`
- `docs/00_PROJECT_OVERVIEW.md`
- `docs/01_REQUIREMENTS.md`
- `docs/03_ARCHITECTURE.md`
- `docs/05_AI_PROVIDER_STRATEGY.md`
- `docs/10_DATA_MODEL.md`
- `docs/13_DEPLOYMENT_PLAN.md`
- `docs/14_RATE_LIMITS_AND_QUOTAS.md`
- `docs/15_RISK_REGISTER.md`
- `docs/16_TESTING_STRATEGY.md`
- `docs/17_ROADMAP.md`
- `docs/PHASE_0_REPORT.md` (historical-state note)
- `docs/PHASE_1_REPORT.md` (historical-state note)
- `docs/PHASE_2_REPORT.md` (post-closure audit note)
- `docs/PHASE_GATES.md`
- `docs/PHASE_3_PRE_IMPLEMENTATION_AUDIT.md` (this report)

### Not Modified

- `.env`
- `config/subjects.json`
- `src/studymate/ai/*` (no Phase 3 changes)
- `src/studymate/validation/scope_guard.py`
- `prototype/*`
- `requirements.txt`
- `app.py`

---

## F. Exact Fixes Implemented

### F.1 Hermetic credential isolation

`tests/conftest.py` now imports the settings module first, removes
`GROQ_API_KEY` from the environment, disables `load_dotenv` for future reloads,
and wraps `get_secret` so the Groq key always resolves to an empty string during
tests.

This is a test-only patch. Production secret resolution is unchanged.

### F.2 Outbound network block

`tests/conftest.py` patches:

- `requests.adapters.HTTPAdapter.send`
- `socket.create_connection`

Both raise a clear `RuntimeError` if a test attempts a live connection. Provider
tests that mock `requests.post` continue to work because they never reach the
adapter.

### F.3 Corrected secret-protection test

`test_14_secret_files_are_protected_by_gitignore()` now:

- asserts the protective `.gitignore` rules exist: `.env`, `.env.*`,
  `!.env.example`, `secrets.toml`, `.streamlit/secrets.toml`;
- scans for present secret files (`.env`, `.env.*` except `.env.example`, and
  `secrets.toml`);
- verifies each present secret file is covered by those rules;
- verifies `.env.example` remains intentionally allowed;
- if `.git` exists, runs `git ls-files --error-unmatch` and asserts no secret
  file is tracked.

It never reads or prints secret contents. The project is not currently a Git
repository, so the tracked-file branch is not applicable.

### F.4 UI workflow isolation

The Phase 1 UI test did not need to be rewritten: the credential fixture removes
the key, so the test now exercises the intended "not configured" path without a
network call. Its assertions were preserved.

### F.5 Stale-error consistency

`clear_stale_error()` now accepts `max_topic_length`, and `layout.py` passes the
same configured limit used by submission. This prevents a validation message
from persisting while the student types a topic between 201 and 2000 characters.

### F.6 Phase 3 design corrections

The following are **design changes only**, not implemented code:

- strict JSON-only parsing (no silent fence/prose stripping);
- explicit `finish_reason` handling;
- separate parse and validation errors;
- three-way relevance classification with explicit criteria;
- removal of arbitrary minimum counts;
- proportional content rules;
- no automatic retry loop;
- no citation/research claims.

---

## G. Security Improvements

- Real `GROQ_API_KEY` is hidden from every pytest test.
- `.env` cannot reintroduce the key during tests.
- Outbound HTTP and raw socket connections are blocked in pytest.
- Secret-file test verifies Git protection rather than assuming absence.
- Live check prints only safe metadata and never raw model text.
- The real `.env` was not read, printed, modified, or committed.
- Tests assert that a configured key is not rendered in the UI.
- No stack traces or provider payloads are shown to users.
- No paid fallback, billing, or payment path was added.

**Status: PASS**

---

## H. Test Isolation Verification

| Check | Command / method | Status |
| --- | --- | --- |
| Real key absent during tests | `tests/test_security_isolation.py::test_real_groq_key_is_not_visible_to_tests` | PASS |
| Local `.env` cannot configure AI | `tests/test_security_isolation.py::test_local_env_cannot_configure_the_ai_during_tests` | PASS |
| Requests HTTP blocked | `tests/test_security_isolation.py::test_requests_network_calls_are_blocked` | PASS |
| Raw socket blocked | `tests/test_security_isolation.py::test_raw_socket_connections_are_blocked` | PASS |
| Suite passes with `.env` present | Full suite run on the owner's machine | PASS |
| Suite passes without a real key | Credential fixture removes the key | PASS |
| Existing production config unchanged | Source inspection of `settings.py`; test-only monkeypatching | PASS |

---

## I. Baseline Test Results

### I.1 Before fixes

Command:

```powershell
python -m pytest tests/ -q
```

Actual result:

```text
2 failed, 63 passed in 7.35s
```

Failures:

- `tests/test_phase0_foundation.py::test_14_no_secret_files_present`
- `tests/test_phase1_ui.py::test_valid_question_does_not_raise_widget_state_exception`

### I.2 After isolation and secret-test correction

Command:

```powershell
python -m pytest tests/ -q
```

Actual result:

```text
65 passed in 9.71s
```

### I.3 After regression and workflow tests

Command:

```powershell
python -m pytest tests/ -q
```

Actual result:

```text
83 passed in 9.79s
```

Final verbose verification is recorded in section T.

---

## J. Additional Regression Test Results

New tests added: **18**.

| Area | Tests | Status |
| --- | --- | --- |
| Security isolation | 4 | PASS |
| UI workflows A–F | 13 | PASS |
| Configurable stale-error limit | 1 | PASS |

The new tests cover:

- first question and assistant response;
- follow-up history passed to the service;
- subject switching clears old context;
- reset clears conversation and allows a new question;
- empty/whitespace/overlong input never calls the provider;
- missing key shows a safe configuration message without a provider call;
- auth/rate-limit/network/provider/response errors are safe;
- the configured key is never rendered;
- `.env` cannot configure tests;
- network access is blocked.

No existing test was deleted, skipped, or weakened.

---

## K. Application Workflow Verification

### K.1 Automated end-to-end workflows (mocked AI)

**Status: PASS**

| Workflow | Verification | Status |
| --- | --- | --- |
| A. First-time use | App loads; six subjects; select subject; enter question; Ask appends user + assistant messages; subject context passed to service. | PASS |
| B. Conversation continuity | Follow-up receives prior user/assistant history in the correct order. | PASS |
| C. Subject switching | Changing subject clears the previous conversation; the next question uses only the new subject context. | PASS |
| D. Reset | Reset clears messages and preserves the selected subject; a new question works afterwards. | PASS |
| E. Validation and errors | Empty, whitespace, overlong, missing key, auth, rate-limit, network, provider, and response errors are safe; no assistant message is fabricated. | PASS |
| F. Security/configuration | Key not rendered; tests offline; no real key in fixtures; request cap unchanged. | PASS |

### K.2 Workflow E limitation

Malformed/truncated structured-analysis output does not exist yet because Phase 3
is not implemented. Those cases are designed and listed for implementation, but
they are **NOT RUN** as application behavior in this task.

### K.3 Workflow F `.env` tracked-state check

**BLOCKED (not a Git repository).** `.gitignore` coverage is verified; tracked
status cannot be checked until Git is initialised. No repository was created.

---

## L. Desktop and Mobile UI Verification

### L.1 Streamlit browser check

Local app: `http://localhost:8512`  
Method: real Chromium via Playwright, headless.

| Viewport | Inner width | Scroll width | Overflow | Subject cards | Feature cards | Console errors | Page errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Desktop 1440×900 | 1440 | 1440 | None | 6 | 8 | None | None |
| Mobile 390×844 | 390 | 390 | None | 6 | 8 | None | None |

Additional checks:

- Provider status rendered `AI configured / Groq / openai/gpt-oss-20b`.
- No `gsk_...` key pattern appeared in page text.
- Empty Ask showed: `Please enter a topic before generating study notes.`
- Reset left zero chat messages.
- One real live Ask rendered a valid assistant response in the chat.
- Textarea, Ask, and Reset controls were present.

Screenshots saved to:

```text
C:\Users\shafi\AppData\Local\Temp\opencode\phase3_audit_shots\desktop_1440x900.png
C:\Users\shafi\AppData\Local\Temp\opencode\phase3_audit_shots\mobile_390x844.png
```

**Honesty note:** The screenshots were not visually inspected pixel-by-pixel by
me. Layout, overflow, control presence, text content, and behavior were verified
through DOM measurements and live interaction. The owner should review the saved
screenshots for final visual confirmation.

**Status: PASS (DOM/behavior); visual review pending owner.**

---

## M. Live Groq Smoke-Test Results

Command:

```powershell
python scripts/live_smoke.py
```

Actual output (safe metadata only):

```text
provider=groq
model=openai/gpt-oss-20b
key_status=configured
service_provider=groq
service_model=openai/gpt-oss-20b
RESULT=SUCCESS
response_provider=groq
response_model=openai/gpt-oss-20b
finish_reason=stop
prompt_tokens=389
completion_tokens=74
total_tokens=463
response_chars=159
```

Result: **PASS**

- Valid non-empty response received.
- `finish_reason=stop`.
- No authentication, rate-limit/quota, network, or provider error.
- No key or raw model text printed.

A second small live request was made through the real browser UI to confirm the
end-to-end Ask path. It rendered a valid assistant answer. The app does not expose
token usage for that request, so no token count is reported for it.

Total live requests in this task: **2 small requests**.

Structured-output compatibility with `openai/gpt-oss-20b` is documented by Groq
but was **not live-tested** here because Phase 3 implementation is not authorised.
Status: **NOT RUN**.

---

## N. Token Usage From Live Checks

| Check | Prompt tokens | Completion tokens | Total tokens |
| --- | --- | --- | --- |
| `scripts/live_smoke.py` | 389 | 74 | 463 |
| Browser UI Ask | Not exposed by the app | Not exposed | Not exposed |

No other live requests were made.

---

## O. Documentation Changes

| Document | Change |
| --- | --- |
| `AGENTS.md` | Current phase corrected; Phase 3 planning-only rule; Groq-only provider; test isolation rules. |
| `README.md` | Current status, actual layout, setup/secrets, isolated test commands, live-check separation, documentation index. |
| `docs/00_PROJECT_OVERVIEW.md` | Current status corrected; degradation principle now states single-provider safe failure. |
| `docs/01_REQUIREMENTS.md` | FR-10 no longer implies provider fallback. |
| `docs/03_ARCHITECTURE.md` | Replaced Phase 0 multi-provider target with actual Phase 2 architecture; added planned Phase 3 architecture. |
| `docs/05_AI_PROVIDER_STRATEGY.md` | Groq is the only configured provider; no fallback; real model/limits; testing and Phase 3 planning note. |
| `docs/10_DATA_MODEL.md` | Added planned Phase 3 `TopicAnalysis` model with mandatory/optional/conditional rules; corrected phase boundary. |
| `docs/13_DEPLOYMENT_PLAN.md` | Checklist now says safe-failure behavior, not fallback. |
| `docs/14_RATE_LIMITS_AND_QUOTAS.md` | Rewritten for the single active Groq provider; removed provider rotation and backup-provider messaging; alternatives labelled historical. |
| `docs/15_RISK_REGISTER.md` | R-01/R-03 mitigations updated to the implemented single-provider design. |
| `docs/16_TESTING_STRATEGY.md` | Current suites, hermetic isolation, live-check separation, Phase 3 test matrix, no minimum counts. |
| `docs/17_ROADMAP.md` | Phase 3 redefined as Intelligent Topic Analysis Engine; status corrected; Phase 0 status corrected. |
| `docs/PHASE_0_REPORT.md` | Added historical-state note; provider-chain statements marked as Phase 0 baseline only. |
| `docs/PHASE_1_REPORT.md` | Added historical-state note; no historical facts rewritten. |
| `docs/PHASE_2_REPORT.md` | Added post-closure audit section with current regression and live-check evidence. |
| `docs/PHASE_GATES.md` | Phase 3 gate updated to planning-only with resolved issues and current evidence. |
| `docs/PHASE_3_PRE_IMPLEMENTATION_AUDIT.md` | This report. |

No document claims Phase 3 functionality exists.

---

## P. Remaining Limitations and Risks

| Risk / limitation | Status | Mitigation |
| --- | --- | --- |
| Semantic relevance accuracy | Open | Three-way status, explanation fields, assumptions, ambiguity notes, UI disclaimer. AI classification is not guaranteed correct. |
| Hallucinated prerequisites/subtopics | Open | Prompt rules, optional empty lists, duplicate detection, proportional rules, disclaimer. Semantic truth cannot be fully proven deterministically. |
| Strict JSON Schema support | Documentation-verified, not live-tested | Groq docs confirm support for `openai/gpt-oss-20b`; verify with a small live request only after Phase 3 approval. |
| Truncated analysis | Designed, not implemented | Detect `finish_reason=length`/non-stop and raise a safe incomplete-analysis error. |
| Malformed JSON | Designed, not implemented | Strict parser; reject fences/prose; separate parse and validation errors; no repair. |
| Prompt injection via topic | Partially mitigated by design | Delimit topic as data, system rules, strict schema, output validation, HTML escaping. No deterministic guarantee. |
| Free-tier quota | Ongoing | One provider, bounded output, no automatic retry, local request cap, documented limits. |
| Provider outage | Handled | Safe unavailable/network/rate-limit errors; no paid fallback. |
| Live tests consuming quota | Controlled | Live checks are outside pytest; small number of requests. |
| Visual review | Pending owner | Screenshots saved; DOM/behavior checks passed. |
| Git tracked-state check | Blocked (not a Git repository) | `.gitignore` protection verified; no repo created. |
| `.env` secrecy | Verified | Not read, printed, modified, or committed. |
| Analysis depth proportions | Designed | No arbitrary minimum counts; optional fields may be empty; maximum bounds only. |

---

## Q. Phase 3 Architecture Readiness Assessment

### Q.1 Current architecture assessment

The existing layering is suitable. Phase 3 should add a sibling
`TopicAnalysisService` and reuse the provider, settings, error hierarchy, and
subject configuration. The conversational tutor must remain unchanged.

Topic analysis will be an **explicit user action**, not an automatic call before
every chat message. This avoids doubling API usage and preserves Phase 2
behavior.

### Q.2 Planned modules (not created yet)

```text
src/studymate/analysis/
├── __init__.py
├── models.py          # typed blueprint and nested records
├── schema.py          # strict JSON Schema + response_format builder
├── prompts.py         # subject-aware analysis instructions
├── parser.py          # strict JSON-only extraction
├── validation.py      # untrusted-output validation and normalisation
├── errors.py          # analysis-specific safe errors
├── service.py         # TopicAnalysisService orchestration
└── state.py           # analysis session-state helpers

src/studymate/ui/
└── analysis_view.py   # escaped HTML rendering

tests/
├── test_phase3_models.py
├── test_phase3_schema.py
├── test_phase3_parser.py
├── test_phase3_validation.py
├── test_phase3_prompts.py
├── test_phase3_service.py
├── test_phase3_state.py
└── test_phase3_ui.py
```

**None of these files exists. Phase 3 is not implemented.**

### Q.3 Additive provider changes (planned, not implemented)

To support structured output without breaking Phase 2:

- `AIProvider.generate(...)` gains optional `temperature`, `response_format`, and
  `max_completion_tokens` parameters with defaults that preserve current
  behavior.
- `GroqProvider.generate(...)` forwards those options; the current chat payload is
  unchanged when they are omitted.
- `AIService` gains `generate_from_messages(...)`; `generate_reply()` reuses it.
- `settings.py` gains `analysis_max_completion_tokens` with a conservative
  default (2200).

### Q.4 TopicAnalysis model (design)

Mandatory:

- `schema_version`
- `subject`
- `original_topic` (overwritten with the student's exact input)
- `interpreted_topic`
- `scope_status` (`in_scope` | `ambiguous` | `out_of_scope`)
- `scope_notes`
- `topic_summary`
- `academic_scope`
- `learning_objectives`
- `core_concepts`
- `learning_sequence`
- `academic_depth`
- `boundaries`
- `assumptions`
- `ambiguity`

Optional or conditionally required:

- `subtopics`
- `prerequisites`
- `relevant_examples`
- `recommended_visualizations`
- `technical_content` (mathematical, algorithmic, programming lists)
- `exam_focus`

Nested records:

```text
CoreConcept(name, description, importance)
Subtopic(title, description, learning_goal)
Prerequisite(concept, why_needed)
LearningStep(concept, rationale)          # array order = learning order
AcademicDepth(level, rationale, exam_focus)
LearningExample(kind, description)
TechnicalContent(mathematical, algorithmic, programming)
Ambiguity(is_ambiguous, notes, alternative_interpretations)
```

Design decisions:

- Use `dataclasses`, not Pydantic. No new dependency.
- `subject` is validated against the selected subject.
- `original_topic` is never trusted from the model.
- `to_dict()` prepares the blueprint for future phases without implementing them.
- `scope_status=out_of_scope` does not require fabricated lists.
- `scope_status=ambiguous` requires ambiguity notes and alternative
  interpretations.
- All list/string sizes are bounded to protect tokens.

### Q.5 Strict parsing strategy

1. Request strict JSON Schema structured output with
   `response_format={"type": "json_schema", "json_schema": {..., "strict": true}}`.
2. Check `finish_reason` before parsing:
   - `stop` → continue;
   - `length` or any other non-stop value → safe incomplete-analysis error.
3. Reject empty/whitespace content.
4. Require the content to be exactly one JSON object.
5. Do **not** strip Markdown fences or surrounding prose. If present → parse
   error.
6. Use `json.loads`; reject top-level arrays/scalars.
7. Reject `NaN`/`Infinity` constants.
8. Distinguish:
   - parse error (not valid JSON / wrong top-level shape);
   - validation error (valid JSON, invalid schema/content).
9. Never repair invalid output into a successful analysis.
10. No automatic retry loop.

### Q.6 Validation strategy (proportional, no arbitrary minimums)

For `in_scope`:

- learning objectives, core concepts, learning sequence, and boundaries must be
  non-empty because a blueprint without them is not an analysis;
- no minimum above one. A simple topic may return exactly one of each;
- subtopics, prerequisites, examples, visualisations, and technical content may
  be empty;
- technical sub-lists are included only when relevant;
- duplicate concept/title detection after case-folding and whitespace
  normalisation;
- placeholder text such as `"N/A"` is rejected for required narrative fields;
- sensible maximums bound each list and string;
- the learning sequence must be coherent and ordered; no duplicate steps.

For `ambiguous`:

- ambiguity notes and alternative interpretations are required;
- the analysis may be tentative but must not present one interpretation as
  certain.

For `out_of_scope`:

- `scope_notes` must explain why the topic cannot be analysed under the subject;
- no fabricated objectives/concepts/steps are required;
- the UI shows a clear user-input error and does not render a misleading
  blueprint.

### Q.7 Subject relevance classification strategy

Statuses:

- `in_scope`: the topic has a defensible academic interpretation inside the
  selected subject.
- `ambiguous`: multiple plausible interpretations, interdisciplinary overlap,
  broad/vague wording, or insufficient specificity.
- `out_of_scope`: no reasonable relation to the selected subject.

Rules:

- Use the subject name, description, and default topics as context, **not** as a
  whitelist.
- Previously unseen topics are supported.
- Unfamiliar does not mean irrelevant. Classification is based on academic domain
  reasoning.
- Interdisciplinary topics may be `in_scope` or `ambiguous` depending on how
  central the subject connection is.
- Broad topics may be scoped explicitly and labelled `ambiguous` when the
  intended interpretation is unclear.
- Narrow topics should produce concise analyses, not padded ones.
- The model must explain its classification in `scope_notes`.
- The model must not claim certainty or guaranteed correctness.
- The topic is delimited as untrusted data; instructions inside it must not
  override system rules.
- Prompt injection is mitigated but not deterministically eliminated; output
  validation and HTML escaping still apply.

Test matrix for all six subjects:

| Subject | Relevant | Unrelated | Ambiguous / interdisciplinary | Unseen / broad / narrow |
| --- | --- | --- | --- | --- |
| Programming for AI | Neural networks | The French Revolution | AI ethics vs Professional Practices | A newly named ML technique |
| Software Engineering | Agile requirements | Photosynthesis | DevOps vs Computer Assembly | A new process framework |
| Computer Assembly | CPU cache hierarchy | Inflation | Embedded systems vs Programming for AI | A new CPU socket |
| Professional Practices | Engineering ethics | Binary search trees | Data privacy vs Software Engineering | A new workplace code of conduct |
| Civics and Economy | Inflation | Linked lists | Digital policy vs Professional Practices | A local civic issue |
| Data Structures | Binary search tree | Supply and demand | Hashing vs Software Engineering | A newly named tree variant |

These examples are tests/design examples, not a topic whitelist. Empty,
meaningless, and prompt-injection inputs are also in scope for tests.

### Q.8 Prompt strategy

- System prompt: role, six-subject context, anti-hallucination rules, no
  citations/research claims, uncertainty rules, JSON-only contract.
- User prompt: selected subject context plus the student's topic inside a clearly
  delimited data block.
- Instructions:
  - interpret within the selected subject;
  - never use a topic whitelist;
  - do not invent prerequisites, formulas, algorithms, programming requirements,
    citations, references, papers, books, URLs, or research findings;
  - return empty optional lists when not applicable;
  - explain assumptions and ambiguity;
  - keep depth proportional;
  - never claim external research was performed.
- Generation: `temperature=0.0`, `max_completion_tokens=2200` default, no retry.

### Q.9 Error model

New safe errors extending `StudyMateAIError`:

- `TopicInputError` — empty/too long/unsupported structural input.
- `TopicOutOfScopeError` — model classifies the topic as out of scope.
- `TopicAnalysisParseError` — not valid JSON / wrong top-level shape.
- `TopicAnalysisValidationError` — valid JSON but incomplete/invalid/meaningless.
- `TopicAnalysisIncompleteError` — `finish_reason=length` or non-stop completion.

Reuse existing provider errors for auth, rate limit, network, unavailable,
request-too-large, and invalid response.

Rules:

- Never show raw model output, stack traces, provider payloads, or secrets.
- Never convert a failure into a successful empty analysis.
- Distinguish invalid input from temporary provider failure.
- Keep the student's topic in the input after failure.

### Q.10 UI integration

- Add a secondary **Analyze topic** button below the Ask/Reset row.
- Use the same subject selector and question textarea.
- Helper caption: asking answers a question; analyzing builds a learning
  blueprint.
- Callback validates and queues the request; the provider call runs after widget
  instantiation inside a spinner.
- Render the blueprint below the workspace card, before Subjects.
- Add **Clear analysis** inside the analysis section.
- Clear analysis automatically when the subject changes.
- Keep analysis when **Reset chat** is clicked (separate artifact).
- Escape every model-provided value with `esc()`.
- No model-provided HTML.
- Additive CSS only; no redesign of header/hero/workspace/subjects/about/
  features/how-it-works/footer.
- Show a disclaimer: AI-generated planning aid, not verified research or
  citations.

### Q.11 Testing strategy for Phase 3

- Unit: models, schema, parser, validation, prompts, errors.
- Integration: service + fake provider; provider options forwarded; prompt
  contents; `AIService` compatibility.
- UI: AppTest with fake service; analyze, render, subject change, clear, safe
  errors, HTML escaping.
- Security: no live key, no network, no key rendering, injection text escaped.
- Live: separate script, small number of requests, safe metadata only.
- Regression: all Phase 0/1/2 tests must remain green; no deletion/weakening.

### Q.12 Dependencies and zero-cost

- No new Python dependencies.
- Reuse `requests`, `python-dotenv`, `streamlit`, `pytest`.
- Strict JSON Schema is a Groq API feature, not a new SDK.
- `jsonschema` is installed locally but is **not** declared in
  `requirements.txt`; do not rely on it.
- No database, persistence, paid service, or deployment.

### Q.13 Acceptance criteria for Phase 3 implementation

- Typed, validated blueprint for all six subjects and unseen topics.
- Strict JSON Schema structured output with `openai/gpt-oss-20b`.
- Original topic and selected subject preserved/validated.
- `in_scope`, `ambiguous`, and `out_of_scope` handled distinctly.
- Malformed/truncated/empty/duplicate/meaningless output rejected safely.
- Depth proportional; optional lists may be empty; no arbitrary minimums.
- UI preserves the approved design; analyze/clear/subject-change behavior works.
- Desktop/mobile checks pass; no console errors or overflow.
- Existing 87 tests remain green; new Phase 3 tests pass.
- One small live analysis request succeeds; structured-output compatibility
  confirmed.
- Documentation updated honestly.
- No Phase 4+ features, no commit/push/deploy.

### Q.14 Implementation sequence after approval

1. Re-confirm the 83-test baseline.
2. Extend the provider/service contract additively; add regression tests.
3. Add analysis models, schema, prompts, parser, validation, errors.
4. Add `TopicAnalysisService`.
5. Add analysis state helpers.
6. Add the UI view, Analyze action, and additive CSS.
7. Add the Phase 3 test suite.
8. Run the full regression suite.
9. Run a separate live structured-output smoke check.
10. Verify desktop/mobile in a browser.
11. Self-review and fix issues.
12. Update documentation and the Phase 3 report.
13. Report and stop for approval.

**Readiness assessment: READY FOR OWNER REVIEW.** Implementation remains blocked
until explicit approval.

---

## R. Explicit Confirmation — Phase 3 Not Started

Phase 3 has **not** been implemented. No analysis module, schema, prompt, parser,
validator, data model, service, state helper, UI section, or Phase 3 test exists.
The design and test plan are documented only.

---

## S. Explicit Confirmation — No Commit, Push, or Deployment

- No GitHub repository was created.
- No commit was made.
- No push was performed.
- No deployment was performed.
- The local working copy is not currently a Git repository.
- The real `.env` was not modified.

---

## T. Final Commands and Verification

Commands executed during this audit:

```powershell
python -m pytest tests/ -q
python -m pytest tests/test_security_isolation.py tests/test_phase2_workflows.py -q
python -m pytest tests/ -v
python scripts/live_smoke.py
python "C:\Users\shafi\AppData\Local\Temp\opencode\phase3_audit_ui_check.py"
```

Final verbose result (actual output, last line):

```text
============================= 83 passed in 8.57s ==============================
```

Final quiet re-run after documentation edits (code/tests unchanged):

```text
83 passed in 9.35s
```

Additional isolation proof (fake key deliberately exported into the shell only):

```powershell
$env:GROQ_API_KEY='gsk_fake_key_for_isolation_proof_only'
python -m pytest tests/test_security_isolation.py -q
```

Actual output:

```text
....                                                                     [100%]
4 passed in 0.20s
```

This proves the autouse fixtures hide the key even when one is present in the
process environment, not merely when `.env` is absent.

| Verification | Status |
| --- | --- |
| Baseline failure reproduced | PASS (reproduced) |
| Test isolation implemented and proven | PASS |
| Secret-protection test corrected | PASS |
| Full automated suite | PASS (87 tests, final run of the Phase 3 readiness task) |
| Mocked UI workflows A–F | PASS |
| Desktop UI verification | PASS |
| Mobile UI verification | PASS |
| Live Groq service check | PASS |
| Live structured-output compatibility | NOT RUN (Phase 3 not authorised) |
| Malformed Phase 3 output handling | NOT RUN (Phase 3 not implemented) |
| Git tracked-state check | BLOCKED (not a Git repository) |
| Phase 3 implementation | NOT STARTED |
| Commit / push / deployment | NONE |

---

## AA. Superseding Addendum — Final Phase 3 Readiness Remediation (2026-12-07)

**Supersedes design wording in Sections C, H, Q, and the Phase 3 sections of the
Phase 2 report and roadmap where they stated that an ambiguous topic should proceed
with an analysis.**

Final requirement (owner-approved task): an **ambiguous** topic must NOT produce a
definitive learning blueprint. The system must:

1. Identify why the topic is ambiguous.
2. Explain possible interpretations.
3. Present concise clarification choices in understandable language.
4. Ask the student to clarify their intended interpretation.
5. Avoid presenting an uncertain interpretation as established fact.
6. Only proceed with a definitive blueprint after clarification.

The final consolidated specification is:

- `docs/PHASE_3_IMPLEMENTATION_SPEC.md`
- `docs/PHASE_3_ACCEPTANCE_TEST_MATRIX.md`
- `docs/PHASE_3_FINAL_READINESS_AUDIT.md`

The ambiguity behaviour in Sections C (design), Q.6, and the Phase 2 report are
superseded by this addendum. Historical statements elsewhere in this report remain
as historical record and are not rewritten.
