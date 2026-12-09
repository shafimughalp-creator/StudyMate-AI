# 08 — Document Export

**Status:** Phase 0 design baseline  
**Last updated:** 2026-12-07

## 1. Goal

Let users download study notes as **DOCX** and **PDF**, entirely with free, local
libraries.

## 2. Formats

### 2.1 DOCX (primary)

- **Library:** `python-docx` 1.2.0.
- **Why:** reliable, free, widely compatible with Word and Google Docs.
- **Content:** title, subject, date, headings, paragraphs, bullet lists, tables,
  embedded diagrams.

### 2.2 PDF (secondary)

- **Options:** ReportLab (programmatic) or browser print-to-PDF.
- **Decision:** choose in Phase 6 based on layout needs.
- **Why:** universal sharing format.

## 3. Export Content Model

A study-note export includes:

1. Title and subject name.
2. Generation date and disclaimer.
3. Learning objectives.
4. Explanation sections (simple → detailed → exam-ready).
5. Key terms and definitions.
6. Diagrams (if any).
7. Practice questions.
8. References with source URLs.

## 4. Design Rules

- No paid conversion services or APIs.
- Escape/clean user and model text before insertion.
- Do not embed secrets or internal metadata.
- Include a clear "AI-generated, verify with sources" disclaimer.
- Keep filenames safe and deterministic.

## 5. Streamlit Integration

- Build the file in memory (`BytesIO`).
- Offer `st.download_button` with the correct MIME type:
  - DOCX: `application/vnd.openxmlformats-officedocument.wordprocessingml.document`
  - PDF: `application/pdf`
- Do not write permanent files to the repo; use a git-ignored temp/output dir.

## 6. Failure Handling

- If DOCX generation fails, offer the raw Markdown as a fallback download.
- If a diagram is missing, export the text description instead.
- Never fail silently; show an actionable error.

## 7. Phase 0 Boundary

No export code is implemented in Phase 0. This document records the plan only.

## 8. Sources

- python-docx: https://python-docx.readthedocs.io/
- ReportLab: https://docs.reportlab.com/
