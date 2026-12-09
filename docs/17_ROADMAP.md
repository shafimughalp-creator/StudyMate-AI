# 17 - Roadmap

**Status:** Phase 2 **APPROVED and COMPLETED**; Phase 3 **IMPLEMENTED LOCALLY** and **READY FOR OWNER REVIEW** (not yet approved/closed); Phase 4+ **BLOCKED**  
**Last updated:** 2026-12-07

Each phase requires explicit owner approval before it starts.

## Phase 0 - Foundation (complete)

- Project skeleton and package layout.
- `config/subjects.json` with the six subjects.
- Documentation set.
- 17-check pytest foundation suite.
- Phase 0 report with sections A-V.
- **Gate:** complete; Phase 1 subsequently requested by the owner.

## Phase 1 - Core Skeleton & Scope Guard (implemented; Phase 2 later requested by owner)

- Config loader for subjects (`src/studymate/config/subjects.py`).
- Structural scope/input guard (`src/studymate/validation/scope_guard.py`) - no topic whitelist.
- Streamlit app shell with approved prototype design (`app.py`, `src/studymate/ui/*`, `assets/styles/main.css`).
- Session state basics (`src/studymate/state/session.py`).
- Tests for config loading, scope, state, and Streamlit AppTest smoke.
- **Historical gate:** owner approval was required before Phase 2; Phase 2 was later requested and is now closed/approved.

## Phase 2 - AI Tutor Core (APPROVED / COMPLETED)

- **Owner approval recorded (2026-12-07):** “I officially approve and close StudyMate AI Phase 2.”
- Modular provider architecture (`src/studymate/ai/*`) with Groq Free plan adapter.
- Configured model: `openai/gpt-oss-20b`.
- Secure `GROQ_API_KEY` loading from `.env` / Streamlit secrets; no keys committed.
- Real conversational tutoring in the approved UI: history, follow-ups, reset, status, privacy note.
- Input/context limits, timeout, and safe error handling; no paid fallback.
- Mocked provider/service/UI tests plus fresh browser verification.
- Real live Groq API test succeeded (report section P).
- Final regression: `87 passed`.
- **Gate:** closed/approved; preserve implementation.

## Phase 3 - Intelligent Topic Analysis Engine (implemented locally; ready for owner review)

- Explicit "Analyze topic" action beside the existing chat flow (chat behavior unchanged).
- Subject-aware topic interpretation for the selected one of the six subjects.
- Three-way relevance status: `in_scope`, `ambiguous`, `out_of_scope`.
- **Ambiguity workflow:** when `ambiguous`, no definitive blueprint is produced;
  clarification question + bounded interpretations are shown; a single follow-up
  analysis may proceed after student clarification; no automatic loop. Final spec:
  `docs/PHASE_3_IMPLEMENTATION_SPEC.md`; tests: `docs/PHASE_3_ACCEPTANCE_TEST_MATRIX.md`.
- Dynamic subtopic discovery, core concepts, prerequisites (when genuinely needed), and a logical learning sequence.
- Proportional academic depth and exam focus; examples/visualisations only when useful.
- Typed, machine-readable blueprint that preserves the student's original topic.
- Strict JSON Schema structured output, then local parsing/validation of untrusted model output.
- No topic whitelist; previously unseen topics are supported.
- No research, citations, full notes, diagrams, exports, auth, database, or deployment.
- **Status:** implemented 2026-12-07 (`src/studymate/analysis/`, `src/studymate/ui/analysis_section.py`); Gate 1 live structured output passed; final 13-requirement acceptance verified 2026-12-08 with real Groq requests; regression `186 passed`; report `docs/PHASE_3_REPORT.md`.
- **Gate:** owner review and explicit approval required to close Phase 3; Phase 4 remains blocked.

## Phase 4 - Research Grounding (blocked)

- Clients for OpenAlex, Crossref, arXiv, Semantic Scholar, Open Library.
- Normalized `Reference` model.
- Citations in answers.
- Polite headers, caching, retries.

## Phase 5 - Diagrams (blocked)

- Graphviz integration and syntax validation.
- Mermaid support and text fallback.
- Diagram rendering in the UI.

## Phase 6 - Document Export (blocked)

- DOCX export via python-docx.
- PDF export (ReportLab or print-to-PDF).
- Download buttons and fallbacks.

## Phase 7 - UI/UX Polish (blocked)

- Refined layout, accessibility, responsive design.
- Provider status and quota hints.
- Error and empty states.

## Phase 8 - Hardening (blocked)

- Security review, dependency audit.
- Performance and memory tuning.
- Broader tests.

## Phase 9 - Documentation & Release Prep (blocked)

- Final user and developer docs.
- Release notes and tags.
- Pre-deployment checklist.

## Phase 10 - Deployment (blocked)

- Confirm Cloud-supported Python version.
- Deploy to Streamlit Community Cloud.
- Configure `st.secrets`.
- Live smoke tests and monitoring.

## Standing Rules

- Zero cost at every phase.
- Exactly six subjects.
- No secrets in the repo.
- Tests green before merge.
- Stop and ask for approval at each gate.
