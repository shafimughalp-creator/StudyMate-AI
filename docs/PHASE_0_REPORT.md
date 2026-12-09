# Phase 0 Report — StudyMate AI Foundation

**Project:** StudyMate AI  
**Phase:** 0 — Foundation  
**Date:** 2026-12-07  
**Author:** AI build agent (OpenCode)  
**Status:** Historical Phase 0 report. Phase 0, Phase 1, and Phase 2 are now complete; Phase 2 is approved and closed. Phase 3 is planning only and has not been implemented.

> **Current-state note (2026-12-07):** Provider and phase statements below describe the Phase 0 research baseline only. The implemented app uses **Groq Cloud Free** (`openai/gpt-oss-20b`) with **no** provider chain, no fallback, and no Gemini/OpenRouter integration. See `docs/05_AI_PROVIDER_STRATEGY.md`, `docs/03_ARCHITECTURE.md`, and `docs/PHASE_3_PRE_IMPLEMENTATION_AUDIT.md` for the current state.

---

## A. Executive Summary

Phase 0 established the complete foundation for StudyMate AI: a fresh project
directory, the six-subject configuration, all required root files, 19 documentation
files, an importable Python package marker, and a real 17-check pytest foundation
suite.

No tutoring features, AI calls, research calls, diagram rendering, document
export, or deployment were implemented. No GitHub repository was created or
modified. No secrets were stored. The project ran at PKR 0.

Phase 1 has **not** started. Explicit owner approval is requested in Section U.

## B. Objectives and Scope

Phase 0 objectives:

1. Create a fresh project directory named `StudyMate_AI`.
2. Establish a Python + Streamlit project structure.
3. Centralize exactly six subjects in `config/subjects.json`.
4. Produce the required governance and documentation files.
5. Build and run a real foundation test suite (17 checks).
6. Record the provider, research, diagram, deployment, and risk landscape.
7. Stop before Phase 1 and request explicit approval.

Out of scope in Phase 0: AI requests, API keys, secrets, deployment, GitHub
writes, and all runtime tutoring features.

## C. Phase 0 Deliverables

| Deliverable | Status |
| ----------- | ------ |
| Fresh project directory `StudyMate_AI/` | Done |
| `AGENTS.md` | Done |
| `README.md` | Done |
| `requirements.txt` | Done |
| `.gitignore` | Done |
| `.env.example` (empty placeholders) | Done |
| `config/subjects.json` (six subjects) | Done |
| `src/studymate/__init__.py` | Done |
| `tests/test_phase0_foundation.py` (17 checks) | Done |
| 19 docs files in `docs/` | Done |
| Real pytest run | See Section P |
| Phase 0 report (Sections A–V) | This document |

## D. Project Directory Structure

```
StudyMate_AI/
├── AGENTS.md
├── README.md
├── requirements.txt
├── .gitignore
├── .env.example
├── config/
│   └── subjects.json
├── src/
│   └── studymate/
│       └── __init__.py
├── tests/
│   └── test_phase0_foundation.py
└── docs/
    ├── 00_PROJECT_OVERVIEW.md
    ├── 01_REQUIREMENTS.md
    ├── 02_SUBJECTS.md
    ├── 03_ARCHITECTURE.md
    ├── 04_TECH_STACK.md
    ├── 05_AI_PROVIDER_STRATEGY.md
    ├── 06_RESEARCH_APIS.md
    ├── 07_DIAGRAM_STRATEGY.md
    ├── 08_DOCUMENT_EXPORT.md
    ├── 09_UI_UX_DESIGN.md
    ├── 10_DATA_MODEL.md
    ├── 11_SECURITY_AND_SECRETS.md
    ├── 12_GITHUB_WORKFLOW.md
    ├── 13_DEPLOYMENT_PLAN.md
    ├── 14_RATE_LIMITS_AND_QUOTAS.md
    ├── 15_RISK_REGISTER.md
    ├── 16_TESTING_STRATEGY.md
    ├── 17_ROADMAP.md
    └── PHASE_0_REPORT.md
```

