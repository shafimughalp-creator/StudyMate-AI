# 10 — Data Model

**Status:** Phase 2 implemented; Phase 3 models are design notes only  
**Last updated:** 2026-12-07

## 1. Scope

Phase 0 stores no user data. This document defines the planned in-session and
configuration data shapes for later phases.

## 2. Configuration: Subject

From `config/subjects.json`:

```json
{
  "id": "data_structures",
  "name": "Data Structures",
  "short_name": "DS",
  "order": 6,
  "description": "Fundamental data structures, algorithms, complexity, and their practical implementation.",
  "default_topics": ["Arrays and linked lists", "Stacks and queues", "Trees and graphs", "Hashing", "Sorting, searching, and complexity"]
}
```

Validation rules:

- `id` unique, snake_case.
- `name` from the approved six.
- `order` unique, 1–6.
- `default_topics` non-empty.

## 3. Session State (planned)

```python
{
  "active_subject": "data_structures",   # subject id
  "explanation_level": "detailed",       # simple | detailed | exam_ready
  "messages": [
    {
      "role": "user" | "assistant",
      "content": "...",
      "subject": "data_structures",
      "level": "detailed",
      "citations": [...],
      "created_at": "ISO-8601"
    }
  ]
}
```

Notes:

- Session state is per browser session; nothing persists across sessions.
- No personal data is required.
- Messages are bounded to avoid memory growth.

## 3.1 Planned Phase 3 TopicAnalysis (design only, not implemented)

The Phase 3 blueprint is a typed, machine-readable object derived from untrusted
model output. It preserves the student's original topic and is suitable for later
research/notes phases without implementing them now.

Mandatory fields:

- `schema_version`
- `subject` (validated against the selected subject)
- `original_topic` (overwritten with the student's exact input, never trusted
  from the model)
- `interpreted_topic`
- `scope_status` (`in_scope` | `ambiguous` | `out_of_scope`)
- `scope_notes`
- `topic_summary`
- `academic_scope`
- `learning_objectives` (at least one, no arbitrary higher minimum)
- `core_concepts` (at least one, no arbitrary higher minimum)
- `learning_sequence` (ordered; at least one meaningful step for in-scope)
- `academic_depth` (`foundational` | `intermediate` | `advanced`, with rationale)
- `boundaries` (at least one exclusion for in-scope)
- `assumptions` (may be empty)
- `ambiguity` (required when `scope_status=ambiguous`)

Optional or conditionally required fields:

- `subtopics` (may be empty for a genuinely narrow topic)
- `prerequisites` (may be empty when none genuinely apply)
- `relevant_examples` (may be empty)
- `recommended_visualizations` (may be empty)
- `technical_content` with mathematical/algorithmic/programming lists (each may
  be empty; include only when relevant)
- `exam_focus` (may be a short note or empty when not meaningful)

Rules:

- No fixed minimum counts beyond structural completeness and meaningful content.
- Analysis length must be proportional to the topic.
- Duplicate concepts/titles are rejected after case-folding and whitespace
  normalisation.
- Every list and string has a sensible maximum to bound tokens.
- Placeholder values such as `"N/A"` are rejected for required narrative fields.
- Out-of-scope topics do not require fabricated objectives, concepts, or steps.
- When `scope_status` is `ambiguous`, no definitive blueprint content is
  required or produced; ambiguity notes and alternative interpretations are
  mandatory and the UI must request student clarification before any blueprint.
- Model output is untrusted until parsed and validated.
- No citations, references, DOIs, URLs, or research claims are part of this
  model in Phase 3.

## 4. Reference Model (planned)

```python
{
  "title": "...",
  "authors": ["..."],
  "year": 2024,
  "doi": "10.xxxx/xxxx",
  "url": "https://...",
  "source": "openalex" | "crossref" | "arxiv" | "semantic_scholar" | "open_library",
  "abstract": "..."
}
```

Rules:

- `url` must be resolvable or omitted.
- Never fabricate a DOI.
- `source` is required.

## 5. Diagram Model (planned)

```python
{
  "kind": "flowchart" | "tree" | "graph" | "sequence" | "class" | "er",
  "engine": "graphviz" | "mermaid",
  "source": "...",       # DOT or Mermaid text
  "rendered_path": "..." # optional, under outputs/
}
```

## 6. Export Model (planned)

```python
{
  "title": "...",
  "subject": "data_structures",
  "level": "exam_ready",
  "sections": [{"heading": "...", "body": "...", "diagram": "...?"}],
  "references": [...],
  "disclaimer": "AI-generated. Verify with cited sources."
}
```

## 7. Data Retention

- Phase 0: none.
- Later phases: in-session only by default.
- No analytics or tracking without explicit approval.
- No secrets in any data model.

## 8. Phase Boundary

Only the subject config, session state, and Phase 2 chat messages are implemented.
The `Reference`, `Diagram`, `Export`, and `TopicAnalysis` models are design notes
only. Phase 3 has not been implemented.
