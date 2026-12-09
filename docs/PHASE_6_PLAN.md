# Phase 6 Plan — Academic Diagrams and Visual Learning Engine (Revised)

**Status:** PLAN + IMPLEMENTATION. The Phase 6 Graphviz baseline exists in code and has been browser-tested. The interactive subject-engine evolution described here was **implemented and browser-accepted in one consolidated owner-authorized run (2026-12-09)**; **the owner subsequently inspected and approved/closed Phase 6 on 2026-12-09**. See `docs/PHASE_6_REPORT.md` ("Phase 6 Extension") for final results and `docs/PHASE_GATES.md` for the gate record.  
**Date revised:** 2026-12-09  
**Baseline:** Phases 0–5 complete/closed and protected. Phase 6 Graphviz baseline present in `src/studymate/visualization/` + `src/studymate/ui/visual_section.py` with 536 passing tests reported after the label-cap fix and real-browser acceptance evidence in `artifacts/phase6/browser_acceptance/`.  
**Supporting evidence:** `docs/PHASE_6_VISUAL_INTEGRATION_FEASIBILITY.md` (unchanged).  
**Owner authorization:** implementation of all five remaining subject engines was authorized as one consolidated run (no per-subject approval stops). The owner later inspected the result and approved/closed Phase 6 on 2026-12-09.

---

## 1. Project objective and visual-quality standard

### Objective
Evolve StudyMate AI’s Phase 6 Visual Learning section from basic Graphviz/CLI-style diagrams into a **high-quality, subject-specific educational visualization platform** inside the existing Streamlit dashboard, while preserving the existing working baseline and Graphviz fallback.

The system must help a university student understand an unfamiliar topic through visuals that are:
- grounded in the validated Phase 3 `TopicAnalysis` blueprint,
- appropriate to the selected subject,
- interactive where the subject requires it (Data Structures, Programming for AI, Software Engineering),
- explainable (labels/captions/textual alternative),
- safe (no invented relationships/facts, no unsafe rendering),
- usable on desktop and mobile.

### Visual-quality standard (mandatory)

A visual is acceptable only when:
- it explains a real academic concept from the current blueprint/topic;
- it is appropriate for the subject and topic;
- it is visually clear and well-organized;
- it has meaningful labels and annotations;
- interactive controls work when provided for subjects that require interactivity (Data Structures, Programming for AI, Software Engineering);
- it includes a useful explanatory caption;
- it has a textual alternative/outline;
- it does not invent relationships or facts;
- it works inside the real dashboard (`streamlit run app.py`);
- it is usable at desktop and mobile widths.

**Not acceptable as the primary learning visual** for subjects requiring interaction (Data Structures, Programming for AI, Software Engineering): a generic Graphviz box diagram alone (e.g., AVL shown only as left/root/right labels, list comprehension shown only as static flowchart).  
**Basic-visual subjects (explicit scope adjustment):** Professional Practices, Civics and Economy, and Computer Assembly use **basic visuals only**. For these three subjects, acceptance focuses on academic accuracy, clarity, readable labels, appropriate diagrams, and correct dashboard rendering—not advanced interactivity. No advanced interactive engines, complex animations, elaborate simulations, or substantial subject-specific interaction systems are required for these three subjects.

---

## 2. Current Phase 6 baseline (must be preserved)

### Existing implemented baseline
- `src/studymate/visualization/`: models, profiles, builders, renderer, selection, validation, service, errors.
- `src/studymate/ui/visual_section.py`: standalone Visual Learning section.
- `src/studymate/ui/layout.py`: renders Visual Learning after Topic Analysis and before Research/Notes.
- Current visuals: deterministic Graphviz DOT (`hierarchy`, `sequence_flow`, `prerequisite_map`), max 3, blueprint-validated, captions/alt text/textual outline.
- Browser acceptance evidence: `artifacts/phase6/browser_acceptance/` (6 subjects, unseen topics, desktop evidence; viewport-tool limitation documented).

### Existing Phase 5 boundary (unchanged)
Phase 5 owns notes diagrams (`concept_map`, `learning_path`) inside notes. Phase 6 must not move/rewrite/delegate to Phase 5 code. Phase 5 notes and its two diagrams remain unchanged.

---

## 3. Core architectural decision

**ONE SHARED VISUAL ENGINE FOUNDATION + SIX INDIVIDUALLY DEVELOPED SUBJECT-SPECIFIC VISUAL ENGINES.**

- Build the shared foundation first.
- Develop and owner-accept each subject separately.
- Do **not** build all six subject engines simultaneously.
- Do **not** create six disconnected systems.
- Existing Graphviz pipeline remains the **Tier 0 fallback** for every subject.

### Shared foundation responsibilities
- Common visual experience specification/data model.
- Visual planning/selection (blueprint -> visual experiences).
- Common renderer interface and engine registry.
- Interaction/step-state model.
- Shared styling/design tokens (additive CSS).
- Safe data handling/sanitization.
- Accessibility (captions, alt/ARIA where applicable, textual fallback).
- Error handling and fallback to Graphviz/text explanation.
- Stale-result prevention.
- Performance limits.
- Deterministic/testable step generation where possible.

