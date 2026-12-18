# AGENTS.md — StudyMate AI Agent Instructions

This file is the persistent instruction set for every AI agent or human contributor
working on **StudyMate AI**. Read it before changing anything.

---

## 1. Project Identity

- **Name:** StudyMate AI
- **Type:** University-level academic tutor web application
- **Stack:** Python + Streamlit
- **Hosting target:** Streamlit Community Cloud (free tier)
- **Source control:** GitHub (`shafimughalp-creator`). The local working copy is
  **not currently initialised as a Git repository**; no commit, push, or
  deployment has been performed.
- **Budget:** strictly **PKR 0**. No paid plans, no billing accounts, no payment
  cards, no paid fallbacks.
- **Current phase:** Phase 0, Phase 1, and Phase 2 are complete. Phase 2 is
  **approved and closed** (owner approval recorded 2026-12-07). Phase 3
  (Intelligent Topic Analysis Engine) is at the **pre-implementation planning**
  stage and has **not** been implemented.

## 2. Scope Lock — Exactly Six Subjects

StudyMate AI supports **exactly six** subjects and nothing else. The authoritative
list lives in `config/subjects.json` and must never drift from this list:

1. Programming for AI
2. Software Engineering
3. Computer Assembly
4. Professional Practices
5. Civics and Economy
6. Data Structures

Rules:

- Never add, remove, rename, or reorder subjects without an explicit written
  instruction from the project owner.
- Never create subject-specific content, prompts, or data files for subjects
  outside this list.
- If a user asks about an out-of-scope subject, the app must decline politely and
  redirect to one of the six.

## 3. Phase Discipline

- **Phase 0** (foundation), **Phase 1** (application skeleton), and **Phase 2**
  (conversational AI tutor) are complete. Phase 2 is approved and closed; its
  implementation must be preserved.
- **Phase 3 is planning only.** Do not implement the Intelligent Topic Analysis
  Engine, its parser, its prompts, its data models, or its UI until the project
  owner gives explicit written approval of the final plan.
- Do not implement Phase 4 or later functionality (research/citations, full
  notes generation, diagrams, exports, auth, database, deployment, voice)
  prematurely.
- Owner-approved exception (2026-12-18): the project owner explicitly requested
  voice question input (Groq Whisper, free tier) and image-to-text upload
  (local Tesseract OCR). Both are now implemented in the workspace UI and
  documented in `docs/05_AI_PROVIDER_STRATEGY.md` section 9. Do not expand them
  further (for example text-to-speech or provider-side vision) without a new
  owner instruction.
- Do not skip phases. Do not claim a phase is complete unless its acceptance
  checks actually pass.
- Never fabricate test results, command output, screenshots, or benchmark numbers.

## 4. Zero-Cost Rules (Hard Constraints)

- No paid AI provider, no paid research API, no paid diagram service, no paid
  hosting.
- The only configured AI provider is **Groq Cloud Free plan**, model
  `openai/gpt-oss-20b`. There is **no automatic paid fallback** and no silent
  provider switching. `openai/gpt-oss-120b` and other providers are not
  configured.
- Never require a credit card, billing account, or prepaid balance.
- Prefer providers with a genuine permanent free tier. Do not treat a time-limited
  trial as "free" (for example, Cerebras only offers a short trial credit after a
  verified payment method — it is excluded as a mandatory provider).
- Every external dependency must be documented in
  `docs/05_AI_PROVIDER_STRATEGY.md` or `docs/06_RESEARCH_APIS.md` with its free
  limits and constraints.

## 5. Secrets and Credentials

- **Never** commit API keys, tokens, passwords, or `.env` / `secrets.toml` files.
- Local development uses `.env` (git-ignored). Deployment uses Streamlit
  `st.secrets` / `secrets.toml` (git-ignored).
- `.env.example` may contain **empty placeholders only**.
- Never print tokens to logs, terminal output, documentation, or chat.
- Never store a real key in a test fixture.
- Automated tests must run **without** a real key and **without** outbound
  network access. `tests/conftest.py` enforces this with autouse fixtures that
  hide `GROQ_API_KEY` and block requests/socket connections.
- Live provider checks are separated from pytest and run only through a
  controlled script such as `scripts/live_smoke.py`, which prints safe metadata
  only.
- If a secret is exposed, stop, tell the project owner, and rotate the key.

## 6. GitHub Rules

- Account: `shafimughalp-creator`.
- Phase 0 is **read-only** on GitHub: do not create, modify, push, rename, or
  delete repositories, and do not create GitHub Actions workflows.
- Before any future write action, confirm the target repository and branch with
  the project owner.
- Use a single `main` branch plus short-lived feature branches after Phase 0.

## 7. Code and Quality Standards

- Python code lives under `src/studymate/`.
- Keep modules small, typed where practical, and documented with docstrings.
- All new logic must ship with tests under `tests/`.
- Run the full test suite before claiming work is done:

  ```powershell
  python -m pytest tests/ -v
  ```

- Never delete unrelated projects or files. This project lives in its own
  directory (`StudyMate_AI/`).

## 8. Documentation Standards

- Every architectural or provider decision is recorded in `docs/`.
- Update the relevant doc in the same change that alters the behavior.
- Cite sources with URLs where the claim is about an external service.
- Keep `docs/PHASE_0_REPORT.md` as the current source of truth for Phase 0
  status.

## 9. Definition of Done (Phase 0, historical)

Phase 0 is done only when:

- All required root files and all 19 docs files exist.
- `config/subjects.json` contains exactly the six approved subjects.
- The pytest foundation suite passes with real output.
- No secrets are present anywhere in the tree.
- `docs/PHASE_0_REPORT.md` contains sections A–V and requests explicit Phase 1
  approval.

## 10. Communication

- Be precise about what was actually run versus what is planned.
- Report blockers honestly.
- Stop at the end of each phase and ask for approval before proceeding.
