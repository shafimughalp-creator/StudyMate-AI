# StudyMate AI

A university-level academic tutor built with Python and Streamlit, covering
**exactly six** subjects. Designed to run at **PKR 0** using free tiers only.

> **Status: Phase 2 — APPROVED, COMPLETED, and CLOSED (owner approval recorded 2026-12-07).**
> The approved visual prototype is preserved. Real Groq free-tier conversational AI is wired through a modular provider layer.
> No research/citations, study-notes package, diagrams, exports, database, auth, deployment, voice, or paid fallback.
> Phase 3 (Intelligent Topic Analysis Engine) has **not** started. A pre-implementation audit and corrected technical plan are complete; implementation requires explicit owner approval.

## Subjects

1. Programming for AI
2. Software Engineering
3. Computer Assembly
4. Professional Practices
5. Civics and Economy
6. Data Structures

The canonical list is `config/subjects.json` (loaded/validated by `src/studymate/config/subjects.py`).

## What Phase 1 Delivers

- Real Streamlit application entry point: `app.py`.
- Approved prototype design preserved (layout/CSS) via `src/studymate/ui/*` and `assets/styles/main.css`.
- Subject configuration loader + validation (exactly six approved subjects, schema/uniqueness checks).
- Structural scope/input guard (approved subject + non-empty/bounded topic; no topic whitelist; semantic relevance deferred).
- Streamlit session-state management (subject/topic/validation/messages/reset across reruns).
- Honest scope/status behavior (no fake research/citations/exports).

## What Phase 2 Delivers

- Modular AI layer: `src/studymate/ai/` (base interface, provider factory, Groq provider, service, prompts, AI errors).
- Verified free provider integration: **Groq Cloud Free plan** via `POST /openai/v1/chat/completions` (OpenAI-compatible), using `requests` (no paid fallback).
- Default model: `openai/gpt-oss-20b` (overridable with `GROQ_MODEL`).
- Secure config: reads `GROQ_API_KEY` from environment / local `.env` (loaded by `python-dotenv`) or Streamlit secrets; key is never logged or hardcoded.
- Real conversational chat in the existing workspace UI (conversation history, follow-ups, reset, loading state).
- Safety/limits: input length cap, history/context trimming, local per-session request cap, timeout + friendly errors for auth/rate-limit/quota/network/provider failures.
- No provider-status or privacy-warning banners in the student UI; no fake citations/research claims.

## What Phase 3 Delivers (Intelligent Topic Analysis)

- Explicit **Analyze topic** action in the workspace; chat behavior is unchanged.
- Subject-aware classification into `in_scope`, `ambiguous` (clarification required, no blueprint), or `out_of_scope` (explanation only).
- Strict JSON Schema structured output (Gate 1 verified live), strict parsing, and local semantic validation under `src/studymate/analysis/`.
- Typed learning blueprint: interpreted topic, academic scope, objectives, core concepts, ordered learning sequence, depth, boundaries, prerequisites, examples, exam focus, assumptions; proportional and anti-fabrication rules.
- Safe session-state workflow: clear analysis, subject-change clearing, clarification continuation, and chat reset preserving the analysis.
- All rendering escaped (`esc()`); no model-generated HTML.

## Run Locally (Phase 2)

1. Install dependencies:
   - `pip install -r requirements.txt`
2. Create a local `.env` from `.env.example` and set `GROQ_API_KEY=` (do not commit `.env`).
3. Run:
   - `streamlit run app.py`

Without `GROQ_API_KEY`, the app still loads and validates scope, but AI responses are blocked with a safe configuration message.

## Repository Layout (key paths)

```
StudyMate_AI/
├── app.py                         # Streamlit entry point (Phase 2)
├── config/subjects.json           # Canonical 6 subjects
├── assets/styles/main.css         # Approved design CSS (from prototype)
├── prototype/                     # Approved visual prototype (reference, preserved)
├── scripts/live_smoke.py          # Explicit, non-pytest live Groq check
├── src/studymate/
│   ├── ai/                        # Provider protocol, Groq adapter, service, prompts
│   ├── config/subjects.py         # Config loader/validation
│   ├── config/settings.py         # AI settings + secret resolution
│   ├── validation/scope_guard.py  # Structural subject/topic validation
│   ├── state/session.py           # Session-state helpers
│   ├── ui/layout.py               # Page composition + chat workspace
│   ├── ui/components.py           # HTML/component helpers
│   └── utils/                     # Paths/errors helpers
├── tests/                         # Phase 0/1/2 pytest suites + isolation tests
└── docs/                          # Phase docs/reports/gates/roadmap
```