---

## 4. Shared visual engine architecture

### 4.1 Proposed module shape (additive; extends existing package)

```text
src/studymate/visualization/
    __init__.py
    errors.py                  # existing + new visual experience errors
    models.py                  # existing spec models + new VisualExperience models
    profiles.py                # existing subject presentation profiles
    builders.py                # existing Graphviz plan builders (Tier 0)
    renderer.py                # existing DOT renderer (Tier 0)
    selection.py               # existing selection (Tier 0) -> evolved/planner-backed
    validation.py              # existing DOT validation + experience validation
    service.py                 # orchestrates planner/engines/fallback
    planner.py                 # NEW: blueprint -> ordered VisualExperiencePlan
    registry.py                # NEW: subject engine registration/lookup
    state.py                   # NEW (if needed): session keys/helpers for visual state
    fallback.py                # NEW (if needed): Graphviz/text fallback helpers
    engines/
        __init__.py
        base.py                # engine protocol/interface
        data_structures.py     # Stage 2 (advanced interactive)
        programming_ai.py      # Stage 3 (interactive)
        software_engineering.py# Stage 4 (interactive)
        professional_practices.py # Stage 5 (basic visuals only)
        civics_economy.py      # Stage 6 (basic visuals only)
        computer_assembly.py   # Stage 7 (basic visuals only)
    templates/                 # static/sanitized HTML-SVG templates/snippets
    assets/                    # optional local SVG fragments (license-cleared/self-made)

src/studymate/ui/
    visual_section.py          # existing; extended to render multiple experience kinds
```

No existing Phase 6 file is deleted. Existing builders/renderer/validation remain usable. **For Professional Practices, Civics and Economy, and Computer Assembly, prefer existing shared rendering capabilities (Tier 0 Graphviz + simple static templates) and avoid unnecessary new architecture or dependencies.**

### 4.2 Visual experience data model (proposed)

```python
VISUAL_SCHEMA_VERSION = "2.0.0"  # additive evolution; v1 Graphviz specs remain supported
EXPERIENCE_KINDS = ("graphviz", "html_svg", "step_player", "chart", "fallback_text")
INTERACTION_MODES = ("none", "inspect", "step", "simulate")

@dataclass(frozen=True, slots=True)
class VisualStep:
    step_id: str
    title: str
    explanation: str
    state: dict[str, Any]          # JSON-safe, renderer-specific
    focus_ids: tuple[str, ...] = ()

@dataclass(frozen=True, slots=True)
class VisualControl:
    kind: str                      # prev|next|play|pause|reset|speed|toggle
    label: str
    enabled: bool = True

@dataclass(frozen=True, slots=True)
class VisualExperienceSpec:
    experience_id: str
    subject: str
    topic: str
    kind: str                      # graphviz/html_svg/step_player/chart/fallback_text
    title: str
    caption: str
    alt_text: str
    textual_outline: str
    interaction_mode: str          # none/inspect/step/simulate
    controls: tuple[VisualControl, ...] = ()
    steps: tuple[VisualStep, ...] = ()
    payload: dict[str, Any] = field(default_factory=dict)  # sanitized JSON-safe
    renderer: str = ""             # e.g. graphviz, dsa_step_player
    fallback_reason: str = ""
    status: str = "generated"      # generated|failed|fallback

@dataclass(frozen=True, slots=True)
class VisualLearningPlan:
    schema_version: str
    subject: str
    topic: str
    experiences: tuple[VisualExperienceSpec, ...]
    selection_reasons: tuple[str, ...]
    validation: VisualizationValidationSummary
```

**Compatibility rule:** existing `VisualizationSpec`/Graphviz path can remain as Tier 0 output or be wrapped as `kind="graphviz"` experiences.

### 4.3 Planner/selection rules

Input: validated in-scope `TopicAnalysis` (+ subject profile).

Deterministic planning order:
1. If not in-scope or missing core concepts -> no visual experiences.
2. Ask subject engine for supported experiences (subject-specific).
3. Engine may return dynamic/template/step experiences only when blueprint has required inputs.
4. If engine returns none/unsupported/failed validation -> add Tier 0 Graphviz fallback experiences (current hierarchy/sequence/prerequisite where applicable).
5. Cap total experiences (default max 3; owner may relax per subject during later approval, but cap must remain explicit).
6. Record `selection_reasons` for every included/excluded/fallback decision.
7. Never invent nodes/edges/steps not justified by blueprint or supported deterministic template rule.

### 4.4 Renderer interface

```python
class VisualEngine(Protocol):
    subject: str
    def supports(self, blueprint: TopicAnalysis) -> bool: ...
    def plan(self, blueprint: TopicAnalysis) -> list[VisualExperienceSpec]: ...
```

Renderer dispatch by `experience.kind`:
- `graphviz` -> existing `st.graphviz_chart` path.
- `html_svg` / `step_player` / `chart` -> `st.components.v1.html(...)` with self-contained, sanitized HTML/SVG/JS (no external CDN required for core function).
- `fallback_text` -> textual explanation card.

### 4.5 Streamlit integration

