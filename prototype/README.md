# StudyMate AI — Visual Website Prototype

A design-first, interactive prototype of the StudyMate AI website. It is built
with **Python + Streamlit** and custom CSS, and is intentionally **not**
connected to any AI model, research API, diagram engine, export pipeline, or
database.

> **Prototype only.** All generated-looking content is clearly labelled static
> sample demonstration content. No academic research or citation generation is
> happening.

## Design Reference

The visual language is adapted from [hafiq.dev](https://hafiq.dev/): a warm
near-black background, a single lime accent, Poppins typography, generous
whitespace, pill-shaped buttons, subtle 16px-radius cards, and a focused 72rem
content width. The layout, branding, copy, and academic functionality are
original to StudyMate AI.

## What Works

- Working subject dropdown with exactly the six supported subjects.
- Free-text topic input (no predefined topic whitelist).
- Empty-input validation.
- "Generate Study Notes" demonstration flow.
- Selected-subject and submitted-topic displays.
- Clearly labelled sample results preview.
- Reset interaction.
- Section navigation via the header links.
- Session-state handling across reruns.
- Responsive layout with breakpoints at 1024px, 720px and 420px.

## What Does Not Exist Yet

- AI provider integration.
- Academic research or citations.
- Real study-note generation.
- Diagram generation.
- PDF/DOCX export.
- Authentication, database, or persistence.
- GitHub deployment or Streamlit Community Cloud deployment.

## Project Structure

```
prototype/
├── app.py          # Streamlit app, layout and interactions
├── styles.css      # Custom design system and responsive styles
└── README.md       # This file
```

The prototype reads the six subjects from the existing Phase 0 config at
`../config/subjects.json` and falls back to an identical built-in list if the
file is unavailable.

## Run Locally (Windows / PowerShell)

From the project root (`StudyMate_AI/`):

```powershell
# 1. Create a virtual environment (first time only)
python -m venv .venv

# 2. Activate it
.\.venv\Scripts\Activate.ps1

# 3. Install the only runtime dependency needed by the prototype
python -m pip install streamlit==1.67.0

# 4. Launch the prototype
streamlit run prototype/app.py
```

Streamlit opens `http://localhost:8501` in your browser. If it does not, open
that address manually.

### Using an existing Streamlit installation

If Streamlit is already installed globally, you can skip the virtual
environment and run:

```powershell
streamlit run prototype/app.py
```

## Notes

- No API keys or secrets are used.
- No API calls, analytics, or tracking requests are made by the app.
- The only external request is the free, keyless Google Fonts stylesheet for
  Poppins and JetBrains Mono; if it is blocked, the app falls back to system
  fonts.
- The Phase 0 foundation files and tests are untouched.
