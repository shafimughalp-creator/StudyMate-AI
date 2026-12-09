# 01 — Requirements

**Status:** Phase 0 baseline  
**Last updated:** 2026-12-07

## 1. Functional Requirements

| ID | Requirement | Priority |
| -- | ----------- | -------- |
| FR-01 | Support exactly six subjects defined in `config/subjects.json`. | Must |
| FR-02 | Provide a subject-scoped conversational tutor. | Must |
| FR-03 | Decline out-of-scope subjects and redirect to the six. | Must |
| FR-04 | Produce layered explanations (simple, detailed, exam-ready). | Must |
| FR-05 | Generate study material: summaries, flashcards, practice questions. | Should |
| FR-06 | Ground answers with citations from free scholarly APIs. | Should |
| FR-07 | Generate diagrams (flowcharts, trees, concept maps). | Should |
| FR-08 | Export study notes to DOCX and PDF. | Should |
| FR-09 | Show source and provider status to the user. | Should |
| FR-10 | Handle rate limits with clear messaging and a safe failure (no paid fallback). | Must |
| FR-11 | Persist chat within a session (Streamlit session state). | Should |
| FR-12 | Provide a health/status page for providers. | Could |

## 2. Non-Functional Requirements

| ID | Requirement | Target |
| -- | ----------- | ------ |
| NFR-01 | Zero monetary cost | PKR 0, no billing |
| NFR-02 | No payment card or paid fallback | Enforced |
| NFR-03 | Responsive UI | Works on mobile and desktop |
| NFR-04 | Startup time | < 5 s on free Cloud tier |
| NFR-05 | Secrets never committed | Enforced by tests + review |
| NFR-06 | Reproducible installs | Pinned requirements |
| NFR-07 | Test coverage of critical logic | Suite must pass |
| NFR-08 | Accessible, readable UI | WCAG-minded contrast, labels |
| NFR-09 | Documentation currency | Updated with each change |
| NFR-10 | Graceful failure | No unhandled provider errors |

## 3. Constraints

- **Stack:** Python + Streamlit.
- **Hosting:** Streamlit Community Cloud free tier.
- **Source control:** GitHub account `shafimughalp-creator`.
- **Budget:** PKR 0. No paid tier may be required or silently used.
- **Local Python:** 3.14.7 verified; Cloud-supported version must be confirmed
  before deployment (see `13_DEPLOYMENT_PLAN.md`).
- **Phase 0 scope:** foundation only; no runtime features.

## 4. Assumptions

- Free tiers remain available, subject to change.
- Users have a modern browser and internet access.
- Scholarly APIs (OpenAlex, Crossref, arXiv, Semantic Scholar) remain usable
  without payment.
- Streamlit Community Cloud continues to offer a free plan.

## 5. Acceptance Criteria (Phase 0)

- [x] Fresh project directory `StudyMate_AI/` created.
- [x] All required root files present.
- [x] `config/subjects.json` has exactly the six approved subjects.
- [x] All 19 docs files present.
- [x] `src/studymate/__init__.py` importable.
- [x] 17-check pytest suite exists and passes.
- [x] No secrets present in the tree.
- [x] `PHASE_0_REPORT.md` contains sections A–V and a Phase 1 approval request.

## 6. Out of Scope (Phase 0)

- AI provider calls.
- Research API calls.
- Diagram rendering.
- Document export.
- Deployment.
- GitHub repository creation or pushes.
- User accounts or data persistence.