- Keep existing layout insertion point in `src/studymate/ui/layout.py`.
- `visual_section.py` reads current analysis via `get_analysis(st.session_state)` and renders only when analysis is in-scope and subject matches.
- Use `st.components.v1.html` for interactive native visuals (no custom component build required initially) for Data Structures, Programming for AI, and Software Engineering.
- For Professional Practices, Civics and Economy, and Computer Assembly, prefer existing shared rendering capabilities (`st.graphviz_chart` / simple static rendered content) and use `st.components.v1.html` only if a simple static template needs it; no complex client-side interaction system.
- Avoid `st.components.v1.iframe` for external sites as primary path.
- For step players, prefer deterministic Python-generated step JSON embedded into HTML; JS only renders/controls state.
- For reruns: store minimal UI state in `st.session_state` keyed by `(subject, topic, experience_id, schema_version)`; clear when subject/topic/analysis changes.
- Never require postMessage back to Python for core learning flow; Python-to-HTML render is enough for MVP.

### 4.6 Safety/accessibility/performance

- Sanitize all blueprint-derived labels before HTML/SVG/DOT injection (escape HTML entities, quotes, backslashes, newlines; disallow raw HTML).
- No `unsafe_allow_html` for untrusted content; use `components.html` with generated safe markup or escaped `st.html` for known-safe shell only.
- No external scripts/images/fonts required.
- Accessibility: caption + `alt_text` + textual outline for every experience; keyboard-focusable controls in HTML players where interactive controls exist (Data Structures, Programming for AI, Software Engineering); visible labels; no color-only meaning.
- Performance caps: max 3 experiences, max steps (e.g., 60) for interactive subjects, max nodes/elements per visual (subject-specific), max payload size; degrade to fallback when exceeded.
- Error handling: per-experience failure becomes fallback card; page remains usable.

---

## 5. Six subject-engine specifications (separate, sequential)

**Scope split (owner-adjusted):** Data Structures, Programming for AI, and Software Engineering receive advanced/interactive visual treatment as specified below. **Professional Practices, Civics and Economy, and Computer Assembly are BASIC VISUALS ONLY** — simple, clear, academically accurate static/template diagrams using existing shared rendering capabilities wherever possible; no advanced interactive engines, complex animations, elaborate simulations, or substantial subject-specific interaction systems.

## 5.1 Subject 1 — Data Structures (highest priority)

### A. Reference analysis
- **AlgoLab (primary):** strong UX reference for step-by-step DSA operations (sorting, stack/queue, linked list, heap, BST, AVL, B-tree, graphs), playback controls, code/step explanation. Repo README claims MIT but LICENSE file was not verified by raw fetch; **no code reuse before license verification**.
- **VisuAlgo:** rich interaction reference; terms explicitly restrict copying/hosting client-side files and creating variants. **Inspiration only**.
- Adopt: step timeline, operation controls, highlighted active nodes/edges, before/after states, pseudocode/explanation panel.
- Do not copy: source code, assets, exact UI, or hosted pages.

### B. Visual feature specification
Implemented visual types (subject engine):
1. **BST operation player** — insert/search/delete (delete cases supported where modeled); nodes highlight compare path; final tree shown.
2. **AVL balancing player** — insert sequence -> balance factor update -> LL/RR/LR/RL detection -> rotation animation; before/after subtree positions.
3. **Linear structure player** — stack push/pop/peek, queue enqueue/dequeue, singly linked list insert/delete/traverse; indexed/arrow layout.
4. **Sorting step player** — bubble/selection/insertion/merge/quick (supported set only) with array bars/cells, comparisons/swaps highlighted.
5. **Graph traversal player** — BFS/DFS on small graph from template/blueprint; visited/frontier/queue/stack state shown.

Minimum controls where applicable: `Prev`, `Next`, `Play/Pause`, `Reset`, speed (optional), step counter, current-step explanation.

### C. Dashboard experience
- Appears in existing Visual Learning section after analysis.
- Layout: visual canvas top, controls row, step explanation panel, caption, textual outline expander.
- Responsive: SVG/canvas scales to width; controls wrap; no horizontal overflow; mobile keeps step text readable.
- Empty/fallback: if topic not supported by DSA engine, show Tier 0 Graphviz + “interactive animation not available for this topic yet” explanation.

### D. Dynamic topic support
- **Fully dynamic:** sequence/hierarchy/prerequisite Graphviz fallback from any blueprint.
- **Template-based + parameterized:** supported operation families (BST insert/search, AVL insert+rebalance, stack/queue ops, linked list basic ops, BFS/DFS, selected sorts) using blueprint examples/sequence/concepts.
- **Supported interactive simulations:** only recognized operation families.
- **Unsupported:** arbitrary novel data structure not mapped to engine (e.g., exotic concurrent structure) -> fallback.
- No fabricated tree edges/rotations; steps generated only by deterministic algorithm rules.

### E. Tests
- Unit: step generators for AVL LL/RR/LR/RL, BST insert/search/delete, stack/queue/linked list ops, BFS/DFS ordering, bounds/caps.
- Integration: blueprint -> planner -> DS engine -> experience spec; fallback when unsupported.
- Browser: AVL rotation topic shows moving/rebalanced nodes and controls; BFS/DFS topic shows step progression; desktop/mobile no overflow.

