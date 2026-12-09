# Phase 5 Planning Report — Study Notes Generation

**Status:** PLAN ONLY (finalized 2026-12-08). Phase 5 is **not implemented** and is **not approved**.
**Date:** 2026-12-08
**Baseline:** Phase 0–4 complete and closed; regression `371 passed, 0 failed, 0 skipped`.

**Owner decisions incorporated in this revision:** validated Phase 4 research is required; at most 6 initial AI requests and at most 12 HTTP requests including corrective attempts; at most 5 main AI sections with complete blueprint coverage; DOT + `st.graphviz_chart` without new dependencies; standard-library technical checks without SymPy; session-only persistence with an explicit temporary-notes disclosure.

---

## 1. Existing Architecture Assessment

Verified against the actual codebase, not earlier reports:

- Python 3.14 + Streamlit, modular package `src/studymate/` with `ai`, `analysis`, `config`, `research`, `state`, `ui`, `utils`, `validation`.
- **Phase 3** exposes an immutable `TopicAnalysis` (21 fields: subject, original/interpreted topic, scope status/notes, summary, academic scope, objectives, core concepts, learning sequence, depth, boundaries, assumptions, ambiguity, subtopics, prerequisites, examples, visualisations, technical content, exam focus).
- **Phase 4** exposes an immutable `ResearchResult` (subject, topic, interpreted topic, sources, findings, sections, coverage, gaps, limitations, validation). Sources carry full text, credibility, peer-review evidence, and access levels; findings carry `source_ids` and verbatim `evidence`.
- **AI layer:** `AIService.generate_reply(...)` supports `response_format`, `max_completion_tokens`, and a `system_prompt` override through `GroqProvider` (model `openai/gpt-oss-20b`, strict JSON Schema verified live). One bounded corrective attempt exists in `TopicAnalysisService`.
- **UI:** single-page `layout.py` with the workspace card containing chat, Phase 3 analysis, and Phase 4 research sections; escaped HTML rendering; session state helpers in `state/session.py`.
- **Test conventions:** hermetic `tests/conftest.py` (real key hidden, socket-level network block), fake services for AppTest UI tests, deterministic fixtures.

**Important environment finding:** `graphviz`, `sympy`, and `matplotlib` are listed in `requirements.txt` but are **not installed** in this environment, and no `dot` binary is on PATH. The Phase 5 design must not depend on them. `st.graphviz_chart` accepts a plain DOT string (verified signature), so diagrams can be rendered client-side without the Python package.

## 2. Phase 3 / Phase 4 Integration Map

| Existing interface | Location | Phase 5 use |
| --- | --- | --- |
| `TopicAnalysis` | `analysis/models.py` | Structure, objectives, prerequisites, sections, applicability flags |
| `TopicAnalysis.is_in_scope` / `is_ambiguous` | `analysis/models.py` | Precondition: only an in-scope blueprint can generate notes |
| `ResearchResult` | `research/models.py` | Grounding digest, references, evidence coverage |
| `ResearchFinding.statement` + `source_ids` + `evidence` | `research/models.py` | Verbatim research statements with attribution in notes |
| `ResearchSource` | `research/models.py` | Reference metadata (title, authors, date, DOI, URL) |
| `ResearchResult.validation.passed` | `research/models.py` | Precondition: validated research only |
| `AIService.generate_reply` | `ai/service.py` | Sectioned notes generation with strict schema |
| `build_response_format` pattern | `analysis/schema.py` | Per-section strict JSON Schema |
| `esc()` | `ui/components.py` | Safe rendering of all generated text |
| Session helpers | `state/session.py` | Notes state keys, clearing semantics |

## 3. Exact Phase 5 Scope

Generate complete, student-facing study notes for one validated in-scope blueprint plus its research:

- Introduction, learning objectives, prerequisites.
- Ordered concept/subtopic sections with detailed explanations and key points.
- Practical, code, or numerical examples where applicable.
- Formulas and technical explanations where applicable.
- Complexity analysis only where applicable.
- Relevant educational diagrams generated programmatically.
- Academic references that were actually used.
- Exactly 7 FAQs, each answer exactly 2 sentences.
- Exactly 10 additional viva questions (no answers).
- Structural validation, honest failure handling, UI integration, tests.

