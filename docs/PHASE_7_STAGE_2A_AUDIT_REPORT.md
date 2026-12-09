# Phase 7 Stage 2A Audit Report — Deep Architectural and Academic Audit

Date: 2026-12-09  
Project: StudyMate AI (`D:\AI CHATBOT PROJECT\StudyMate_AI`)  
Phase: 7 (Ask StudyMate AI quality upgrade)  
Stage: **2A — Deep architectural and academic audit (read-only)**  
Status: **AUDIT COMPLETE — NO APPLICATION CODE CHANGED — STOPPED FOR OWNER REVIEW**

This report is the Step 2A deliverable only. It does not implement code, does not create knowledge maps, does not start Steps 2B–2F, does not run live Groq calls, and does not inspect `.env`.

## 1. Executive findings

1. **Stage 1 and the current Stage 2 foundation are real and mostly well-bounded.** Ask chat renders assistant Markdown through Streamlit with `unsafe_allow_html=False` (`src/studymate/ui/layout.py`), user text is escaped, and Stage 2 adds a deterministic teaching planner (`src/studymate/ai/teaching.py`), a deterministic conversation-visual selector (`src/studymate/visualization/conversation.py`), per-assistant visual session storage (`src/studymate/state/session.py`), and inline visual rendering (`src/studymate/ui/chat_visual.py`). The prior Stage 2 report records `851 passed, 0 failed, 0 skipped` for the full suite and browser evidence at 1440x900 and 390x844; this Step 2A did **not** rerun pytest or browser tests.

2. **The owner's reported limitation is confirmed by static inspection and a local deterministic probe (no Groq, no network).** The current conversational visual path is effectively a **keyword/family router over existing Phase 6 engines**, not a concept-understanding visual planner.
   - DS probe: `"Explain recursion and how the call stack works in recursive algorithms."` -> `diagram | stack | Stack operations (LIFO)` (wrong pedagogical visual for recursion; selected because DS engine matches `stack` inside "call stack").
   - DS probe: `"Explain step by step how recursion works for factorial."` -> `none` because the conversation cross-subject guard sees PFAI term `recursion` and DS has no `recursion`/`factorial` term, so it suppresses the visual to avoid wrong-subject leakage.
   - PFAI probe: `"Explain recursion and how the call stack works in Python."` -> `diagram | recursion | Recursion and the call stack` (works because PFAI has a fixed factorial trace).
   - PFAI probe: `"Explain how list comprehensions transform and filter data in Python."` -> `diagram | collections | Lists and dictionaries` (generic family, not a comprehension-specific transform/filter visual).

3. **The core gap is architectural, not cosmetic.** The system can select from pre-authored visual families when keywords match, but it cannot reliably:
   - identify the academic concept/relationship being taught (tree of calls, stack frames over time, state transformation, etc.) independently of a family keyword;
   - compose a visual specification for an unfamiliar but representable concept;
   - choose among multiple representation families by pedagogical fit;
   - prove visual-answer consistency beyond "engine returned a safe experience".

4. **The existing Phase 6 engines are valuable reusable assets, but their interface is too narrow for universal visual intelligence.** Engines expose `supports(blueprint)` / `plan(blueprint)` and internally do family keyword detection over blueprint text. `VisualLearningService` asks only the one engine registered for the selected subject. There is no shared concept model, no visual-intent/spec layer, no general-purpose renderer registry beyond `graphviz` / `scene_player` / `ds_step_player`, and no structured AI-produced visual specification path.

5. **Generalization is feasible only with a staged hybrid architecture.** It should keep the existing deterministic engines as fast, trusted renderers/fallbacks; add a subject-aware concept/visual-planning layer; introduce a validated visual-spec intermediate representation; and add a small set of reusable generic renderers/primitives (e.g., call tree/recursion tree, step-state table/trace, flow/state/relationship diagrams, chart/axis primitives where already supported). A "generate arbitrary HTML/JS" path would violate safety constraints and should not be used.