### F. Owner approval gate
Owner reviews real dashboard for at least AVL rotation + one linear structure + one traversal/sort. Approval required before Programming for AI starts.

## 5.2 Subject 2 — Programming for AI

### A. Reference analysis
- **PyVisualizer (primary):** desired UX (execution/memory/reference visualization) but source/license/API/embed not verified in feasibility pass.
- **Python Tutor (secondary):** confirms feasible mental model (stack frames, variables, objects, pointers) for Python/Java/C/C++/JS; reuse/embed/license not verified.
- Adopt: step-by-step state, variable table, output/list/object state, current line/step explanation.
- Do not build unrestricted arbitrary code execution or claim full parity.

### B. Visual feature specification
1. **Variable/list transformation player** — for list comprehension/filter/map-style examples: shows source items, condition result, transformed value, output list growth.
2. **Loop/condition trace** — iteration index, condition evaluation, branch taken, variable updates.
3. **Function call/recursion stack visual** — stack frames/calls for small supported examples.
4. **Array/dataframe-shape conceptual visual** — for NumPy/ML topics: shape/value transformation diagram (template-based, not full NumPy runtime).
5. **Concept flow fallback** — algorithm/data-flow Graphviz when trace not supported.

Controls: Prev/Next/Play/Reset + step explanation. No live code editing required.

### C. Dashboard experience
- Canvas shows “state table” + “visual objects/list/array” + “step explanation”.
- For list comprehensions: visible input row, current item highlight, predicate true/false, output accumulation.
- Mobile: stacked panels, no horizontal code overflow.

### D. Dynamic topic support
- **Fully dynamic:** Graphviz fallback from blueprint.
- **Template-based:** supported patterns detected from blueprint/technical_content/examples (list comprehension, for-loop accumulation, if/else branch, simple recursion, simple matrix/array transform).
- **Supported interactive simulations:** only recognized patterns with bounded step count.
- **Unsupported:** arbitrary user code, complex imports, external libraries, long-running/unsafe traces -> explicit fallback.

### E. Tests
- Unit: pattern detector, step generator for list comprehension/loop/recursion templates, max-step cap, sanitization.
- Integration: supported topic generates step player; unsupported falls back.
- Browser: list comprehension topic shows per-item evaluation and output growth; desktop/mobile.

### F. Owner approval gate
Owner reviews real dashboard for one list-comprehension trace and one loop/recursion trace. Approval required before Software Engineering starts.

## 5.3 Subject 3 — Software Engineering

### A. Reference analysis
- **Tech in Diagrams:** good reference for clean interactive system/CI-CD diagrams and node explanations. No verified source/API/license/embed permission; inspiration only.
- Adopt: clickable stages/components, short explanations, flow highlighting, failure path toggle.
- Do not copy diagrams/text/assets.

### B. Visual feature specification
1. **CI/CD pipeline board** — stages (source/build/test/deploy/monitor as applicable), clickable stage details, success/failure path.
2. **Architecture/component map** — client/server/API/DB/services relationships from blueprint concepts.
3. **SDLC/process flow** — sequence steps with artifacts/decisions.
4. **Testing workflow visual** — unit/integration/system/acceptance or blueprint-specific test flow.
5. **Data-flow/interaction sequence** — request/response arrows and component responsibilities.

Controls: click-to-inspect nodes/stages, optional step highlight, failure-path toggle where relevant.

### C. Dashboard experience
- Diagram panel with node detail side/below panel.
- Stage selection updates explanation (“what happens here”, “inputs/outputs”, “failure effect”).
- Responsive stacked layout on mobile.

### D. Dynamic topic support
- **Fully dynamic:** fallback Graphviz.
- **Template-based:** pipeline/architecture/SDLC/testing templates with labels from blueprint.
- **Supported interactive simulations:** stage inspection and failure-path highlighting.
- **Unsupported:** highly specialized architecture requiring domain-specific notation -> fallback diagram.

### E. Tests
- Unit: template selection, node/edge mapping from blueprint, failure-path state, sanitization.
- Integration: CI/CD topic yields pipeline experience.
- Browser: CI/CD topic shows clickable stages and test-failure path.

### F. Owner approval gate
Owner reviews CI/CD and one architecture topic in real dashboard.

## 5.4 Subject 4 — Professional Practices (BASIC VISUALS ONLY)

### A. Reference analysis
- **EPC Ethics Toolkit / Ethics Explorer:** reference for ethics education structure, decision exploration, case framing. No reuse/embedding license verified; do not copy content.
- Adopt: clear scenario framing, stakeholder/decision/consequence visibility.
- Do not copy EPC case text or proprietary structure.
- **Scope adjustment:** basic visuals only. No advanced interactive engine, complex animation, elaborate simulation, or substantial subject-specific interaction system.

