# 09 — UI/UX Design

**Status:** Phase 0 design baseline  
**Last updated:** 2026-12-07

## 1. Principles

1. **Subject-first.** The user always knows which of the six subjects is active.
2. **Clear, calm layout.** One primary action at a time.
3. **Transparent.** Show sources, provider status, and limits.
4. **Accessible.** Readable contrast, labels, keyboard-friendly.
5. **Fast.** Minimal clicks to a useful answer.

## 2. Layout

```
┌───────────────────────────────────────────────────────────┐
│  StudyMate AI                          [Provider status]   │
├──────────────┬────────────────────────────────────────────┤
│  Sidebar     │  Main chat / study area                    │
│              │                                            │
│  Subject:    │  ┌──────────────────────────────────────┐  │
│  ( ) PFAI    │  │ Assistant: explanation + citations   │  │
│  ( ) SE      │  └──────────────────────────────────────┘  │
│  ( ) CA      │  ┌──────────────────────────────────────┐  │
│  ( ) PP      │  │ User: question                       │  │
│  ( ) CE      │  └──────────────────────────────────────┘  │
│  ( ) DS      │                                            │
│              │  [ chat input ......................... ]   │
│  Level:      │                                            │
│  simple/     │  Actions: Explain · Quiz · Diagram · Export │
│  detailed/   │                                            │
│  exam        │                                            │
└──────────────┴────────────────────────────────────────────┘
```

## 3. Key Screens

### 3.1 Subject Selector

- Sidebar radio/select with exactly the six subjects.
- Shows the active subject prominently.
- Persists choice in session state.

### 3.2 Chat

- `st.chat_input` + `st.chat_message`.
- Streaming responses where supported (Phase 2+).
- Citations rendered under each answer.

### 3.3 Study Tools

- Buttons: Explain, Summarize, Flashcards, Practice questions, Diagram.
- Results appear inline; exportable.

### 3.4 Status

- Provider health and remaining-quota hints.
- Clear message when rate-limited.

## 4. Explanation Levels

| Level | Audience | Style |
| ----- | -------- | ----- |
| Simple | Beginner | Plain language, analogies |
| Detailed | Intermediate | Full explanation, examples |
| Exam-ready | Revision | Structured, concise, key points |

## 5. Interaction Rules

- Out-of-scope subject → polite refusal + redirect.
- Provider failure → visible, actionable message; no silent failure.
- Long operations → spinner/progress.
- Destructive actions (clear chat) → confirm.

## 6. Accessibility

- Sufficient color contrast.
- Labels on all inputs.
- No color-only meaning.
- Keyboard-navigable controls.
- Responsive layout for mobile.

## 7. Phase 0 Boundary

No UI is implemented in Phase 0. This document records the plan only.