6. **Main risk:** trying to make an LLM invent arbitrary visuals at runtime. That would create cost, latency, hallucination, and security risk. The safe path is bounded: deterministic planning first, optional bounded structured LLM assistance only where schema-validated and necessary, deterministic rendering only.

## 2. Existing architecture map

### 2.1 Runtime/product surfaces

| Surface | Main files | Role | Stage 2 relevance |
|---|---|---|---|
| App entry | `app.py` | Streamlit entry, loads subjects/CSS, renders page | Unchanged path; canonical app on 8512. |
| Main layout | `src/studymate/ui/layout.py` | Chat UI, Ask flow, Analyze/Research/Notes/Visual sections | Stage 2 integration point: builds teaching plan, plans visual, stores visual, renders chat visuals. |
| Chat visual renderer | `src/studymate/ui/chat_visual.py` | Renders stored conversation visual plan inline in assistant message | Renders only safe validated experiences; unsupported -> caption. |
| Visual Learning section | `src/studymate/ui/visual_section.py` | Standalone Phase 6 visual section from current analysis | Reuses same Phase 6 service; has `render_html_experience` wrapper. |
| Scene player | `src/studymate/ui/scene_player.py` | Renders self-contained `html_svg` scene steps via `components.v1.html` | Generic player used by 5 subject engines. |
| DS step player | `src/studymate/ui/visual_section.py` (`_render_html_experience` / wrapper) | Renders DS-specific step payload (`avl/bst/array/linked_list/stack/queue/graph`) | DS-only renderer; not general recursion-call-tree renderer. |

### 2.2 Ask/teaching path (current)

1. User submits question in `layout.py` (`_on_ask` -> `submit_question`).
2. `submit_question` (`state/session.py`) validates subject/topic, appends user message, increments request count.
3. `layout.py` builds history and `teaching_plan = build_teaching_plan(pending_subject, history)`.
4. `layout.py` computes `previous_visual = latest_visual_before(...)` and `visual_plan = plan_conversation_visual(...)` **before** the provider call.
5. If visual is selected, teaching plan is copied with `visual_expected=True`, `visual_title=...`.
6. `AIService.generate_reply(..., teaching_plan=teaching_plan)` builds system prompt (`prompts.build_system_prompt` + adaptive block) and calls provider.
7. Assistant response is stored; visual plan is stored by assistant message index (`set_assistant_visual`).
8. On rerun, messages replay and `render_chat_visual(get_assistant_visual(...))` renders stored plan once.

Key properties:
- No live teaching/visual decision is delegated to the model at runtime except normal answer generation.
- Visual selection is deterministic/local.
- Visual is selected from question/history before answer generation; answer can mention selected visual title.
- Request counting happens at submit time (pre-existing behavior).

### 2.3 Teaching intelligence (current)

`src/studymate/ai/teaching.py` provides:
- 14 intents: definition, beginner, detailed, advanced, step-by-step, code explanation, debugging, math, comparison, real-world, summary, follow-up, exam, conceptual reasoning.
- 3 depths: beginner/intermediate/advanced.
- Follow-up detection via cues/pronoun+short-question heuristic.
- Explicit instruction handling (`explain simply`, `in detail`, `step by step`, `advanced`, `with an example`, `compare`).
- `TeachingPlan` + `build_adaptive_prompt_block`/`build_adaptive_teaching_block`.
- No learner model, no misconception diagnosis, no prerequisite graph, no concept extraction beyond intent cues, no answer-quality self-check.

Assessment: good deterministic first layer for response shape; insufficient for deep concept understanding and visual reasoning.

### 2.4 Visual path (current)

