# 07 — Diagram Strategy

**Status:** Phase 0 design baseline  
**Last updated:** 2026-12-07

## 1. Goal

Generate clear, accurate diagrams for study material — flowcharts, trees, graphs,
and concept maps — at zero cost, with no paid rendering service.

## 2. Approaches

### 2.1 Graphviz (rendered images)

- **What:** DOT-language graphs rendered to PNG/SVG.
- **Python wrapper:** `graphviz` (0.21).
- **System dependency:** the Graphviz binary must be installed and on `PATH`.
- **Best for:** flowcharts, dependency graphs, trees, state machines.
- **Pros:** deterministic layout, free, local, high quality.
- **Cons:** requires a system binary; Cloud install must be verified in Phase 10.

### 2.2 Mermaid (text diagrams)

- **What:** Mermaid syntax rendered in the browser or shown as source.
- **Version ref:** 12.4.1.
- **Best for:** sequence diagrams, class diagrams, ER diagrams, quick flowcharts.
- **Pros:** no system binary; lightweight; readable as text.
- **Cons:** Streamlit rendering needs a component or a code block; not a native
  image without extra work.

## 3. Decision

Use **both**, chosen per diagram type:

| Diagram type | Tool |
| ------------ | ---- |
| Flowchart | Graphviz |
| Tree / hierarchy | Graphviz |
| Graph / network | Graphviz |
| Sequence diagram | Mermaid |
| Class diagram | Mermaid |
| ER diagram | Mermaid |
| Concept map | Graphviz or Mermaid |

## 4. Safety and Correctness

- Diagrams are generated from **validated** structured input, not raw model text.
- Validate DOT/Mermaid syntax before rendering.
- On failure, fall back to a plain-text description.
- Never execute untrusted code from a model.
- Cap diagram size to avoid runaway layouts.

## 5. Rendering in Streamlit

- Graphviz: render to an image file or bytes and show with `st.image`.
- Mermaid: show via a code block (safe default) or a vetted component.
- Keep generated files under a git-ignored `outputs/` directory.

## 6. Cloud Considerations

- Graphviz binary must be available on Streamlit Community Cloud.
- If the binary is unavailable, Mermaid + text fallback must still work.
- Verify in Phase 10 before relying on Graphviz in production.

## 7. Phase 0 Boundary

No diagram code is implemented in Phase 0. This document records the plan only.

## 8. Sources

- Graphviz: https://graphviz.org/
- Graphviz Python: https://graphviz.readthedocs.io/
- Mermaid: https://mermaid.js.org/