## 4. Explicit Exclusions

- No Phase 7 independent quality-verification engine.
- No exam-preparation system beyond the required viva/FAQ fields.
- No PDF/DOCX export (Phase 8).
- No authentication, database, deployment, voice/audio features.
- No new research discovery or topic-analysis systems.
- No redesign of the approved UI.
- No new paid services or fallback providers.

## 5. Proposed Architecture and Data Flow

```
TopicAnalysis (in_scope, validated) + ResearchResult (validated, same subject/topic)
   |
   v
NotesService.run(blueprint, research)
   1. validate_inputs()          -> NotesInputError on missing/mismatched data
   2. build_outline()            -> <= 5 grouped sections covering EVERY concept/subtopic
   3. build_research_digest()    -> per-section findings + source ids (deterministic)
   4. build_content_policy()     -> applicability flags from blueprint data
   5. generate_sections()       -> one strict AI call per section (bounded corrective)
   6. generate_faqs_and_viva()   -> one strict AI call (exact counts enforced)
   7. build_diagrams()          -> deterministic DOT from blueprint structure
   8. check_technical_content() -> syntax/arithmetic checks (stdlib only)
   9. collect_references()      -> only sources actually cited
  10. assemble_notes()          -> immutable StudyNotes
  11. validate_notes()          -> NotesValidationSummary; raise on hard failure
   |
   v
StudyNotes -> notes_section UI (escaped HTML + st.graphviz_chart)
```

Every stage is a pure function where possible so it can be tested offline.

## 6. Proposed Data Models (`src/studymate/notes/models.py`)

```python
NOTES_SCHEMA_VERSION = "1.0.0"

@dataclass(frozen=True, slots=True)
class WorkedExample:
    kind: str                 # "code" | "numerical" | "practical"
    description: str
    code: str = ""
    expected_output: str = ""
    verification: str = "unverified"   # "syntax_checked" | "arithmetic_verified" | "unverified" | "failed"
    verification_note: str = ""

@dataclass(frozen=True, slots=True)
class FormulaNote:
    expression: str
    explanation: str
    variables: tuple[tuple[str, str], ...] = ()
    verification: str = "unverified"

@dataclass(frozen=True, slots=True)
class Diagram:
    diagram_id: str
    caption: str
    kind: str                 # "concept_map" | "learning_path"
    dot_source: str
    status: str               # "generated" | "failed"
    error: str = ""

@dataclass(frozen=True, slots=True)
class NoteSection:
    section_id: str
    title: str
    kind: str                 # "core_concept" | "subtopic" | "foundation"
    blueprint_ref: str        # primary reference
    covered_refs: tuple[str, ...] = ()   # every blueprint concept/subtopic grouped here
    explanation: tuple[str, ...] = ()
    key_points: tuple[str, ...] = ()
    example: WorkedExample | None = None
    formula: FormulaNote | None = None
    source_ids: tuple[str, ...] = ()     # only sources tied to claims in this section

@dataclass(frozen=True, slots=True)
class FAQ:
    question: str
    answer: str               # exactly two sentences

@dataclass(frozen=True, slots=True)
class ConceptSummary:
    """Deterministic summary for a blueprint item not expanded by AI."""
    blueprint_ref: str
    summary: str
    source_ids: tuple[str, ...] = ()

@dataclass(frozen=True, slots=True)
class NotesReference:
    source_id: str
    title: str
    authors: tuple[str, ...]
    publication_date: str
    doi: str
    url: str
    used_in: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class GenerationMeta:
    provider: str
    model: str
    ai_requests: int
    corrective_attempts: int
    sections_generated: int
    sections_failed: int

@dataclass(frozen=True, slots=True)
class StudyNotes:
    schema_version: str
    subject: str
    topic: str
    interpreted_topic: str
    generated_at: str
    introduction: str
    learning_objectives: tuple[str, ...]
    prerequisites: tuple[str, ...]
    sections: tuple[NoteSection, ...]
    concept_summaries: tuple[ConceptSummary, ...] = ()
    diagrams: tuple[Diagram, ...]
    complexity_notes: tuple[str, ...]
    references: tuple[NotesReference, ...]
    faqs: tuple[FAQ, ...]
    viva_questions: tuple[str, ...]
    research_source_ids: tuple[str, ...]
    validation: NotesValidationSummary
    generation: GenerationMeta
    def to_dict(self) -> dict: ...
```