`src/studymate/visualization/conversation.py`:
- Builds minimal `TopicAnalysis` via `conversation_blueprint`: only `schema_version`, `subject`, `original_topic`, `interpreted_topic`, `scope_status=in_scope`, `scope_notes`, empty objectives/concepts/sequence/prereqs/examples/visualisations/technical content, fixed ambiguity.
- Routes by `VisualLearningService().run(blueprint)`.
- Applies decision rules: text-first for definition/summary/exam by default; comparison text-first/unsupported for explicit diagram; follow-up reuses previous visual only when explicit diagram reference; non-diagram follow-up stays text-first; explicit visual request can force attempt.
- Has cross-subject term guard (`_SUBJECT_TERMS`) to prevent wrong-subject leakage.
- Safety: `experience_is_safe` rejects bad kind/renderer/status/fields/markup/dot-source issues; `sanitize_experiences` dedupes/caps max 3.

`src/studymate/visualization/service.py`:
- Builds Tier 0 Graphviz specs (`hierarchy`, `sequence_flow`, `prerequisite_map`) from blueprint via builders/selection/validation.
- Looks up one subject engine from registry.
- If engine supports blueprint, uses `engine.plan(blueprint)` experiences (filtered by kind/title/caption/outline).
- Returns both Graphviz specs and engine experiences.

`src/studymate/visualization/selection.py` / `builders.py`:
- Graphviz selection is structural: needs >=2 core concepts for hierarchy; >=2 learning sequence steps for sequence; prerequisites for prerequisite map.
- Because conversation blueprint leaves concepts/sequence/prereqs empty, Tier 0 Graphviz is usually not helpful for chat unless blueprint comes from real Analyze Topic.

`src/studymate/visualization/engines/*`:
- One engine per subject, keyword/family based.
- Common helpers: `contains_any`, `has_token`, `unsupported_family`, `scene_experience`.
- Scene engines produce server-rendered HTML fragments in `VisualStep.state.html`; scene player displays them.
- DS engine produces stateful payloads for custom DS player.

### 2.5 Structured knowledge already present (underused)

| Source | What it contains | Current use in Ask visual planning |
|---|---|---|
| `config/subjects.json` | 6 subjects, descriptions, default topics | Subject scope/prompt context only; not used for concept-map reasoning. |
| Phase 3 `TopicAnalysis` model (`analysis/models.py`) | rich structured fields: summary, scope, learning objectives, core concepts, subtopics, prerequisites, learning sequence, depth, boundaries, assumptions, ambiguity, examples, recommended visualisations, technical content | Conversation uses only a synthetic minimal TopicAnalysis (topic text only). |
| Phase 3 schema/prompts/service | strict structured analysis generation/validation | Not used by Ask visual path. |
| Phase 4 research | evidence/credibility/organization artifacts | Not used by Ask visual path. |
| Phase 5 notes | sectioned notes, digests, diagram specs, validation | Not used by Ask visual path. |
| Phase 6 Graphviz builders/profiles | concept hierarchy/sequence/prereq maps from real blueprint | Available in service but weak for synthetic chat blueprint. |

This means the project already has structured academic artifacts, but Stage 2 chat visual selection currently bypasses them.

## 3. Six-subject coverage assessment

### 3.1 Subject inventory (configured)

All six configured subjects are present in `config/subjects.json`:
1. Programming for AI
2. Software Engineering
3. Computer Assembly
4. Professional Practices
5. Civics and Economy
6. Data Structures

No subject-scope drift observed.

### 3.2 Existing visual engine coverage (actual)

