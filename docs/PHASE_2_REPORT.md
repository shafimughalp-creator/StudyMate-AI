# Phase 2 Report — AI Model Integration

**Project:** StudyMate AI  
**Phase:** 2 (AI model integration / conversational intelligence only)  
**Date:** 2026-12-07  
**Status:** **APPROVED and COMPLETED** (explicit owner approval recorded 2026-12-07)

## A. What Was Built

Phase 2 adds real AI-powered conversational tutoring to the existing Phase 1 shell, while preserving the approved visual design and the six-subject scope.

Built in this phase:
- Modular AI integration package: `src/studymate/ai/` (provider base interface, Groq provider, provider factory, AI service, prompts, safe AI errors).
- Secure config handling: `src/studymate/config/settings.py` reads `GROQ_API_KEY` from environment / local `.env` (via `python-dotenv`) or Streamlit secrets when available. No keys are hardcoded or logged.
- Real chat flow in existing workspace UI: question input, AI response, conversation history, follow-up questions, reset chat, loading spinner, safe error messages.
- Session-state conversation management: message history, request counter, subject-change reset (prevents mixed-subject context).
- Usage/cost safeguards: max input chars, history trimming, context char budget, max completion tokens, per-session local request cap, provider timeout.
- Privacy disclosure in UI: user is told input is sent to the configured AI provider; no sensitive secrets should be entered.

Not built (intentionally deferred):
- No automatic research/source discovery/citation generation.
- No full study-notes package generator.
- No diagrams, formula/diagram rendering engines beyond normal text.
- No math/code verification engines.
- No PDF/DOCX export.
- No database/auth/deployment/voice/GitHub push.

## B. Files Created

- `src/studymate/ai/__init__.py`
- `src/studymate/ai/base.py`
- `src/studymate/ai/errors.py`
- `src/studymate/ai/prompts.py`
- `src/studymate/ai/provider_factory.py`
- `src/studymate/ai/service.py`
- `src/studymate/ai/providers/__init__.py`
- `src/studymate/ai/providers/groq_provider.py`
- `src/studymate/config/settings.py`
- `tests/test_phase2_ai_service.py`
- `tests/test_phase2_provider.py`
- `tests/test_phase2_settings.py`
- `tests/test_phase2_factory.py`
- `docs/PHASE_2_REPORT.md`

## C. Files Modified

- `app.py` (Phase 2 entry-point doc/status text; same structure)
- `src/studymate/ui/layout.py` (replaced static demo workspace with real AI chat workspace; kept approved layout/sections)
- `src/studymate/state/session.py` (conversation history, request counter, safe submit/reset/error handling, subject-change reset)
- `src/studymate/utils/errors.py` (safe error text redaction)
- `assets/styles/main.css` (chat/status styling additions, no redesign)
- `.env.example` (safe placeholders for Groq + app safeguards)
- `README.md` (Phase 2 status/run instructions)
- `docs/17_ROADMAP.md` (Phase 2 marked APPROVED / COMPLETED; Phase 3 blocked)
- `docs/PHASE_GATES.md` (Phase 2 APPROVED / COMPLETED; Phase 3 blocked pending new approval)
- `tests/test_phase1_state.py` (updated for conversation-state behavior + subject-change reset)
- `tests/test_phase1_ui.py` (updated for real chat UI controls; no static demo assertions)

## D. AI Provider Chosen

**Chosen provider:** Groq Cloud (Groq API) — **Free plan**.

**Why this is suitable (verified from official Groq docs):**
- Groq docs state "Groq offers a Free plan so everyone can explore our platform with zero cost." (Quickstart)
- Groq API Reference states "Authentication: API Key ... required for all endpoints. Get your free API key at [console.groq.com/keys](https://console.groq.com/keys) - no credit card required."
- Rate Limits page shows "Free Plan Limits" and "Developer Plan Limits"; free limits are published (no billing setup indicated for Free plan). The app uses the free plan only and makes no paid/upgraded calls.
- OpenAI-compatible endpoint is available (`https://api.groq.com/openai/v1/chat/completions`), which fits a simple, modular Python `requests` integration.
- Python SDK exists (`groq`), but this phase used `requests` to avoid adding dependencies; SDK can be adopted later if desired.