### B. Visual feature specification
1. **Simple ethical decision tree** — decision node, options, consequences/responsible parties (static/labelled diagram).
2. **Stakeholder diagram** — central decision/situation with affected stakeholders and short impact labels.
3. **Labelled process flow** — e.g., conflict-of-interest handling (identify -> disclose -> recuse/manage/escalate -> document) or other blueprint-supported professional process.

Use existing shared rendering capabilities (Graphviz/Tier 0 and simple static SVG/HTML template rendering already supported by the shared foundation) wherever possible. No click-driven scenario engine required.

### C. Dashboard experience
- Appears in existing Visual Learning section after analysis.
- Simple diagram(s) with clear labels, caption, and textual outline.
- Optional plain legend/annotation block; no complex control panel.
- Responsive: fits width, readable labels, no horizontal overflow on mobile.

### D. Dynamic topic support
- **Fully dynamic:** fallback Graphviz hierarchy/sequence/prerequisite from blueprint.
- **Template-based:** simple decision-tree/stakeholder/process-flow templates populated by blueprint concepts, sequence, examples, and roles where present.
- **Supported:** basic static diagrams only.
- **Unsupported:** topics lacking decision/actor/process structure -> existing Graphviz fallback with textual explanation.
- No invented stakeholders, consequences, or relationships beyond blueprint-supported/template-safe labels.

### E. Tests
- Unit: template/label mapping, sanitization, no-invented-relationship checks, fallback when inputs missing.
- Integration: representative topic yields a basic Professional Practices visual or Graphviz fallback.
- Browser: conflict-of-interest/stakeholder topic renders clearly in dashboard; labels/caption/outline visible.

### F. Owner approval gate
Owner reviews conflict-of-interest and one stakeholder/process visual in real dashboard. Acceptance focuses on academic accuracy, clarity, readable labels, appropriate diagrams, and correct dashboard rendering (not advanced interactivity).

## 5.5 Subject 5 — Civics and Economy (BASIC VISUALS ONLY)

### A. Reference analysis
- **AFDES Civic Academy:** process-explainer reference; observed examples are US-centric. No reuse/embed license verified. Use as process UX inspiration only.
- **EconViz:** circular-flow/supply-demand reference; no reuse/embed license verified. Use as inspiration only.
- **OWID:** open access/openly licensed statement visible; useful as optional cited data/reference source only, not required runtime dependency.
- Adopt: clear process maps and basic educational charts with assumption labels.
- Do not hardcode US-only civics unless topic explicitly requires it.
- **Scope adjustment:** basic visuals only. No advanced interactive engine, complex animation, elaborate simulation, or substantial subject-specific interaction system.

### B. Visual feature specification
Civics:
1. **Simple institutional/process diagram** — roles, steps, checks/hand-offs (from blueprint).
2. **Simple policy lifecycle flow** — problem -> proposal -> decision -> implementation -> review (or blueprint-supported equivalent).
3. **Stakeholder/authority diagram** — who acts, who is affected.

Economy:
4. **Basic supply-demand chart** — labelled axes/curves/points (static educational chart).
5. **Basic circular flow diagram** — households/firms/government/markets flows as labelled diagram.
6. **Basic inflation/purchasing-power chart/flow** — simple labelled chart or cause-effect flow with assumptions noted.

Use existing shared rendering capabilities (Graphviz/Tier 0 and simple static SVG/HTML/chart rendering already supported by the shared foundation) wherever possible. No sliders, parameter simulators, or complex interactive controls required.

### C. Dashboard experience
- Simple visual + caption + textual outline in existing Visual Learning section.
- Every economic chart/flow includes an “illustrative / assumptions” note when applicable.
- Civics visuals include “based on topic blueprint/syllabus context” note.
- Responsive, readable labels, no horizontal overflow on mobile.

### D. Dynamic topic support
- **Fully dynamic:** fallback Graphviz.
- **Template-based:** simple process-flow and basic chart templates populated by blueprint concepts/sequence/examples.
- **Supported:** basic static diagrams/charts only.
- **Unsupported:** country-specific legal process not present in blueprint -> generic process fallback with explicit limitation note.
- No US-specific institutions unless blueprint topic names them.

### E. Tests
- Unit: template/chart mapping, label/assumption presence, sanitization, no-invented-relationship checks.
- Integration: representative civics/economy topic yields basic visual or Graphviz fallback.
- Browser: one civics process and one economy chart/flow render clearly in dashboard.

### F. Owner approval gate
Owner reviews one civics process and one economy basic chart/flow in real dashboard. Acceptance focuses on academic accuracy, clarity, readable labels, appropriate diagrams, and correct dashboard rendering (not advanced interactivity).

## 5.6 Subject 6 — Computer Assembly (BASIC VISUALS ONLY)

### A. Reference analysis
- No complex 3D reference required. Prioritize clear labelled 2D educational diagrams.
- Adopt: labelled component diagrams, connector legends, simple power/data path arrows.
- **Scope adjustment:** basic visuals only. No advanced interactive engine, complex animation, elaborate simulation, or substantial subject-specific interaction system.