| Subject | Engine families observed | Visual style | Unsupported families present | Coverage assessment |
|---|---|---|---|---|
| Data Structures | AVL/BST, linked list, stack, queue, bubble/selection/insertion sort, BFS/DFS; broad fallback to BST/unsupported in some cases | DS step player (custom state renderer) | Red-Black, B-Tree, Splay, Trie, Hash Table, Heap/Priority Queue, Segment/Fenwick (with heap-sort nuance) | Good for core linear/tree/sort/traversal demos; **missing recursion call tree/frames, hash tables, heaps, graphs beyond BFS/DFS demo, many DS algorithms**. Also misclassifies "call stack" recursion query as stack LIFO. |
| Programming for AI | variables, conditionals, loops, functions, recursion (factorial), list/dict operations, dataframe filtering, class/object, linear-search algorithm trace | Scene player (code/state/output panels) | ML workflows, concurrency/async, metaprogramming, CPython internals | Good representative traces; **not general execution visualization**. List comprehension maps to generic collections; only fixed examples; no generic call-tree/memory model. |
| Software Engineering | SDLC, agile, requirements, UML class/use-case-ish/sequence, design patterns/architecture, testing, version control, maintenance, metrics, project management, etc. (13 families) | Scene player (static diagrams/flows/tables) | formal methods/model checking, safety-cert certification, cloud/k8s/terraform, compiler construction, reverse engineering | Broadest process-diagram coverage; mostly template/static; limited for unfamiliar SE methods beyond keyword families. |
| Computer Assembly | components, assembly, safety, compatibility, storage, power, cooling, boot, upgrade, peripherals, troubleshooting (11 families) | Scene player (static diagrams/tables) | board-level soldering/micro-repair, overclocking/benchmarking, thermal simulation, data recovery | Good basic educational coverage; static template-level, not dynamic component reasoning. |
| Professional Practices | ethics, conduct, IP, privacy, safety, communication, workplace, legal, CPD, quality, sustainability (11 families) | Scene player (static frameworks/tables/flows) | jurisdiction-specific legal advice, tax/financial advice, clinical ethics protocol, formal disciplinary procedure | Good basic frameworks; no case-specific decision visualization generation. |
| Civics and Economy | branches, lawmaking, elections, constitution, market structures, supply/demand, monetary, fiscal, trade, development, circular flow, macro (12 families) | Scene player (static diagrams/charts/tables) | econometric modeling/forecasting, investment/trading advice, live statistical claims | Good basic civics/econ visuals; charts are illustrative/fixed, not data-driven or concept-general. |

### 3.3 Coverage gaps by academic relationship

| Relationship type needed | Current support | Gap |
|---|---|---|
| Hierarchy/taxonomy | Graphviz hierarchy (real blueprint only); some scene hubs/tables | No chat-time hierarchy from concept extraction. |
| Sequence/process/timeline | Graphviz sequence; many SE/PP/CE/CA static flows | Good for known families; weak for unfamiliar processes. |
| Step-state algorithm trace | DS player + PFAI traces (fixed) | No general step-trace spec; DS recursion absent. |
| Recursion call tree / stack frames | PFAI factorial fixed trace only | Missing in DS and missing as reusable primitive. |
| Data structure memory/layout | DS arrays/lists/stack/queue/trees/graphs | Missing hash table, heap, trie, graph adjacency variants except simple BFS/DFS. |
| Math function/curve/chart | CE line/bar charts fixed | No general function plotting / equation-to-graph pipeline; limited to preset charts. |
| Comparison matrix | Static tables in some engines | No general comparison visual planner. |
| State machine / transitions | Limited/indirect | No generic state-transition renderer. |
| Architecture/component map | SE/CA hubs/diagrams | Template-based only. |
| Decision tree / stakeholder map | PP/ethics style scenes | Template-based only. |

## 4. Visual capability inventory

### 4.1 Reusable components (keep)

- **Tier 0 Graphviz pipeline:** `visualization/{builders,selection,renderer,validation,profiles,service}`. Deterministic, blueprint-validated, useful for real Analyze Topic blueprints.
- **Scene player:** `ui/scene_player.py` + `engines/scene.py` primitives (`svg`, `box`, `arrow`, `table`, `timeline`, `line_chart`, `bar_chart`, `flow`, `tree`, etc.). Safe, self-contained HTML/SVG.
- **DS step player:** `ui/visual_section.py` DS renderer for tree/array/list/stack/queue/graph states.
- **Visual experience model:** `VisualExperienceSpec`/`VisualStep`/`VisualControl` already carry kind/renderer/steps/payload.
- **Conversation safety checks:** forbidden-markup regex, kind/renderer allowlists, dedupe/cap/max 3.
- **Session-state visual storage:** per-assistant index storage and replay.
- **Teaching planner:** deterministic intent/depth/follow-up prompt block.