**Official docs reviewed (current):**
- https://console.groq.com/docs/quickstart
- https://console.groq.com/docs/api-reference
- https://console.groq.com/docs/openai
- https://console.groq.com/docs/rate-limits
- https://console.groq.com/docs/models
- https://console.groq.com/docs/your-data
- https://console.groq.com/docs/developer-quickstart (notes Groq SDK option)

## E. Model Chosen

**Default model:** `openai/gpt-oss-20b` (Groq production model).

**Why:**
- Appears in Groq Free Plan limits table (usable on free tier): 30 RPM, 1K RPD, 8K TPM, 200K TPD (per Groq Rate Limits page, checked 2026-12-07).
- Production model (not preview) with strong general instruction/reasoning capability for tutoring explanations.
- Conservative default for zero-cost use; users can override with `GROQ_MODEL` if they want a different free-plan model.

**Also observed as free-plan option:** `openai/gpt-oss-120b` has same published free-plan RPM/RPD/TPM/TPD category on the limits table; kept non-default to be conservative. `llama-3.1-8b-instant` is listed as production on Models page but was not shown in the Free Plan limits table snippet used for final selection; therefore not chosen as default.

## F. Why It Is Zero-Cost / Limits / Constraints

**Zero-cost basis:**
- Groq Free plan (no credit card required per API reference; "zero cost" per quickstart).
- No paid fallback provider/model is implemented.
- No billing-required features used.

**Important limits/constraints (must be respected):**
- Groq Free plan rate limits apply (model-specific). For `openai/gpt-oss-20b`: 30 RPM, 1K RPD, 8K TPM, 200K TPD (Groq rate limits page).
- Rate limits can change; app handles 429/rate-limit errors with a friendly retry message.
- Free service may have availability/latency variability.
- App adds local safeguards (input length, history/context trimming, per-session request cap) to reduce accidental quota burn; these do not replace provider limits.

## G. Environment Variable / Setup Instructions

1. Install deps:
   ```powershell
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` locally (do not commit `.env`).
3. Set:
   ```env
   GROQ_API_KEY=your_free_groq_key_here
   ```
   Optional:
   ```env
   GROQ_MODEL=openai/gpt-oss-20b
   STUDYMATE_AI_PROVIDER=groq
   ```
4. Run:
   ```powershell
   streamlit run app.py
   ```

Security notes:
- Never paste API keys into chat.
- Never commit `.env` / secrets.
- The app reads env/secrets and does not log key values.

## H. Privacy / Data-Handling Notes

- User questions and conversation context are sent to Groq when AI response generation is requested.
- The UI shows a privacy note telling users not to submit secrets/sensitive personal data.
- Groq "Your Data" docs (reviewed) state: by default Groq does not retain customer data for inference requests, but data may be retained in limited cases (e.g., features requiring retention, or temporary logs for reliability/abuse monitoring up to 30 days unless legally required longer); Zero Data Retention (ZDR) controls are available in Groq settings. Users should review Groq's current policy before using sensitive content.
- StudyMate AI itself does not add a database or store conversations persistently in this phase; state is in Streamlit session state.

## I. Test Results

### Automated tests run (actual)

- `python -m pytest tests/ -v` → **65 passed in 4.74s** (final verification run, 2026-12-07)
- Earlier run in this phase: `64 passed in 5.60s` after settings/factory tests.
- Prior run in this phase also passed: `58 passed` before adding settings/factory tests and after state/UI updates; then fixed a BOM/placeholder `.env.example` issue caught by Phase 0 test.

### What passed
- Phase 0 foundation/regression checks (including `.env.example` placeholder safety).
- Phase 1 config/scope guard tests.
- Phase 1/2 session-state tests (conversation history, validation, reset, follow-up context, local request cap, independent sessions, subject-change reset).
- Phase 2 provider tests (mocked HTTP): missing config, success parsing, auth error, rate-limit error, server unavailable, empty/invalid response handling.
- Phase 2 AI service tests (mocked provider): system prompt + subject context + history assembly, trimming, provider call.
- Phase 2 settings/factory tests (defaults, missing key, unknown provider rejection).
- Phase 2 UI AppTest checks: app loads, 6 subjects present, empty-question validation, reset behavior, no static demo labels.

