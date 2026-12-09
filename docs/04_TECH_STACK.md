# 04 — Tech Stack

**Status:** Phase 0 baseline  
**Last updated:** 2026-12-07

## 1. Core Stack

| Layer | Technology | Version verified | Notes |
| ----- | ---------- | ---------------- | ----- |
| Language | Python | 3.14.7 (local) | Cloud version must be confirmed before deploy. |
| Web framework | Streamlit | 1.67.0 | Free, open source. |
| HTTP | requests | 2.34.2 | For free scholarly APIs. |
| Math | SymPy | 1.14.0 | Symbolic math support. |
| Plotting | Matplotlib | 3.11.2 | Charts and figures. |
| Diagrams | Graphviz (Python + binary) | 0.21 wrapper | System binary installed separately. |
| Diagrams (text) | Mermaid | 12.4.1 (syntax ref) | Rendered client-side / as source blocks. |
| DOCX export | python-docx | 1.2.0 | Word documents. |
| PDF export | ReportLab / browser print | 5.x docs | Chosen in Phase 6. |
| Testing | pytest | 9.2.0 | Foundation suite in Phase 0. |
| VCS | git | 2.56.0 | Local repo. |
| Hosting | Streamlit Community Cloud | free tier | Deploy in Phase 10. |

## 2. Why These Choices

- **Streamlit:** fastest path to a working Python data/AI app at zero cost; native
  chat elements and session state.
- **Python:** best free ecosystem for AI, research APIs, math, and document
  generation.
- **SymPy + Matplotlib:** local, free, no API calls for math and charts.
- **Graphviz + Mermaid:** two complementary diagram paths — Graphviz for rendered
  images, Mermaid for lightweight text diagrams.
- **python-docx:** reliable DOCX generation without paid services.
- **pytest:** simple, ubiquitous, free.

## 3. Runtime Boundaries

- All computation is free and local except:
  - AI inference (free-tier providers).
  - Scholarly metadata (free APIs).
- No paid SDKs, no paid rendering, no paid storage.

## 4. Version Pinning Policy

- `requirements.txt` holds verified versions for Phase 0.
- Final Cloud pinning is done in Phase 10, including a supported Python version.
- Any version bump must be tested locally and recorded in this file.

## 5. Excluded Technologies

| Technology | Reason excluded |
| ---------- | --------------- |
| Mistral API | API returns HTTP 402 without prepaid credits — not API-free. |
| Cerebras | Only a short trial credit after adding a payment method — not permanent free. |
| Gemini paid models | Paid-only (e.g., Carbon/Neon/Argon) — excluded. |
| Paid vector DBs / storage | Violates PKR 0 budget. |
| Paid diagram services | Violates PKR 0 budget. |

## 6. Local Environment (verified Phase 0)

- OS: Windows (win32)
- Shell: PowerShell 5.1
- Python: `C:\Users\shafi\AppData\Local\Python\pythoncore-3.14-64\python.exe` (3.14.7)
- git: 2.56.0
- VS Code installed

## 7. Deployment Environment (target)

- Streamlit Community Cloud free tier.
- Region: US.
- Base image: Debian 11 (per Cloud docs at time of research).
- App updates rate-limited to ~5/minute.
- Python must be a released, security-supported version.