### B. Visual feature specification
1. **Simple labelled motherboard diagram** — CPU socket, RAM slots, chipset, PCIe, SATA, power connectors, I/O.
2. **Simple component relationship diagram** — CPU/RAM/GPU/PSU/storage/motherboard connections.
3. **Simple power-flow diagram** — AC input -> PSU -> DC rails/connectors -> components.
4. **Simple data-flow/connector diagram** — storage/RAM/CPU/GPU or connector relationships (conceptual, labelled).
5. **Simple assembly/troubleshooting flow** — ordered safe steps/checks (static flowchart/checklist visual).

Use existing shared rendering capabilities (Graphviz/Tier 0 and simple static SVG/HTML template rendering already supported by the shared foundation) wherever possible. No hover/click path-highlighting system, no animation, no 3D.

### C. Dashboard experience
- Clear labelled 2D diagram with legend/caption and textual outline.
- Mobile: fits width, readable labels, no horizontal overflow.
- No 3D, no heavy assets.

### D. Dynamic topic support
- **Fully dynamic:** fallback Graphviz.
- **Template-based:** known basic component diagrams selected by topic keywords/concepts from blueprint.
- **Supported:** basic static diagrams/flows only.
- **Unsupported:** niche hardware not in template set -> labelled generic component/fallback diagram.

### E. Tests
- Unit: template selection, label coverage, sanitization, fallback when template missing.
- Integration: PSU/motherboard topics map to correct basic template.
- Browser: labels readable, diagram renders correctly in dashboard, no overflow.

### F. Owner approval gate
Owner reviews motherboard and PSU/power-flow basic visuals in real dashboard. Acceptance focuses on academic accuracy, clarity, readable labels, appropriate diagrams, and correct dashboard rendering (not advanced interactivity).

---

## 6. Reference website and licensing boundaries

| Reference | Use allowed in plan | Direct embed | Source reuse | Notes |
|---|---|---|---|---|
| AlgoLab / DSAVisualizer | UX/feature inspiration | Not default | **Only after license verification** | README claims MIT; LICENSE file not verified by raw fetch in feasibility pass. |
| VisuAlgo | Inspiration only | No | No | Terms prohibit copying/hosting client-side files and creating variants. |
| PyVisualizer | UX inspiration only | No (unverified) | No (unverified) | No verified license/API/embed contract. |
| Python Tutor | UX inspiration only | No (unverified) | No (unverified) | No reuse/embedding verification in this pass. |
| Tech in Diagrams | UX inspiration only | No (unverified) | No | No public license/source/API verified. |
| EPC Ethics Toolkit / Explorer | Pedagogy inspiration only | No (unverified) | No | Do not copy content; permission/license not verified. |
| AFDES Civic Academy | Process UX inspiration only | No (unverified) | No | US-centric examples; do not hardcode. |
| EconViz | Interaction inspiration only | No (unverified) | No | No license/embed verification. |
| Our World in Data | Optional cited data/reference source | Not required | Data/content reuse only under verified OWID license/attribution | Open access/openly licensed statement visible; confirm chart/data terms before reuse. |

**Rule:** no external source code/content/assets copied without verified license/permission and attribution record.

---

## 7. Dynamic topic-generation strategy

### Inputs
- Primary: `TopicAnalysis` (subject, topic, concepts, subtopics, sequence, prerequisites, examples, technical_content, recommended_visualisations, boundaries).
- Secondary: Phase 4 research evidence (optional explanation enrichment only).
- Never required: Phase 5 notes.

### Generation decision matrix

| Category | Meaning | Example |
|---|---|---|
| Fully dynamic | Generated directly from blueprint structure | Hierarchy/sequence/prereq Graphviz; concept/decision maps with blueprint labels |
| Template-based | Prebuilt visual template with blueprint-filled labels/steps | PSU/motherboard SVG, CI/CD pipeline, circular flow, ethics decision tree frame, basic economy chart |
| Reusable interactive engine | Deterministic engine renders many topics within supported family (required for DS/PFA/SE only) | DSA step player, list-transform trace, CI/CD failure-path interaction |
| External visual integration | Third-party site/embed | **Not planned as required**; optional external reference link only if verified/safe |

**Scope adjustment:** Professional Practices, Civics and Economy, and Computer Assembly use Fully dynamic / Template-based basic visuals only. They do **not** use reusable interactive engines, complex animations, elaborate simulations, or substantial subject-specific interaction systems.

### Non-fabrication rule
- Node/edge/step must be justified by blueprint data or deterministic rule of the selected template/engine.
- If required data is missing, omit the element or use fallback.
- Prerequisite edges remain only when explicitly supported by blueprint (existing rule preserved).

---

## 8. Technology and dependency decisions

### Default (preferred, PKR 0)
- Python stdlib + existing project dependencies.
- Existing Streamlit (`st.graphviz_chart`, `st.components.v1.html`, session state).
- Self-contained HTML/SVG/CSS/JS generated server-side.
- Existing Graphviz fallback.

### No new dependencies by default
A new dependency is allowed only with owner approval and written justification.