### What was not tested (and why)
- **Real live Groq API call from this app was NOT executed.** Reason: no `GROQ_API_KEY` is configured in the local environment and keys must not be shared in chat. Live-call testing is blocked until the user configures a local key.
- Real browser/manual visual smoke test for the updated chat flow was not re-run in this phase (only automated AppTest + code-level checks were run). Phase 1 visual smoke was previously validated.

## J. Bugs Found and Fixed

1. **`.env.example` BOM broke Phase 0 placeholder test** (`Malformed env line` due to UTF-8 BOM) after file write.  
   - Fix: rewrote `.env.example` as UTF-8 without BOM.
2. **Phase 0 placeholder test rejected non-empty `GROQ_MODEL` example value**.  
   - Fix: kept `.env.example` values empty (placeholders only) and set safe defaults in code (`openai/gpt-oss-20b`).
3. **`python-dotenv` import risk in environments where not installed** (test collection initially failed when module missing in one run context).  
   - Fix: made `load_dotenv` import optional in `settings.py` with safe fallback to environment/Streamlit secrets.
4. **Subject-change context mixing risk** (conversation could carry over to a different subject).  
   - Fix: reset messages/topic/error/request counter when selected subject changes.

## K. Exact Files/Areas Still Blocked

- Real end-to-end live AI response test (blocked until user sets local `GROQ_API_KEY`).
- Any feature outside Phase 2 scope (research/citations, study-note packaging, diagrams, math/code verification, exports, DB/auth/deploy/voice) remains blocked by phase gate.
- Provider free-tier availability/limits may change externally; re-verify before production-like use.

## L. Confirmation No Secrets / No Deployment / No Push Were Performed

- No API keys were requested, created, pasted, stored in repo files, or committed.
- No `.env` was created.
- No deployment was performed.
- No GitHub repo creation and no `git push` were performed.
- No paid services were enabled.

## M. Recommended Next Step

**Phase 3 (after owner approval):** subject-scoped tutoring intelligence improvements (strict subject-behavior rules, response modes/formatting, better answer structuring) while still using the existing free provider and no research/citation engine yet.

## N. Owner Approval Record and Phase 3 Gate

**Phase 2 approval recorded (2026-12-07):** The project owner explicitly stated: “I officially approve and close StudyMate AI Phase 2.”

**Phase 3 status:** **NOT APPROVED and NOT STARTED**. A new explicit owner approval is required before Phase 3 begins.

---

## O. Phase 2 Final Verification (2026-12-07)

This section records the additional verification requested after Phase 2 implementation. No Phase 3 work was started.

### O.1 Real Groq API smoke test — BLOCKED (no local key present)

Checks actually run:
- Checked process/user/machine environment variables: `GROQ_API_KEY` was not present.
- Checked for a local `.env` file: absent.
- Checked for `.streamlit/secrets.toml`: absent.
- Loaded `AISettings` through the real secure config path and printed only non-sensitive status:
  - `provider=groq`
  - `model=openai/gpt-oss-20b`
  - `key=missing`
  - `has_key=False`
- Ran a guarded smoke-test script that would call `GET /openai/v1/models` and a small chat-completion request only if a key were present. It exited with `BLOCKED=no_api_key_configured` before any network call.

Results:
- **API key loaded securely:** the secure loading mechanism was exercised, but no real key was available to load. The key was not requested, displayed, logged, or stored in chat/repo/files.
- **Selected model available to account:** **NOT VERIFIED** (requires a configured Groq account/key). Public Groq docs list `openai/gpt-oss-20b` on the Free Plan, but account-specific availability was not checked.
- **Real chat-completion request:** **NOT EXECUTED** (no key). No usage was consumed.
- **Genuine AI response / subject context / follow-up context:** **NOT VERIFIED live**. These are covered only by mocked unit/service tests (`tests/test_phase2_ai_service.py`, `tests/test_phase2_provider.py`).
- **API error handling:** mocked tests passed for auth failure, rate limit/quota, server unavailable, and empty response. In the browser, the missing-configuration error was displayed correctly and safely.
- **Free plan / no billing confirmation:** official Groq docs still show a Free plan with published free limits and no credit card required for a free API key. No billing/payment activation flow was triggered. No paid provider or paid fallback exists in code.