The directory is new and isolated. No unrelated projects or files were touched.

## E. Subject Configuration

`config/subjects.json` defines exactly six subjects, each with `id`, `name`,
`short_name`, `order`, `description`, and `default_topics`:

1. Programming for AI (`programming_for_ai`)
2. Software Engineering (`software_engineering`)
3. Computer Assembly (`computer_assembly`)
4. Professional Practices (`professional_practices`)
5. Civics and Economy (`civics_and_economy`)
6. Data Structures (`data_structures`)

The package marker `src/studymate/__init__.py` exposes an `APPROVED_SUBJECTS`
tuple that mirrors the config order. Tests assert the two never drift.

## F. Technology Stack and Environment

Verified locally during Phase 0:

| Tool | Version |
| ---- | ------- |
| Python | 3.14.7 |
| Streamlit | 1.67.0 |
| pytest | 9.2.0 |
| requests | 2.34.2 |
| python-docx | 1.2.0 |
| git | 2.56.0 |
| OS | Windows (win32) |
| Shell | PowerShell 5.1 |

Planned stack: Streamlit, requests, python-docx, SymPy, Matplotlib, Graphviz,
Mermaid, ReportLab/PDF, pytest. Full rationale is in `04_TECH_STACK.md`.

## G. AI Provider Research

| Provider | Verdict | Key constraints |
| -------- | ------- | --------------- |
| Google Gemini (free tier) | Primary candidate | Free-tier content may be used to improve Google products; free tier intended for professional/business use; EEA/UK/Switzerland require paid; free RPM/RPD not published |
| Groq (free plan) | Fallback | `openai/gpt-oss-120b`; 30 RPM, 1,000 RPD, 8K TPM, 200K TPD at research time |
| OpenRouter (free models) | Fallback | 20 RPM, 50 RPD for accounts with < 10 credits purchased |
| Mistral | Excluded | API returns HTTP 402 without prepaid credits — not API-free |
| Cerebras | Excluded as mandatory | Only $5 trial credit for 30 days after adding a payment method |

Decision: design a provider chain (Gemini → Groq → OpenRouter) with graceful
fallback and clear disclosure of free-tier data handling. Details in
`05_AI_PROVIDER_STRATEGY.md`.

## H. Research API Research

| API | Free access | Notes |
| --- | ----------- | ----- |
| OpenAlex | Yes; free key raises budget 10× | Key required for cursor paging past page 1 |
| Crossref | Yes | Include `mailto` for the polite pool |
| arXiv | Yes | Follow API terms; avoid aggressive polling |
| Semantic Scholar | Yes with free key | Unauthenticated access heavily limited |
| Open Library | Yes | No key needed for basic use |

Plan: normalize all results into one `Reference` model, cache responses, set
polite headers, and never fabricate a citation or DOI. Details in
`06_RESEARCH_APIS.md`.

## I. Diagram and Export Strategy

- **Diagrams:** Graphviz for flowcharts/trees/graphs; Mermaid for
  sequence/class/ER diagrams; text fallback if rendering fails.
- **Export:** DOCX via python-docx (primary); PDF via ReportLab or browser
  print-to-PDF (secondary).
- Both are free and local. No paid rendering or conversion services.
- Phase 10 must verify Graphviz availability on Streamlit Community Cloud.

Details in `07_DIAGRAM_STRATEGY.md` and `08_DOCUMENT_EXPORT.md`.

## J. Architecture Overview

Layered design:

1. **Presentation:** Streamlit UI (subject picker, chat, study tools, status).
2. **Application services:** scope guard, tutor orchestrator, prompt builder,
   session state, rate-limit handler, citation assembly.
3. **Integrations:** AI providers, research APIs, diagrams, export.
4. **Configuration and secrets:** `config/subjects.json`, `.env` (local),
   `st.secrets` (Cloud).

Phase 0 implements only the package marker and subject config. Details in
`03_ARCHITECTURE.md`.

## K. Security and Secrets Posture