| Candidate | Needed? | License/cost | Decision |
|---|---|---|---|
| Plotly | Optional for richer charts | MIT, free | **Not required now**; inline SVG/JS or existing Graphviz fallback first |
| Altair/Vega | Optional | BSD, free | Not required now |
| NetworkX | Optional graph algorithms | BSD, free | Not required; small graph logic can be stdlib |
| Manim | No | MIT but heavy/runtime complexity | Reject |
| React/Vue build toolchain | No for MVP | free but adds build complexity | Reject for MVP |

### Dependency gate (if ever proposed)
For every new dependency specify: necessity, license, cost, maintenance, security, dependency-free alternative. No paid APIs/billing/credit cards.

---

## 9. Safety and accessibility

### Safety
- Treat blueprint/research text as untrusted.
- Escape HTML/SVG/DOT text; no raw script injection; no `unsafe_allow_html` on untrusted strings.
- No external JS/CSS/CDN required for core visuals.
- No secrets, no `.env` access, no provider details in visual payload.
- No arbitrary code execution sandbox for Programming for AI; only constrained pattern traces.

### Accessibility
- Every visual has caption, alt text/ARIA label, and textual outline.
- Keyboard-operable controls (tab/enter/space) in HTML players.
- Visible focus styles; color not sole meaning.
- `aria-live` for step explanation updates where appropriate.
- Mobile-readable labels and stacked layout.

### Fallback/error handling
- Per-visual failure -> fallback card/text/Graphviz.
- Missing support -> honest “interactive visual not available for this topic yet” + fallback.
- Never show broken raw internal payload to end user.

---

## 10. Ordered implementation stages

| Stage | What | Subjects | Files/modules likely | Tests | Browser acceptance | Dependencies | Risks |
|---|---|---|---:|---|---|---|---|
| 0 | Revised plan approval (this doc) | all | docs only | n/a | n/a | none | ambiguity |
| 1 | Shared foundation (models/planner/registry/renderer dispatch/fallback/state) | all | `visualization/{models,planner,registry,service,validation,state,fallback}.py`, `ui/visual_section.py` | unit+integration; all existing tests green | existing Graphviz visuals still render for 6 subjects | none | regression |
| 2 | Data Structures engine | DS | `engines/data_structures.py`, templates/player, tests | AVL/BST/linear/sort/graph unit tests | AVL rotation + traversal/linear demo in real dashboard | none | wrong animation |
| 3 | Programming for AI engine | PFA | `engines/programming_ai.py` | pattern/trace/fallback tests | list comprehension + loop/recursion trace | none | overclaim parity |
| 4 | Software Engineering engine | SE | `engines/software_engineering.py` | template/selection/failure-path tests | CI/CD clickable stages/failure path | none | shallow visuals |
| 5 | Professional Practices basic visuals | PP | `engines/professional_practices.py` (simple template mapping only), existing shared renderers | template/label/sanitization/fallback tests | basic ethical decision tree/stakeholder/process diagram renders clearly in dashboard | none | invented ethics facts |
| 6 | Civics and Economy basic visuals | CE | `engines/civics_economy.py` (simple template mapping only), existing shared renderers | mapping/label/assumption/sanitization/fallback tests | one civics process and one economy basic chart/flow render clearly in dashboard | none | misleading simplification/US bias |
| 7 | Computer Assembly basic visuals | CA | `engines/computer_assembly.py` (simple template mapping only), optional local SVG assets | template/label/sanitization/fallback tests | motherboard/PSU labelled 2D diagram renders clearly in dashboard | none | cluttered labels |
| 8 | Final cross-subject hardening | all | CSS/tests/docs | full regression + new visual tests | 6 subjects desktop/mobile, unseen topics; DS/PFA/SE interactive checks; PP/CE/CA basic-visual clarity checks | none | stale state/perf |

**Rule:** no stage starts before owner authorizes implementation; no next subject stage starts before owner accepts previous subject’s real visual quality.

---

## 11. Unit and integration testing strategy

### Shared foundation
- Model serialization/validation for VisualExperienceSpec/Step/Control.
- Planner selection reasons and fallback behavior.
- Registry resolves subject engine.
- Sanitization rejects/escapes unsafe payloads.
- Stale-state keys change on subject/topic/blueprint change.

### Per subject
- Engine `supports()` and `plan()` deterministic tests.
- Supported family produces expected structure/labels (and step/element counts for interactive DS/PFA/SE engines).
- Unsupported topic returns no experience or explicit fallback.
- No invented relationships/nodes beyond blueprint/template rules.
- Caps enforced (steps/nodes/payload where applicable).
- For PP/CE/CA (basic visuals only): verify simple template mapping, readable labels, assumption/legend presence where applicable, and clean fallback; no interaction-system tests required.

### Integration
- `TopicAnalysis -> service -> renderable experiences` for representative and unseen-topic fixtures.
- Graphviz fallback remains available when engine fails.
- UI AppTest: visual section renders for in-scope analysis, hides when out-of-scope/mismatch.

### Regression
- Existing 536+ baseline tests must remain green (or higher with new tests; no regressions).

---

## 12. Browser acceptance