### 4.2 Current capability limits

- Renderers available to conversation: `scene_player`, `ds_step_player`, `graphviz`.
- No generic "tree with arbitrary labels/edges" renderer API exposed as a visual spec.
- No generic "call stack + call tree + timeline" renderer.
- No generic "state table / trace" renderer.
- No generic "flowchart from node/edge spec" renderer except hand-authored scene code.
- No visual planner that outputs structured specs consumed by generic renderers; engines emit final experiences directly.
- No validation for pedagogical correctness beyond structural/safety checks.

## 5. Current limitations and root causes

### L1 — Keyword/family routing is the primary visual decision mechanism
- **Evidence:** each engine's `plan()`/`_family()` uses `contains_any`/`has_token` over topic/blueprint text; `conversation.py` builds a minimal blueprint from question text and calls `VisualLearningService`.
- **Effect:** unfamiliar phrasing or concepts outside predefined families return `none`/`unsupported` or wrong family.
- **Root cause:** no concept extraction, relation classification, or representation planning layer.

### L2 — DS recursion is both misrouted and blocked
- **Evidence:** local probe showed DS recursion+call stack -> DS stack LIFO; factorial recursion in DS -> none due cross-subject guard.
- **Root cause:** DS engine treats "stack" token as stack data structure; conversation guard includes PFAI term `recursion` but DS has no recursion concept terms and no recursion visual family.
- **Impact:** directly matches owner-reported failure class.

### L3 — Cross-subject guard is a blunt safety patch
- **Evidence:** `_SUBJECT_TERMS` in `conversation.py`; guard returns text-only when another subject has distinctive term and selected subject does not.
- **Effect:** prevents some leakage but also suppresses legitimate cross-subject vocabulary (recursion relevant to DS and PFAI; algorithm terms shared).
- **Root cause:** guard has no concept ownership model or disambiguation.

### L4 — Conversation blueprint discards rich structured context
- **Evidence:** `conversation_blueprint()` sets empty concepts/subtopics/sequence/prereqs/examples/technical content.
- **Effect:** Graphviz builders/selection cannot work; engines see little more than topic strings.
- **Root cause:** Stage 2 minimized integration risk but left analysis artifacts unused.

### L5 — No general visual intermediate representation
- **Evidence:** engines return final `VisualExperienceSpec` with hand-coded HTML/state; no schema for "nodes/edges/frames/axes/series/steps" independent of engine code.
- **Effect:** adding new concepts requires new engine code/family cases; hard to generalize.
- **Root cause:** Phase 6 optimized for safe curated subject engines.

### L6 — No pedagogical visual-fit reasoning
- **Evidence:** `conversation.py` uses intent + explicit request + engine result; no "would a visual materially improve understanding?" model beyond intent buckets.
- **Effect:** some useful visuals missed; some generic visuals selected.
- **Root cause:** missing visual-worthiness and representation selection policy.

### L7 — Correctness validation is structural/safety-only
- **Evidence:** `experience_is_safe` checks markup/fields/kinds; no check that visual corresponds to answer claims.
- **Effect:** wrong-but-safe visual can pass (e.g., stack LIFO for recursion explanation).
- **Root cause:** no semantic alignment check between question/concept plan and visual payload.

### L8 — Follow-up visual behavior is conservative
- **Evidence:** non-diagram follow-ups return text-first unless explicit diagram reference; reuse only when diagram mentioned.
- **Effect:** avoids stale duplicates (good) but may miss "show me the call tree for that factorial example" unless phrased with diagram reference/explicit request patterns.
- **Root cause:** simple follow-up rule.

### L9 — Test coverage encodes current narrow behavior
- **Evidence:** `tests/test_phase7_stage2_chat_visuals.py` expects specific family/title mappings; DS/PFAI engine tests likely assert fixed families.
- **Effect:** protects regressions but can lock in over-specific behavior.
- **Root cause:** Stage 2 acceptance targeted known families.