## 7. Component-by-Component Implementation Sequence

| Order | Component | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- |
| 1 | `models.py` + `errors.py` | none | Typed immutable models, error hierarchy | `to_dict` round-trips; enum fields valid |
| 2 | `outline.py` | blueprint | <= 5 grouped sections covering every concept/subtopic; `covered_refs` per section | deterministic; every blueprint concept/subtopic appears once across sections or summaries; no hardcoded topics |
| 3 | `digest.py` | blueprint + research | per-section findings + source ids | only existing findings/sources; verbatim statements |
| 4 | `content_policy.py` | blueprint | applicability flags | flags derived only from blueprint data |
| 5 | `schema.py` + `prompts.py` | none | strict per-section and FAQ/viva schemas; prompts | every object required + `additionalProperties: false` |
| 6 | `generation.py` | AIService + plan | generated section payloads | bounded corrective; finish_reason checked |
| 7 | `diagrams.py` | blueprint | DOT strings | node/edge counts equal blueprint counts; escaped labels |
| 8 | `technical.py` | examples/formulas | verification statuses | syntax via `compile`; arithmetic via restricted `ast`; never executes code |
| 9 | `assembly.py` | generated payloads + digests + diagrams | `StudyNotes` | references only to cited sources |
| 10 | `validation.py` | `StudyNotes` + blueprint + research | `NotesValidationSummary` | exact counts; attribution; placeholders; bounds |
| 11 | `service.py` | blueprint + research | validated `StudyNotes` | preconditions; bounded calls; safe errors |
| 12 | `state.py` + UI | `StudyNotes` | rendered notes | escalation-free rendering; clear semantics |
| 13 | Documentation | results | `docs/PHASE_5_REPORT.md` | accurate |

Dependencies are strictly upward; each component is testable before the next.

## 8. AI Generation Strategy (request budget finalized)

**Budget (hard limits):**
- Maximum **6 initial generation requests**: one per planned section (max 5) plus one for exactly 7 FAQs and 10 viva questions.
- Maximum **1 corrective attempt per initial request**.
- **Absolute maximum 12 HTTP requests** per notes generation.
- Every request counts against the existing per-session request limit (`app_request_limit`).
- No unbounded retries.

**When a request may be retried:** only a malformed/incomplete structured response, a local validation failure of that call's payload, or a truncated response (`finish_reason=length`) may receive the single bounded corrective attempt, and only when technically reasonable.

**When a request must never be retried:** authentication, rate-limit/quota, network, configuration, or provider-unavailable failures.

**Budget exhaustion:** if the budget is exhausted, the generation fails safely with a clear message; incomplete notes are never displayed as complete.

**Recording:** `GenerationMeta` records `ai_requests` (actual HTTP requests), `corrective_attempts`, `sections_generated`, and `sections_failed`; the count is asserted against the budget by validation.

**Other strategy points:**
- Deterministic where possible: outline, digests, references, diagrams, objectives/prerequisites (reused from the blueprint).
- `max_completion_tokens` per call: configurable `notes_max_completion_tokens` (proposed default 1500); FAQs/viva call 1200.
- Strict JSON Schema via the existing `json_schema` wrapper, `strict: true`, non-streaming.
- Sequential calls with progress in the UI; expected duration of several minutes on the free tier is disclosed.

## 9. Diagram Generation Strategy

- Deterministic DOT generation from the blueprint (no AI diagrams, no invented structure):
  - `concept_map`: one node per core concept (and grouped subtopic nodes only if they exist in the blueprint).
  - `learning_path`: directed edges **only** for relationships the blueprint actually states.