For every subject stage:
- Run real app: `streamlit run app.py`.
- Real workflow: select subject -> enter unseen relevant topic -> Analyze Topic -> Visual Learning.
- Verify visual appears in existing dashboard (not external link).
- Verify labels, captions, textual outline, fallback behavior, and correct dashboard rendering.
- For Data Structures, Programming for AI, and Software Engineering: verify required controls/interactions work (step/play/reset/click-inspect/failure-path as specified).
- For Professional Practices, Civics and Economy, and Computer Assembly: verify basic-visual clarity/academic accuracy/readable labels/appropriate diagram only (no advanced interactivity required).
- Verify no console errors/tracebacks/overflow.
- Capture desktop (1440x900) and mobile (390x844) screenshots when viewport tooling supports it; if not, record actual viewport and limitation honestly.
- Save evidence under `artifacts/phase6/visual_quality/<subject>/`.

Final cross-subject acceptance: all 6 subjects, unseen topics, stale-state switch checks, Phase 5 notes unaffected.

---

## 13. Visual-quality acceptance criteria

A subject passes only when:
1. Technical tests pass.
2. Real browser acceptance passes.
3. Visual clearly teaches the concept (not just structure).
4. For Data Structures, Programming for AI, and Software Engineering: required interactions/controls work for the subject’s visual type.
5. For Professional Practices, Civics and Economy, and Computer Assembly (basic visuals only): academic accuracy, clarity, readable labels, appropriate diagrams, and correct dashboard rendering are sufficient; no advanced interactivity is required.
6. Labels/annotations/captions/textual alternative are present.
7. No invented facts/relationships.
8. Desktop/mobile usable.
9. Owner explicitly approves visual quality.

---

## 14. Owner approval gates

1. **Revised plan approval (this document):** required before any implementation.
2. **Stage 1 foundation approval:** shared engine/fallback parity evidence.
3. **Stage 2 Data Structures approval:** owner inspects real AVL/DS visuals (advanced interactive).
4. **Stage 3 Programming for AI approval:** owner inspects real trace visuals (interactive).
5. **Stage 4 Software Engineering approval:** owner inspects real interactive diagrams.
6. **Stage 5 Professional Practices approval:** owner inspects real basic visuals (accuracy/clarity/labels/rendering).
7. **Stage 6 Civics and Economy approval:** owner inspects real basic visuals (accuracy/clarity/labels/rendering).
8. **Stage 7 Computer Assembly approval:** owner inspects real basic visuals (accuracy/clarity/labels/rendering).
9. **Stage 8 final Phase 6 acceptance:** owner reviews full cross-subject evidence. Phase 6 remains unapproved until this explicit approval.

No subject starts before prior gate passes.

---

## 15. Risks and limitations

- **License risk:** AlgoLab MIT claim not fully verified by LICENSE file fetch; VisuAlgo reuse prohibited by terms. Mitigation: inspiration-only unless license verified.
- **Scope risk:** “PyVisualizer parity” is unrealistic. Mitigation: constrained supported pattern traces + honest fallback.
- **Correctness risk:** animated algorithms may be wrong. Mitigation: deterministic step generators with golden tests.
- **UX risk:** too much animation clutter. Mitigation: simple controls, clear labels, textual explanation.
- **Performance/rerun risk:** Streamlit reruns can reset component state. Mitigation: stable keys and minimal state.
- **External reference risk:** sites may block iframe/change. Mitigation: no required external embeds.
- **Country-context risk (Civics):** US-centric examples. Mitigation: blueprint-driven, neutral unless topic specifies.
- **Economics oversimplification:** misleading models. Mitigation: assumptions label and bounded parameters.
- **Viewport verification tooling:** browser tool may not resize exactly to 1440x900/390x844; record actual viewport honestly.

---

## 16. Explicit out-of-scope items

- Any Phase 7 feature.
- Rewriting Phase 5 notes or notes diagrams.
- Paid APIs/services/billing/credit cards.
- Unrestricted Python code execution sandbox.
- 3D Computer Assembly engine.
- External embed dependency required for core functionality.
- Copying VisuAlgo/third-party proprietary code/assets without verified permission.
- Database/auth/deployment/voice features.
- Modifying `.env` or exposing secrets.
- Git/deploy operations.

---

## 17. Implementation checklist (state as of 2026-12-09)

- [x] Revised plan recorded.
- [x] Stage 1 shared foundation implemented with no regression to baseline (suite now 724 passed).
- [x] Graphviz fallback preserved.
- [x] DS engine behavior preserved; owner-approved behavior untouched (formal Phase 6 approval still pending).
- [x] PFA engine implemented and browser-accepted (per-subject approval not requested, per consolidated directive).
- [x] SE engine implemented and browser-accepted.
- [x] PP engine implemented and browser-accepted.
- [x] CE engine implemented and browser-accepted.
- [x] CA engine implemented and browser-accepted.
- [x] Final cross-subject browser evidence captured (`artifacts/phase6/final_acceptance/`).
- [ ] Owner explicitly approves Phase 6 closure.

**Implementation was performed in a consolidated owner-authorized run on 2026-12-09; final results are in `docs/PHASE_6_REPORT.md`. `.env` was not accessed. No Git operations, deployment, paid services, new dependencies, or Phase 7 work occurred.**