### L10 — Performance/cost constraints limit live-model visual planning
- **Evidence:** AGENTS/project rules require PKR 0, no paid APIs, Groq only, conservative usage; Stage 2 avoids Groq for visuals.
- **Effect:** any LLM-assisted visual planning must be bounded, optional, and cached/structured.
- **Root cause:** budget/rate-limit constraints.

## 6. Proposed target architecture (for Steps 2B–2F, design only)

### 6.1 Design principles

- **Deterministic-first, safe-always.** No arbitrary model-generated executable code.
- **Structured spec, not raw HTML.** Model may at most emit strict JSON visual spec; renderer remains deterministic.
- **Reuse before replace.** Keep Phase 6 engines and Graphviz as trusted fallbacks.
- **Subject-aware, not subject-fragmented.** Shared planner/validator/renderer core with subject concept packs.
- **Generalize by representation family, not by topic name.** E.g., recursion -> call tree + stack frames; process -> flow steps; comparison -> matrix; trend -> chart.
- **Honest fallback.** If no safe accurate representation exists, explain textually.

### 6.2 Target pipeline

```text
Student question + selected subject + bounded recent history + current artifacts
    -> Teaching planner (existing, extended)
    -> Concept understanding layer
         - concept candidates / entities / relations
         - teaching intent + depth
         - prerequisites/misconceptions (from knowledge map/rules)
    -> Visual worthiness decision
         - none / helpful / essential
         - representation family candidates
    -> Visual planner
         - select family + renderer
         - produce validated VisualSpec (JSON-safe dataclass)
         - max 3 visuals
    -> Spec validator
         - schema/type/bounds/reference/subject/consistency checks
         - no unsafe markup/URLs/scripts
    -> Deterministic renderer(s)
         - existing scene_player / ds_step_player / graphviz
         - new generic renderers for missing families
    -> Explanation-visual alignment check (rules)
    -> Chat integration (stored per assistant message)
```

### 6.3 Proposed component additions (minimal sound set)

| Component | Purpose | Notes |
|---|---|---|
| `visualization/concept_model.py` (or equivalent) | Normalized concept/relationship record | Rule-based extraction from question + subject + knowledge map; optional later LLM assist. |
| `visualization/visual_planner.py` | Maps concept+intent to representation family and spec | Replaces keyword-only routing as primary decision; can consult engines as specialized renderers. |
| `visualization/specs.py` | Typed visual-spec IR (`GraphSpec`, `FlowSpec`, `TraceSpec`, `ChartSpec`, `ComparisonSpec`, etc.) | JSON-safe, strict validation. |
| `visualization/spec_validation.py` | Structural + semantic safety/consistency validation | Extends existing safety checks. |
| `visualization/renderers/*` or extend `engines/scene.py` | Generic deterministic renderers from specs | Reuse scene primitives first. |
| `visualization/knowledge_maps/*` (Step 2B) | Subject concept maps (machine-readable) | Reasoning aid; not whitelist; includes metadata/confidence. |
| `tests/test_phase7_stage2*` additions/replacements | Matrix-driven coverage for decisions/families/generalization | Keep deterministic. |

### 6.4 Representation families to prioritize

1. **Call tree / recursion trace** (DS + PFAI) — highest value for reported failure.
2. **Step-state trace table/panel** (algorithms, code, memory states) — reuse PFAI/DS patterns.
3. **Flowchart / process flow** (SE, PP, CE, CA) — generalize existing scene flow.
4. **Hierarchy/tree graph** (DS trees, concept maps, org/governance structures) — generalize Graphviz/tree scenes.
5. **Comparison matrix** (differences, tradeoffs) — table renderer, text-first by default unless visual adds value.
6. **Simple chart/plot** (CE/econ/math trends) — bounded safe chart spec.
7. **Component/relationship map** (CA/SE) — node-edge labeled diagram.
8. **State transition** (protocols, processes, machines) — node-edge with states.

### 6.5 How to handle unfamiliar concepts safely