> The local working copy is not currently a Git repository. If Git is initialised later, `.gitignore` already excludes `.env`, `.env.*`, `secrets.toml`, and `.streamlit/secrets.toml`, while keeping `.env.example`.

## Setup (Local)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env  # then add your own GROQ_API_KEY locally
```

## Run the Phase 2 App

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run app.py
```

## Run the Prototype (reference only)

```powershell
streamlit run prototype/app.py
```

## What Phase 4 Delivers (Automatic Academic Research)

- Research for a completed in-scope Phase 3 blueprint, in `src/studymate/research/`.
- Free keyless source discovery via OpenAlex, Crossref, and arXiv (metadata and abstracts only).
- Normalization and de-duplication by DOI/URL/title, with per-provider failure containment.
- Transparent metadata-based credibility rubric, weighted blueprint relevance filtering, and deterministic verbatim-evidence extraction.
- Source-attributed findings, blueprint-shaped research sections, coverage, gaps, and limitations, validated before display.
- Explicit `--live` guards on live scripts; dry runs send nothing.

## What Phase 5 Delivers (Study Notes)

- Complete study notes from a validated blueprint plus research, in `src/studymate/notes/`.
- Introduction, objectives, prerequisites, grouped concept sections, key points, examples, formulas, complexity notes, and references actually cited.
- Exactly 7 FAQs (two-sentence answers) and exactly 10 viva questions.
- Deterministic DOT diagrams rendered with `st.graphviz_chart`.
- Strict structural and attribution validation, bounded AI request budget, and a temporary-session disclosure.

## Running Tests

```powershell
python -m pytest tests/ -v
```

The pytest suite is hermetic: it hides any real `GROQ_API_KEY` and blocks
outbound network access, even when a local `.env` exists. There are three clearly
separated modes:

1. **Offline tests** (`python -m pytest tests/ -v`): mocked, no credentials, no network.
2. **Dry run** (default for every live script): prints the provider, model, purpose,
   and scenarios but sends nothing.
3. **Explicit live run**: requires the deliberate `--live` flag.

```powershell
python scripts/live_smoke.py            # dry run: no network
python scripts/live_smoke.py --live     # one small live request
```

The live script makes one small request and prints only safe metadata (provider,
model, finish reason, token counts, pass/fail). It never prints the key or raw
model text.

## Environment Notes (verified locally)

| Tool      | Version verified |
| --------- | ---------------- |
| Python    | 3.14.7 (local)   |
| Streamlit | 1.67.0           |
| pytest    | 9.2.0            |
| git       | 2.56.0           |

> **Deployment risk:** Streamlit Community Cloud requires a released, security-supported Python version. Local 3.14.7 may not yet be supported on Cloud. This is tracked in `docs/13_DEPLOYMENT_PLAN.md`.

## Secrets

- Never commit `.env` or `secrets.toml`.
- `.env.example` contains empty placeholders only.
- The real `.env` is local and private; it is not read, printed, or modified by tests or reports.
- The only configured provider is Groq (`openai/gpt-oss-20b`); there is no paid fallback.

## Documentation

- `docs/PHASE_0_REPORT.md` — Phase 0 foundation report.
- `docs/PHASE_1_REPORT.md` — Phase 1 implementation/test report (historical).
- `docs/PHASE_2_REPORT.md` — Phase 2 implementation, live-test, and closure report.
- `docs/PHASE_3_PRE_IMPLEMENTATION_AUDIT.md` — Phase 3 pre-implementation audit and corrected plan.
- `docs/PHASE_3_FINAL_READINESS_AUDIT.md` — final Phase 3 readiness audit and independent quality gate.
- `docs/PHASE_3_IMPLEMENTATION_SPEC.md` — final consolidated Phase 3 implementation specification.
- `docs/PHASE_3_ACCEPTANCE_TEST_MATRIX.md` — final Phase 3 acceptance test matrix.
- `docs/PHASE_GATES.md` — phase approval status.
- `docs/17_ROADMAP.md` — roadmap.

## License

Private academic project. All rights reserved by the project owner.