- **Relationship rules (corrected):**
  - Learning-sequence edges: only between consecutive entries of `learning_sequence`, and only when both concepts appear in the diagram.
  - Prerequisite edges: only when a blueprint prerequisite's concept matches a diagram node and the dependent concept is identifiable in the blueprint; never invented.
  - Learning sequence and prerequisite dependencies are **distinguished** (different edge styles/labels).
  - Do **not** chain concepts merely to reach an edge count.
  - Diagrams with fewer edges, or no edges, are acceptable when the blueprint supports no more.
- Rendering: `st.graphviz_chart(dot_string)` (verified to accept a DOT string); a textual outline fallback is rendered if chart rendering is unavailable.
- **Validation:** balanced braces; every label quoted/escaped; node count equals the diagram's declared blueprint nodes; **every edge is checked against its originating blueprint relationship** (sequence pair or prerequisite pair); no orphan or invented edge; no raw HTML in labels.
- No dependency on the `graphviz` Python package or the `dot` binary (both absent here).

## 10. Academic Attribution Strategy (finalized)

- **Two distinct evidence classes in the notes:**
  1. **Direct quotations:** verbatim `ResearchFinding.statement` text, rendered as quotes with their source IDs. They must be byte-for-byte present in the Phase 4 result.
  2. **AI explanations/paraphrases:** student-friendly prose explicitly labelled as AI-written and grounded in the sources listed for that section. They may accurately paraphrase findings, but they are not verified facts.
- **No automatic attribution:** supplying a source to the prompt does **not** establish that the source supports every generated statement. A section's `source_ids` are therefore **not** the union of every digest source; they are the sources tied to the specific findings that the section quotes or explicitly paraphrases (recorded deterministically at assembly from the generation payload's declared finding IDs).
- The generation payload requires the model to declare `finding_ids` it used; the assembly maps those findings to their existing source IDs. A paraphrase without a declared finding is labelled as general AI explanation with no source claim.
- **Preserved claim-to-source relationships:** each quoted finding keeps its original `source_ids`; each declared paraphrase keeps the finding's source IDs.
- **References:** only sources actually cited in the final notes; metadata copied from the Phase 4 source record. Never invented.
- **Insufficient coverage:** if a section has no supporting findings, the notes disclose "limited research coverage" for it rather than implying support.
- **Deterministic validation (hard failures):**
  - Unknown source IDs in sections or references.
  - References not present in the Phase 4 result, or duplicated.
  - Direct quotations that are not verbatim in the Phase 4 finding statements.
  - Declared finding IDs that do not exist, or a finding whose source IDs are missing from the source list.
  - A reference cited by no section.
- **Explicit disclaimer:** automated validation checks structural integrity and attribution links; it does **not** independently prove the factual correctness of every AI paraphrase.

## 11. Structural and Technical Validation Strategy

Structural (hard failures):
- Exactly 7 FAQs; every answer exactly 2 sentences (abbreviation-aware splitter).
- Exactly 10 viva questions, unique, non-empty, no answer field.
- ≥ 1 section; unique ids; ordered; each with ≥ 1 explanation paragraph.
- **Complete blueprint coverage:** every core concept and subtopic appears exactly once across section `covered_refs` plus `concept_summaries`; any uncovered item is a validation issue, never silently dropped.
- References valid and subset of research sources; no duplicates; each reference cited.
- Diagram DOT validated; captions non-empty; every edge matches a blueprint relationship.
- No placeholder text ("N/A", "TBD", "...", "-") in required fields.
- Bounded string/list lengths; no duplicate FAQ questions or viva questions.
- Subject/topic match the blueprint and research.
- Research statements quoted verbatim.
- **Request budget:** `generation.ai_requests <= 12` and `generation.corrective_attempts <= 6`.
- Attribution rules from Section 10 (unknown source IDs, invalid quotations, orphan references).

Technical (advisory flags, never false "verified"):
- Code: `compile(code, "<example>", "exec")` **syntax check only**; generated code is never executed and expected output is marked unverified.
- Arithmetic: restricted `ast` evaluator with explicit safety limits:
  - maximum expression length (e.g., 200 characters);
  - maximum AST node count (e.g., 50) and depth (e.g., 10);
  - numeric magnitude cap (e.g., 1e12) and exponent limits (e.g., base/exponent bounds, no huge powers);
  - allowed nodes only: `Expression`, `BinOp`, `UnaryOp`, `Constant` (int/float), `Add`, `Sub`, `Mult`, `Div`, `Pow`, `USub`, `UAdd`, and parentheses;
  - every other node or operator is rejected explicitly (names, calls, attributes, subscripts, comprehensions, strings, booleans).