- First classify concept into relation family (hierarchy/sequence/recurrence/state-change/comparison/set-membership/spatial component).
- If a generic renderer can represent that family from a validated spec, generate spec.
- If the concept needs domain facts not available/validated (e.g., exact benchmark numbers, live stats, jurisdiction-specific legal flow), do not fabricate; use text explanation or clearly labeled illustrative template.
- Use existing specialized engines when they are a better exact match.
- For unregistered but representable concepts, require a "no dedicated keyword-to-diagram special case" test path.

## 7. Risks and dependencies

| Risk | Impact | Mitigation |
|---|---|---|
| Over-generalization creates wrong visuals | High | Structural + semantic validation; confidence threshold; honest fallback. |
| LLM-generated specs hallucinate structure | High | Keep LLM optional/bounded; strict JSON schema; deterministic validators; no raw code. |
| Regression in approved Stage 1/Phase 6 | High | Preserve existing engines/renderers; add compatibility tests; run full suite before integration. |
| Cross-subject leakage when broadening terms | Medium/High | Replace blunt term block with subject+concept ownership scoring; explicit subject-boundary tests. |
| Performance/latency in chat | Medium | Deterministic planner first; cache/reuse by subject+question hash; no unbounded retries. |
| Groq quota/cost | High constraint | Default no live Groq in tests; bounded live calls only when justified. |
| Streamlit rerun/state bugs | Medium | Keep per-assistant index storage; clear on subject switch/reset; test AppTest flows. |
| Mobile/iframe readability | Medium | Reuse existing responsive players; cap labels/steps; browser acceptance at 390x844. |
| Scope creep into Analyze/Notes/Research | High | Limit Step 2E integration to Ask path except narrowly justified shared utilities. |

Dependencies:
- Step 2B needs owner-approved 2A architecture direction.
- Step 2C depends on 2B concept/coverage model shape.
- Step 2D depends on 2C spec families.
- Step 2E depends on 2D renderer stability.
- Step 2F depends on real browser acceptance and full regression.

## 8. Recommended implementation sequence

1. **2B — Knowledge maps (data + schema only):** create machine-readable per-subject concept maps with concept metadata, prerequisites, misconceptions, representation hints, and evidence/confidence markers. Validate schema and references. No runtime behavior change yet.
2. **2C — Visual planning core:** add concept-understanding + visual-worthiness + representation selection + visual-spec IR + validators. Integrate with existing engines as specialized renderer candidates. Cover recursion/call-tree first as the reported failure.
3. **2D — Generic renderer extensions:** implement missing reusable primitives/renderers (call tree/stack frames/trace table/flow/spec-driven graph as needed). Keep existing scene and DS players.
4. **2E — Ask integration:** wire planner into `layout.py`/conversation path with strict fallback and explanation-visual consistency notes; preserve Stage 1 rendering and session behavior.
5. **2F — Final quality gate:** matrix tests across all 6 subjects, registered/unregistered concepts, positive/negative visual cases, browser acceptance desktop/mobile, full regression, evidence.

## 9. Exact acceptance criteria for subsequent steps

### Step 2B acceptance criteria (knowledge maps)
- A machine-readable schema exists for all six subject knowledge maps.
- Each subject map contains structured concept entries with: id/name, definition, sub-concepts, prerequisites, relationships, misconceptions, teaching approaches, visual representation candidates, and evidence/confidence/source fields.
- Maps include core concepts reflected by `config/subjects.json` and existing Phase 3/5/6 evidence; gaps/uncertain coverage are explicitly labeled.
- Validation tests prove: schema validity, unique IDs, valid cross-references, no out-of-scope subject leakage, no empty required fields.
- No topic-to-diagram hardcoded runtime routing added.
- No app behavior changes required.