- No secrets were created, requested, or stored in Phase 0.
- `.env.example` contains empty placeholders only.
- `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `secrets.toml`,
  and `.streamlit/secrets.toml`.
- The GitHub CLI token remains in the OS keyring and was never printed.
- Tests verify the absence of secret files and obvious key patterns.
- Free-tier AI content may be logged; the app must disclose this and must not
  accept sensitive data.

Details in `11_SECURITY_AND_SECRETS.md`.

## L. GitHub Status (Read-Only)

- Account: `shafimughalp-creator`.
- Authentication: GitHub CLI, already signed in.
- Token scopes: `gist`, `read:org`, `repo`, `workflow`.
- Public repositories: 10.
- Existing repositories include Premier-League-Prediction-Engine,
  RetailSight-Sales-Analytics, shafi-portfolio, customer-churn-prediction, and
  others.
- **No StudyMate repository exists.**
- **No repository was created, modified, pushed, renamed, or deleted.**
- **No GitHub Actions were created.**

Phase 0 respected the read-only constraint. Future repository work is planned in
`12_GITHUB_WORKFLOW.md`.

## M. Deployment Plan and Risks

Target: Streamlit Community Cloud free tier.

Key facts: US region, Debian 11 base image at research time, app updates
rate-limited to about 5/minute, and a requirement for a released,
security-supported Python version.

Primary risk: local Python is 3.14.7, which may not be supported on Cloud. Before
Phase 10, the exact supported versions must be confirmed and a supported version
pinned. This is tracked as R-04 in the risk register.

Details in `13_DEPLOYMENT_PLAN.md`.

## N. Rate Limits and Quotas

- Free-tier limits are volatile and must be re-checked at each phase.
- Gemini does not publish fixed free-tier RPM/RPD values at research time.
- Groq and OpenRouter publish free-plan limits (see Section G).
- Strategy: detect 429/quota errors, rotate providers, inform the user, cache
  safe results, and never fall back to a paid tier.
- Research APIs require polite headers, caching, and bounded retries.

Details in `14_RATE_LIMITS_AND_QUOTAS.md`.

## O. Testing and Verification

The suite `tests/test_phase0_foundation.py` implements the 17 mandated checks:

1. Project root exists.
2. Required root files exist.
3. `config/subjects.json` is valid JSON.
4. Exactly six subjects are defined.
5. Subject names match the approved six exactly.
6. Every subject has required fields.
7. Subject `order` values are unique and cover 1–6.
8. `APPROVED_SUBJECTS` in the package matches the config.
9. `AGENTS.md` exists and is non-trivial.
10. `README.md` exists and is non-trivial.
11. `requirements.txt` lists required dependencies.
12. `.gitignore` excludes secret files.
13. `.env.example` contains only empty placeholders.
14. No `.env` or `secrets.toml` exists in the tree.
15. All 19 docs files exist and are non-empty.
16. `PHASE_0_REPORT.md` contains sections A–V.
17. No obvious secret patterns appear in text files.

## P. Test Command and Actual Results

Command (run from `D:\AI CHATBOT PROJECT\StudyMate_AI`):

```powershell
python -m pytest tests/ -v
```

Actual result: **17 passed in 0.10s** (exit code 0). A final confirmation rerun
after recording these results also passed: **17 passed in 0.09s**.

Environment reported by pytest:

```
platform win32 -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0
rootdir: D:\AI CHATBOT PROJECT\StudyMate_AI
collected 17 items
```

Per-test output:

```
test_01_project_root_exists PASSED
test_02_required_root_files_exist PASSED
test_03_subjects_config_is_valid_json PASSED
test_04_exactly_six_subjects PASSED
test_05_subject_names_match_approved PASSED
test_06_subjects_have_required_fields PASSED
test_07_subject_order_values PASSED
test_08_package_approved_subjects_match_config PASSED
test_09_agents_md_is_non_trivial PASSED
test_10_readme_is_non_trivial PASSED
test_11_requirements_lists_dependencies PASSED
test_12_gitignore_excludes_secrets PASSED
test_13_env_example_has_empty_placeholders_only PASSED
test_14_no_secret_files_present PASSED
test_15_all_docs_exist_and_are_non_empty PASSED
test_16_phase0_report_contains_sections_a_to_v PASSED
test_17_no_obvious_secret_patterns PASSED
```

Note: the first run had one real failure — `.env.example` contained non-empty
defaults for `STUDYMATE_ENV` and `STUDYMATE_LOG_LEVEL`. The file was corrected to
use empty placeholders, and the full suite was rerun with the result above. This
is recorded for transparency; no results were fabricated.

## Q. Requirements Traceability

| Requirement | Where satisfied | Verified by |
| ----------- | --------------- | ----------- |
| Exactly six subjects | `config/subjects.json` | Tests 4, 5, 7 |
| Subject names locked | `config` + `__init__.py` | Tests 5, 8 |
| Governance | `AGENTS.md` | Test 9 |
| Project docs | `README.md` + `docs/` | Tests 10, 15 |
| Dependencies | `requirements.txt` | Test 11 |
| Secret hygiene | `.gitignore`, `.env.example` | Tests 12, 13, 14, 17 |
| Phase 0 report A–V | `docs/PHASE_0_REPORT.md` | Test 16 |
| Package importable | `src/studymate/__init__.py` | Test 8 |
| Tests exist and run | `tests/` | Test 2 + run |

## R. Risk Register Summary

Top risks carried into Phase 1+:

| ID | Risk | Mitigation |
| -- | ---- | ---------- |
| R-01 | Free AI limits too low | Multi-provider fallback; caching |
| R-02 | Provider terms change | Modular adapters; monitor docs |
| R-03 | Gemini free-tier data use | Disclose; forbid sensitive input |
| R-04 | Cloud Python incompatibility | Pin supported version before Phase 10 |
| R-05 | Graphviz missing on Cloud | Mermaid + text fallback |
| R-07 | Hallucinated citations | Ground with real APIs; never fabricate DOIs |
| R-08 | Secret committed | `.gitignore`, tests, review, rotation |

Full register in `15_RISK_REGISTER.md`.

## S. Zero-Cost Compliance

- No paid plans, billing accounts, payment cards, or prepaid balances were used.
- Mistral and Cerebras were excluded because they are not genuinely free for API
  use.
- Gemini paid-only models were excluded.
- Hosting target is the Streamlit Community Cloud free tier.
- Research APIs selected are free.
- Diagram and export tools are free and local.

**Total Phase 0 spend: PKR 0.**

## T. Limitations and Known Gaps

1. No runtime features exist yet (by design).
2. Gemini free-tier RPM/RPD values are unpublished and must be checked in AI
   Studio before Phase 2.
3. OpenAlex free-key daily budget and Semantic Scholar key availability must be
   confirmed in Phase 4.
4. Graphviz availability on Streamlit Cloud is unverified until Phase 10.
5. Cloud-supported Python version is unconfirmed; local 3.14.7 is a risk.
6. The 17 tests validate the foundation only, not tutoring behavior.
7. No GitHub repository exists yet; creation is deferred to Phase 1+.

## U. Phase 1 Readiness and Approval Request

Phase 0 is complete and the foundation suite is green (see Section P). The
project is ready for Phase 1: Core Skeleton & Scope Guard (config loader, scope
guard, Streamlit app shell, session state basics, and tests).

**Phase 1 has NOT started.** No Phase 1 work will begin until the project owner
gives explicit approval.

Requested decision:

> Approve Phase 1 (Core Skeleton & Scope Guard)? Reply **"Approve Phase 1"** to
> proceed, or specify changes to Phase 0 first.

## V. Sign-Off

| Item | Value |
| ---- | ----- |
| Phase | 0 — Foundation |
| Date | 2026-12-07 |
| Foundation suite | 17 checks (see Section P) |
| Secrets stored | None |
| GitHub writes | None |
| Spend | PKR 0 |
| Phase 1 status | Not started — approval required |

Prepared by the AI build agent. All statements above reflect work actually
performed in this session; test results in Section P are pasted from the real
run.