- Formula: delimiter balance and placeholder rejection; symbolic verification is **not** available without `sympy` (documented).
- Complexity claims: must contain a recognised Big-O expression when the section is included.

## 12. UI Integration Plan

- After research completes, a "Generate study notes" button (key `notes_btn`) appears only when an in-scope analysis and matching validated research exist; "Clear notes" (key `clear_notes_btn`) beside it.
- Progress: `st.progress` plus status text updated per AI call ("Writing section 2 of 5…", "Preparing FAQs…").
- Result: a notes card (escaped HTML) with sections, followed by `st.graphviz_chart` diagrams with captions, `st.expander` FAQ entries, the viva list, and the reference list.
- **Temporary-notes disclosure:** the UI states that notes are kept only in this browser session and disappear when the session ends (no database in scope).
- Failure: the existing `sm-alert` component with a safe message.
- State: notes cleared on subject change, new analysis, or new research; chat reset does not clear notes (consistent with analysis/research semantics).
- No provider internals or scores displayed.

## 13. Error Handling and Reliability Plan

| Condition | Behaviour |
| --- | --- |
| Blueprint missing/invalid/not in scope | `NotesInputError` with a safe message; no AI call |
| Research missing/invalid/mismatched | `NotesInputError`; no AI call |
| Research without sources or findings | Blocked with an explanation (grounding would be empty) |
| AI output malformed/incomplete | One corrective attempt, then safe `NotesGenerationError` |
| Token limit (`finish_reason=length`) | One corrective attempt with a shorter-output instruction, then safe error |
| Rate limit / network / auth | Existing safe AI errors, no retry |
| Diagram generation failure | Diagram recorded `failed` with an error; notes remain valid with a visible warning |
| Technical example fails verification | Example flagged/removed with a recorded gap; never labelled verified |
| Validation failure | `NotesValidationError`; notes not displayed |

## 14. Dependency and Cost Assessment

- **No new dependencies are required.** `requests`, Streamlit, and the stdlib cover the plan.
- `graphviz`, `sympy`, `matplotlib` are listed in `requirements.txt` but **not installed**; the plan does not depend on them. Enabling them for richer diagrams or symbolic formula checks is a separate owner decision.
- Groq remains the only AI provider (free tier); research providers remain free and keyless. Cost: PKR 0.

## 15. Testing Strategy

- **Unit:** models, outline, digest, content policy, schemas/prompts, generation (fake AI), diagrams, technical checks, assembly, validation (one test per rule), state.
- **Attribution:** unknown source ID rejected; non-verbatim direct quotation rejected; orphan reference rejected; declared finding without existing source rejected; paraphrase labelled and not treated as verified.
- **Coverage:** grouped sections cover every blueprint concept/subtopic exactly once; an uncovered concept is reported as a validation issue.
- **Diagrams:** every edge traces to a blueprint sequence or prerequisite relationship; no chaining; zero-edge diagrams accepted; labels escaped.
- **AST evaluator safety:** over-long expression, too many nodes, too deep, oversized magnitude, oversized exponent, and forbidden nodes (names, calls, attributes, subscripts, strings) are all rejected; only allowed arithmetic evaluates.
- **Budget:** at most 6 initial requests; corrective at most 1 per request; absolute cap 12; auth/rate/network/config failures never retried; truncation retried only once.
- **Integration:** service with fake AI + a real Phase 4 fixture result: happy path; missing research; mismatched subject; corrective recovery; bounded failure; empty research.
- **Security:** prompt injection in research digest/topic delimited as data; HTML escaping in UI; URL scheme restrictions; no secrets in prompts/logs.
- **UI (AppTest):** button visibility rules, rendering, clearing, error display, temporary-notes disclosure.
- **Regression:** the complete existing suite must remain green (371 baseline).
- **Live:** one controlled scripted notes generation (bounded calls) and one final browser acceptance (analysis → research → notes) with evidence artifacts.