### Step 2C acceptance criteria (visual intelligence)
- A deterministic visual planner produces a structured decision record: concept, relation family, visual worthiness, selected representation, reason, fallback reason.
- Planner can handle at least: recursion/call stack, algorithm step trace, hierarchy, process flow, comparison, and "no visual needed" cases.
- A previously unregistered concept test passes through a general family/spec path without adding a dedicated keyword-to-diagram case for that concept.
- Unsafe/invalid specs are rejected by tests.
- Max 3 visuals enforced; duplicates/stale follow-up visuals prevented.
- No arbitrary HTML/JS generation from model output.

### Step 2D acceptance criteria (renderers)
- New/extended renderer(s) can render validated generic specs for the selected families.
- Recursion is visualized correctly as call tree/stack-frame progression (not a generic LIFO stack demo) in at least DS and PFAI contexts.
- Existing Phase 6 engine outputs still render (compatibility tests).
- Mobile/desktop rendering has no overflow in tested cases.
- Visual text/labels escaped/safe; no new unsafe HTML path.

### Step 2E acceptance criteria (Ask integration)
- Ask StudyMate AI shows relevant visual automatically when warranted for supported/representable cases.
- No-visual cases remain clean and text-first.
- Explanation and visual are consistent for tested cases.
- Follow-ups preserve context; no stale/duplicate visuals.
- Stage 1 Markdown/math/code rendering unchanged.
- Analyze Topic/Notes/Research/Visual Learning unaffected.

### Step 2F acceptance criteria (final)
- Test matrix covers all six subjects, registered and unregistered concepts, positive and negative visual cases, and follow-ups.
- Full pytest suite passes with exact reported counts.
- Browser acceptance captures real app evidence at 1440x900 and 390x844 with screenshots.
- No live Groq used for repetitive tests; any live call (if any) is bounded and justified.
- Final report lists commands, counts, failures/limitations, and does not claim owner approval.

## 10. Evidence collected in Step 2A (read-only)

Inspected (non-exhaustive but covering required surfaces):
- Config: `config/subjects.json`.
- Docs/gates: `docs/PHASE_GATES.md`, `docs/PHASE_6_*`, `docs/PHASE_7_STAGE_0_DIAGNOSTIC_REPORT.md`, `docs/PHASE_7_STAGE_1_FINAL_REPORT.md`, `docs/PHASE_7_STAGE_2_FINAL_REPORT.md`.
- Ask/AI: `src/studymate/ui/layout.py`, `src/studymate/ai/teaching.py`, `src/studymate/ai/prompts.py`, `src/studymate/ai/service.py`, `src/studymate/state/session.py`.
- Visualization: `src/studymate/visualization/conversation.py`, `service.py`, `registry.py`, `models.py`, `builders.py`, `selection.py`, `ui/visual_section.py`, `ui/scene_player.py`, `ui/chat_visual.py`, `engines/{base,common,scene,data_structures,programming_ai,software_engineering,computer_assembly,professional_practices,civics_economy}.py`.
- Analysis model: `src/studymate/analysis/models.py`.
- Tests inventory/names: `tests/test_phase7_stage2_chat_visuals.py`, `tests/test_phase7_stage2_teaching.py`, `tests/test_visual_engine.py`, `tests/test_visual_ds_engine.py`, `tests/test_visual_subject_engines.py`.

Local deterministic probe run (no Groq, no network, no `.env`, no app code changes):
- Command-equivalent Python probe using `PYTHONPATH=src;tests` and `plan_conversation_visual(...)` for recursion/list-comprehension/BST cases.
- Observed outputs recorded in Section 1/Finding 2.

Not performed (by instruction):
- No application code edits.
- No pytest runs in Step 2A.
- No live Groq/provider calls.
- No `.env` inspection.
- No git/deploy/install.

## 11. Recommendation / next approval gate

**Recommendation:** proceed to **Step 2B only after owner approval**. Step 2B should produce the six subject knowledge maps as structured reasoning aids (not whitelists), with explicit evidence/confidence fields, because Step 2C's planner needs a stable concept/relationship vocabulary to avoid further keyword-only drift.

**Stop statement:** Step 2A audit is complete. No code was implemented. No Step 2B–2F work was started. Owner review and explicit approval are required before Step 2B.