Blocker:
- To complete these live checks, the project owner must configure `GROQ_API_KEY` locally in `.env` or Streamlit secrets and then request this verification again. The key must not be pasted into chat.

### O.2 Fresh browser visual verification — PASS (with live-AI display blocked)

Launched the real app with `python -m streamlit run app.py --server.headless true --server.port 8503` and used browser automation against `http://localhost:8503`.

Browser-tool checks at the default browser viewport:
- Application loaded; title: `StudyMate AI - University-Level Academic Tutor`.
- Approved structure present: sticky header container, hero, "Study workspace", six subject cards, About, Planned capabilities, How it works, footer.
- Status banner correctly showed `AI not configured / Add GROQ_API_KEY to a local .env file, then restart the app.`
- Privacy note, subject selector, chat textarea, Ask StudyMate AI button, and Reset chat button were present.
- Console errors: none.

Interaction checks:
- Entered a small question and clicked Ask StudyMate AI:
  - Initially exposed a real bug: a generic "Something went wrong..." error caused by `StreamlitWidgetAlreadyInstantiatedError` when `sm_topic` was cleared after the textarea widget was instantiated.
  - After the fix (see O.4), the user message appeared in conversation history, the input cleared, and the safe configuration error appeared. No generic app error and no console errors.
- Changed the subject from Programming for AI to Data Structures via the subject combobox:
  - Selected subject updated correctly.
  - Prior conversation was cleared, confirming subject-context isolation.
- Reset chat after adding another question:
  - Conversation and error cleared; selected subject remained Data Structures.
- Real AI response display: **NOT VERIFIABLE** without a local key. The UI path is implemented, but no live answer was rendered.

Playwright viewport checks:
- Desktop 1440×900:
  - `scrollWidth=1440`, `innerWidth=1440` → no horizontal overflow.
  - Subject grid: 3 columns; feature grid: 4 columns; hero: 2 columns; 6 subject cards.
  - Chat textarea, Ask/Reset buttons, and footer present.
  - Header container computed `position: sticky`.
  - Console/page errors: none.
- Mobile 390×844:
  - `scrollWidth=390`, `innerWidth=390` → no horizontal overflow.
  - Subject grid, feature grid, and hero each collapsed to 1 column; 6 subject cards.
  - Chat textarea, Ask/Reset buttons, and footer present.
  - Console/page errors: none.

Comparison to approved prototype:
- No redesign was performed. The app reuses `assets/styles/main.css`, which preserves the approved prototype structure and selectors. Only additive chat/status styles were added in Phase 2.
- The approved sections and six-subject layout were present at both desktop and mobile sizes.

### O.3 Regression verification — PASS

Command: `python -m pytest tests/ -v`

Result: **65 passed in 4.74s**, including:
- All Phase 0/Phase 1 regression tests.
- The new regression test `test_valid_question_does_not_raise_widget_state_exception`.
- All Phase 2 provider/service/settings/factory/UI tests.

### O.4 Problems found and corrected during final verification

1. **Valid question submission raised `StreamlitWidgetAlreadyInstantiatedError`**:
   - Cause: `submit_question()` assigned `st.session_state["sm_topic"] = ""` after the `st.text_area` widget with that key had already been instantiated in the same Streamlit run.
   - Browser symptom: generic "Something went wrong while loading this part of StudyMate AI" error instead of the intended provider-status message.
   - Fix: moved submission into the Ask button's `on_click` callback (which runs before widget instantiation), added `PENDING_SUBJECT_KEY` to carry the validated subject, and used `st.session_state.pop(PENDING_SUBJECT_KEY, None)` after the widgets are created.
   - Files changed: `src/studymate/state/session.py`, `src/studymate/ui/layout.py`.
   - Regression test added: `tests/test_phase1_ui.py::test_valid_question_does_not_raise_widget_state_exception`.

2. **No other visual/console/layout problem was found** in the fresh browser checks after the fix.

### O.5 Final verification status (at time of that check)

- Real live AI smoke test: **BLOCKED** — no local Groq API key configured at that time.
- Browser visual/functional verification: **PASS** except live AI response rendering, which was blocked by the same missing key.
- Regression suite: **PASS** — 65 tests.
- Phase 3: **NOT STARTED**. Waiting for explicit owner approval.

---

## P. Real Groq API Connection Test (after local key configured)