## 16. Browser Acceptance Criteria

Desktop 1440×900 and mobile 390×844 in one session:
- Select subject, analyze an unseen topic, run research, generate notes.
- Notes card renders introduction, objectives, sections, examples/formulas where applicable, references.
- Exactly 7 FAQs with 2-sentence answers and exactly 10 viva questions are visible.
- Diagrams render (or a documented fallback appears).
- Every blueprint concept/subtopic is represented.
- The temporary-notes disclosure is visible.
- No raw JSON, no provider internals, no fabricated sources, no placeholder text.
- No horizontal overflow, no page errors, no duplicate submissions.
- Subject switch clears notes; chat remains functional.

## 17. Risks and Mitigations

| Risk | Mitigation |
| --- | --- |
| Large multi-call generation exceeds TPM | Per-section calls, smaller token caps, sequential pacing, progress UI |
| Model omits required fields | Small per-call schemas, strict mode, bounded corrective attempt |
| FAQ sentence counting is brittle | Abbreviation-aware deterministic splitter + unit tests |
| AI invents references | References are deterministic from Phase 4 sources only |
| Diagrams unavailable | DOT is deterministic and testable; chart API verified; text fallback |
| Token/time cost of live acceptance | One final controlled run; offline fakes for routine tests |
| Notes drift from grounding | Section source ids derived from digests; verbatim research quotes validated |

## 18. Measurable Phase 5 Completion Criteria

1. All planned components implemented under `src/studymate/notes/` and the UI.
2. Full offline suite green (existing 371 + new Phase 5 tests), 0 failed, 0 skipped.
3. Exactly 7 FAQs with exactly 2-sentence answers and exactly 10 viva questions validated deterministically.
4. **Claim-to-source attribution:** in the acceptance run, 0 unknown source IDs, 0 non-verbatim direct quotations, 0 orphan references; every section source ID maps to a declared finding and its Phase 4 source.
5. **Complete blueprint coverage:** 100% of the blueprint's core concepts and subtopics represented exactly once across AI sections or deterministic summaries; 0 silently dropped.
6. **Correct diagram relationships:** 100% of DOT edges trace to a blueprint learning-sequence or prerequisite relationship; 0 invented edges; edge styles distinguish the two kinds.
7. **Request budget:** `ai_requests <= 12` with at most 6 initial requests, at most one corrective attempt per request, and no retry on auth/rate-limit/network/configuration failures.
8. **AST evaluator safety:** every limit test (length, node count, depth, magnitude, exponent, forbidden node types) is rejected; generated code is never executed.
9. **Temporary persistence disclosure:** the session-only notice is rendered in the UI and asserted by an AppTest.
10. Every reference traces to a Phase 4 source actually cited; no invented reference.
11. Technical examples carry honest verification statuses.
12. One live scripted generation succeeds with recorded request counts.
13. One browser acceptance run passes on desktop and mobile with persisted evidence.
14. Documentation updated honestly; Phase 6+ untouched.

## 19. Exact Files Expected to Be Created or Modified

Created:
```
src/studymate/notes/__init__.py
src/studymate/notes/errors.py
src/studymate/notes/models.py
src/studymate/notes/outline.py
src/studymate/notes/digest.py
src/studymate/notes/content_policy.py
src/studymate/notes/schema.py
src/studymate/notes/prompts.py
src/studymate/notes/generation.py
src/studymate/notes/diagrams.py
src/studymate/notes/technical.py
src/studymate/notes/assembly.py
src/studymate/notes/validation.py
src/studymate/notes/service.py
src/studymate/notes/state.py
src/studymate/ui/notes_section.py
tests/test_notes_models.py
tests/test_notes_outline.py
tests/test_notes_digest.py
tests/test_notes_generation.py
tests/test_notes_diagrams.py
tests/test_notes_technical.py
tests/test_notes_assembly.py
tests/test_notes_validation.py
tests/test_notes_service.py
tests/test_notes_security.py
tests/test_notes_state.py
tests/test_notes_ui.py
scripts/phase5_live_notes.py
docs/PHASE_5_REPORT.md
```
Modified:
```
src/studymate/config/settings.py      (notes settings: max sections, token caps)
src/studymate/state/session.py        (clear notes on subject change)
src/studymate/ui/layout.py            (render notes section)
assets/styles/main.css               (additive notes styles)
README.md, docs/PHASE_GATES.md        (status only after implementation)
```

