# 00 — Project Overview

**Project:** StudyMate AI  
**Document status:** Phase 0 baseline  
**Last updated:** 2026-12-07

## 1. Purpose

StudyMate AI is a web-based academic tutor for university students. It explains
concepts, answers subject questions, produces study material, generates diagrams,
and exports documents — all within **exactly six** approved subjects and at **zero
monetary cost**.

## 2. Problem Statement

University students often need fast, reliable explanations aligned to their course
syllabus. General-purpose chatbots drift off-topic, hallucinate references, and
cost money at scale. StudyMate AI constrains the domain to six subjects, grounds
answers in free scholarly sources, and runs entirely on free tiers.

## 3. Target Users

- University students studying one of the six subjects.
- Self-learners who want structured explanations.
- Teaching assistants preparing quick study material.

## 4. Approved Subjects

1. Programming for AI
2. Software Engineering
3. Computer Assembly
4. Professional Practices
5. Civics and Economy
6. Data Structures

Subjects are defined centrally in `config/subjects.json`.

## 5. Core Capabilities (target, not yet built)

| Capability | Description | Phase |
| ---------- | ----------- | ----- |
| Subject-scoped chat | Conversational tutoring limited to the six subjects | Phase 1+ |
| Explanations | Layered explanations (simple → detailed → exam-ready) | Phase 2+ |
| Study material | Summaries, flashcards, practice questions | Phase 3+ |
| Research grounding | Citations from free scholarly APIs | Phase 4+ |
| Diagrams | Auto-generated flowcharts, trees, and concept maps | Phase 5+ |
| Document export | Downloadable DOCX/PDF study notes | Phase 6+ |
| Deployment | Public Streamlit Community Cloud app | Phase 10 |

## 6. Non-Goals

- Supporting subjects outside the six.
- Real-time multiplayer or classroom management.
- Paid AI, paid research, or paid hosting.
- Storing user accounts or personal data in Phase 0.
- Guaranteed factual correctness without citations.

## 7. Design Principles

1. **Zero cost, always.** Free tiers only; no billing, no card, no paid fallback.
2. **Scope discipline.** Six subjects, enforced in config and UI.
3. **Grounded answers.** Prefer citations from free scholarly sources.
4. **Graceful degradation.** If the single free provider is rate-limited or
   unavailable, report the failure clearly and stop; there is no paid fallback.
5. **Transparency.** Show sources, limits, and uncertainty.
6. **Security by default.** No secrets in the repo; least-privilege keys.
7. **Phased delivery.** Each phase is approved before the next begins.

## 8. Current Status

Phase 0 (Foundation), Phase 1 (application skeleton + structural validation), and
Phase 2 (subject-scoped conversational AI tutor on Groq Free) are complete.
Phase 2 was approved and closed on 2026-12-07.

Phase 3 (Intelligent Topic Analysis Engine) is **planning only** and has not been
implemented. A pre-implementation audit and corrected plan are recorded in
`PHASE_3_PRE_IMPLEMENTATION_AUDIT.md`; implementation requires explicit owner
approval. See `PHASE_GATES.md`, `03_ARCHITECTURE.md`, and `17_ROADMAP.md`.

## 9. Related Documents

- `01_REQUIREMENTS.md`
- `02_SUBJECTS.md`
- `03_ARCHITECTURE.md`
- `17_ROADMAP.md`