Performed after the owner saved `GROQ_API_KEY` in the local root `.env`. No key was printed, logged, or stored in any report/test artifact.

### P.1 Secret protection check — PASS

- `.env` exists locally.
- `.gitignore` contains exact `.env` and `.env.*` exclusion rules, with `!.env.example` retained as a safe template.
- The project directory is **not currently a Git repository** (`git_repo=False`), so `.env` is not tracked by Git. If Git is initialized later, the existing ignore rules will exclude `.env`.

### P.2 Test setup — PASS

- The declared dependency `python-dotenv==1.1.1` was not installed in this local interpreter, so it was installed from the already-pinned `requirements.txt` entry. No source/architecture files were changed.
- The test used the project's existing config and service path:
  - `load_ai_settings()`
  - `AIService(settings=settings)`
  - `AIService.generate_reply(...)`
- Masked status output only:
  - `provider=groq`
  - `model=openai/gpt-oss-20b`
  - `key_status=configured`
  - `key_configured=True`
  - `service_provider=groq`
  - `service_model=openai/gpt-oss-20b`

### P.3 One small live request — SUCCESS

Request:
- One chat-completion request through `AIService`.
- Subject context: `Data Structures`.
- User message: `In one short sentence, what is a stack in data structures?`

Result:
- `RESULT=SUCCESS`
- `response_provider=groq`
- `response_model=openai/gpt-oss-20b`
- `finish_reason=stop`
- Usage returned: `prompt_tokens=389`, `completion_tokens=66`, `total_tokens=455`
- A valid, non-empty assistant response was received; `AIService` would have raised an error for empty text before reporting success.

HTTP/API errors:
- None. No authentication error, no rate-limit/quota error, no paid-activation/billing error, and no provider-unavailable error.

Local output-only issue:
- After the successful API result was printed, the temporary smoke-test script hit a Windows console `UnicodeEncodeError` while attempting to print the response preview. This occurred after `RESULT=SUCCESS` and did not affect the API request/response. No second API request was made.

### P.4 Final live-test status

- Real Groq connection: **SUCCESS**
- Configured model availability: **CONFIRMED** (`openai/gpt-oss-20b` returned the response)
- Valid AI response: **RECEIVED**
- HTTP/API errors: **NONE**
- `.env` Git protection: **PASS**
- Phase 3: **NOT STARTED**. No GitHub push or deployment performed.

---

## Q. Phase 2 Approval and Closure (final)

- **Approval:** The owner explicitly approved and closed Phase 2 on 2026-12-07: “I officially approve and close StudyMate AI Phase 2.”
- **Phase status:** **APPROVED / COMPLETED / CLOSED**.
- **Preserved:** Phase 2 implementation, final verification evidence, successful live Groq API test, browser verification, and regression result remain unchanged.
- **Phase 3:** **NOT STARTED**; requires a new explicit owner approval.
- **Repository actions:** No commit, push, or deployment was performed.
- **Documentation-only closeout changes:** `docs/PHASE_GATES.md`, `docs/17_ROADMAP.md`, `docs/PHASE_2_REPORT.md`, and `README.md` status text.

---

## R. Post-Closure Foundation Audit (2026-12-07)

A five-issue audit was performed after Phase 2 closure. It did not start Phase 3
and did not change Phase 2 behavior.

- Test isolation hardened: pytest now hides the real `GROQ_API_KEY`, disables
  `.env` reloading, and blocks outbound requests/socket connections.
- The Phase 0 secret-file check now verifies `.gitignore` protection instead of
  requiring `.env` to be absent.
- The Phase 1 UI test no longer depends on a live key and passes offline.
- New UI workflow tests cover first question, follow-up context, subject
  switching, reset, validation, safe provider errors, and key non-disclosure
  using a fake AI service.
- Current regression: `python -m pytest tests/ -q` → **87 passed** (final Phase 3 readiness run, 2026-12-07). See `docs/PHASE_3_FINAL_READINESS_AUDIT.md`.
- One controlled live Groq request succeeded through `scripts/live_smoke.py`
  (`openai/gpt-oss-20b`, `finish_reason=stop`, 463 total tokens).
- Phase 3 remains **NOT STARTED**; see
  `docs/PHASE_3_PRE_IMPLEMENTATION_AUDIT.md`.