## 20. Finalized Owner Decisions

| # | Decision | Final value |
| --- | --- | --- |
| 1 | Research requirement | Validated Phase 4 research is **required** before notes generation |
| 2 | Request budget | Max **6 initial** AI requests; max **1 corrective** per initial request; absolute max **12 HTTP requests** |
| 3 | Section cap | Max **5** main AI-generated sections, with **complete** blueprint coverage |
| 4 | Diagrams | **DOT + `st.graphviz_chart`**, no additional dependencies |
| 5 | Technical checks | **Standard library only**; no SymPy dependency |
| 6 | Persistence | **Session-only**, with a clear temporary-notes disclosure |

Research coverage may be insufficient even when the `ResearchResult` is valid; the notes disclose limited coverage honestly rather than implying support.

### Remaining unresolved technical uncertainties
- `st.graphviz_chart` accepts a DOT string (verified signature), but actual frontend rendering must be confirmed during implementation; the textual fallback is planned.
- Expected generation duration depends on the free tier's TPM limit; the budget is bounded but wall-clock time varies.
- The pypdf deployment decision from the Phase 4 audit is separate and does not affect Phase 5.

## Traceability Table

| Existing requirement | Planned implementation | Verification |
| --- | --- | --- |
| Consume Phase 3 blueprint | `outline.py`, `digest.py` | unit tests; service precondition tests |
| Consume Phase 4 research | `digest.py`, `assembly.py` references | integration tests with a real `ResearchResult` fixture |
| Six subjects, unseen topics | Prompt carries subject context; no whitelist | parametrized tests across the six subjects |
| Introduction / objectives / prerequisites | Objectives and prerequisites reused from blueprint; AI introduction | validation rules + UI tests |
| Ordered concepts/subtopics | `outline.py` follows learning sequence | ordering tests |
| Detailed explanations | `generation.py` per-section strict schema | generation tests with fakes |
| Examples / code / formulas | `technical.py` + content policy | syntax/arithmetic tests; applicability tests |
| Complexity only where applicable | Content policy flag | policy tests |
| Diagrams | `diagrams.py` deterministic DOT | DOT validation + blueprint-relationship tests |
| References actually used | `assembly.py` from cited source ids only | validation tests for unknown/duplicate/orphan references |
| Claim-to-source attribution (quote vs paraphrase) | Section 10 strategy; declared `finding_ids` | attribution validation tests; acceptance run 0 unknown IDs |
| Complete blueprint concept coverage | Grouped outline (`covered_refs`) + deterministic summaries | coverage tests; uncovered item is a validation issue |
| Request budget enforcement | Section 8 budget in service + `GenerationMeta` | budget tests (6 initial, 12 absolute, no-retry categories) |
| AST evaluator safety | Section 11 restricted evaluator | limit tests (length, nodes, depth, magnitude, exponent, forbidden nodes) |
| Temporary session persistence disclosure | `notes_section` notice | AppTest assertion |
| Exactly 7 FAQs, 2 sentences each | FAQ generation + validator | exact-count and sentence-splitting tests |
| Exactly 10 viva questions, no answers | Viva generation + validator | exact-count and no-answer tests |
| Grounded, no invented facts | Verbatim research quotes + labelled AI text | attribution validation tests |
| Honest failures | Error handling matrix | AppTest error-path tests |
| Approved UI preserved | Additive notes section | browser acceptance |
| Zero cost | No new paid services or dependencies | dependency audit + settings tests |
| No Phase 6/7 work | Scope guard in review | file inventory check |

---

**This is a plan only.** No Phase 5 code exists and Phase 5 is **not approved**. The owner must approve this plan (and the decisions in Section 20) before implementation begins.
