# Phase 6 Visual Integration Feasibility Investigation

**Status:** FEASIBILITY INVESTIGATION ONLY (no implementation).  
**Date:** 2026-12-09  
**Scope:** How StudyMate AI could evolve the existing Phase 6 Visual Learning experience into a more interactive, subject-specific, dashboard-native learning experience.  
**Constraint:** No source code, tests, config, requirements, `.env`, Git, deployment, or Phase 7 changes were made. This report is the only file created.

## Evidence basis (what was actually inspected)

### Project (local, read-only)
- `app.py`, `src/studymate/ui/layout.py`, `src/studymate/ui/visual_section.py`, `src/studymate/ui/notes_section.py` (presence/role confirmed via tree/imports), `src/studymate/analysis/models.py`, `src/studymate/visualization/{builders,renderer,selection,validation,service,profiles,models,errors}.py`, `docs/PHASE_6_PLAN.md`, `docs/PHASE_GATES.md`, tests/artefact tree.
- Latest reported/executed project evidence in this session: full regression `536 passed, 0 failed` (after a small Phase 6 label-cap fix during browser acceptance) and real dashboard browser acceptance at `http://localhost:8512` for all 6 subjects.

### External references (fetched)
- PyVisualizer: `https://pyvisualizer.dev/` (fetched; page content not meaningfully extractable via static fetch/SPA-like result; no license/API/source verified).
- Python Tutor: `https://pythontutor.com/` (fetched; confirms Python/Java/C/C++/JavaScript visual execution; no embed/API/license terms verified from this page alone).
- DSAVisualizer (AlgoLab): `https://algolab.rajpurohit.me/` and GitHub `https://github.com/RamcharanRajpurohit/DSAVisualizer` (fetched). README states “MIT License. See the `LICENSE` file for details.”; raw `LICENSE` file URL returned 404 on `main` during fetch (license file presence not verified by raw fetch).
- VisuAlgo: `https://visualgo.net/en` (fetched). Terms page content (on site) explicitly states: do not download client-side files and host on your website (plagiarism), no permission to fork/create VisuAlgo variants; personal offline copy of client-side VisuAlgo acceptable.
- Tech in Diagrams: `https://techindiagrams.cloud/` (fetched). Marketing/content site; no public API/repo/license/embed policy visible in fetched content.
- EconViz: `https://econviz.org/` (fetched). Interactive narrated macro visualizations/simulators; no public API/repo/license/embed policy visible in fetched content.
- Our World in Data: `https://ourworldindata.org/` (fetched). States “All free: open access and openly licensed”; site also exposes search agent endpoint metadata. Chart reuse/embed specifics not fully verified here (would need license page).
- EPC Engineering Ethics Toolkit: `https://epc.ac.uk/resources/toolkit/ethics-toolkit/` and `.../ethics-explorer/` (fetched). Ethics Explorer is an EPC web tool embedded on EPC page (`https://engineeringethics.epc.ac.uk/` link shown); no reuse/API/source license verified.
- AFDES Civic Academy: `https://afdes.org/civic-academy` (fetched). Civics/political-process interactive explainers (US-focused examples visible: Electoral College, Congress, Supreme Court appointments, federal budget, etc.); no reuse/API/license/embed policy verified.

### Not verified (important)
- PyVisualizer source code, license, embed policy, API, or integration contract (web search unavailable in this environment; static fetch inconclusive).
- techindiagrams source/license/embed headers (CSP/X-Frame-Options) — not verified by header inspection.
- EconViz source/license/embed policy.
- EPC/AFDES content licenses and embed permissions.
- VisuAlgo source repository/license (official site terms are restrictive regardless).
- Any paid/free-tier pricing changes after fetched pages; no paid services considered.

---

## Section A — Executive conclusion

### Is this technically possible?
**Yes, partially now; fully “impressive + interactive + subject-specific” is feasible only with a staged, hybrid approach.**

- **Possible now (low risk, PKR 0):** keep the current deterministic Graphviz-based Phase 6 engine as the safe fallback and improve visual richness inside the existing dashboard using Streamlit-native rendering (`st.graphviz_chart` already used), `st.components.v1.html` for self-contained HTML/SVG/JS visualizations, and optional free Python chart libs already common in Streamlit ecosystems (but no new deps without approval; Plotly/Altair are common, not assumed installed/approved).
- **Possible with care (medium risk):** native, StudyMate-owned interactive visual engines for selected subjects (Data Structures, Programming for AI, simple economics/civics flows) driven by Phase 3 blueprint + curated rule-based templates.
- **Direct embedding of the named reference websites is NOT the recommended primary path.** Most are either not verified for embedding/licensing, have restrictive terms (VisuAlgo), or would create brittle dependency, CSP/iframe uncertainty, and no reliable data contract.
- **Open-source reuse is feasible only where license is verified.** DSAVisualizer/AlgoLab is the only inspected candidate with an MIT statement in README (but LICENSE file not verified by raw fetch). VisuAlgo is explicitly restricted by terms.

### Recommended overall architecture
**Hybrid “Blueprint Visual Planner + Subject Renderers + Fallbacks” inside the existing Streamlit dashboard.**

1. Keep existing `VisualLearningService`/DOT pipeline as **Tier 0 fallback** (already working, tested).
2. Add a **Visual Planner** that maps `TopicAnalysis` (+ subject) to a `VisualExperienceSpec` (not just DOT): diagram type, renderer, interaction mode, data payload, explanation steps.
3. Add **subject-specific renderer adapters**:
   - Tier 1: native static/rich diagrams (SVG/Graphviz/Plotly-style) generated from blueprint.
   - Tier 2: native interactive HTML/SVG/JS components (Streamlit `components.html`) for step-by-step simulations (DSA, simple process flows).
   - Tier 3: optional external link/reference card (never required) only when a safe embed is verified; default is no external dependency.
4. Render in existing `visual_section.py` as a standalone section (already present), preserving Phase 5 notes/diagrams untouched.

This gives “impressive” visuals where we control them, and safe fallback where we cannot.

---

## Section B — Six-subject feasibility matrix

Legend: **PASS** = feasible/low-risk, **WARNING** = feasible with constraints/verification needed, **NOT FEASIBLE** = not recommended/blocked.

| Subject | Reference website | Direct embedding feasibility | API availability | Open-source reuse feasibility | Licence status | Native implementation feasibility | Recommended integration approach | Main limitations |
|---|---|---|---|---|---|---|---|---|
| Programming for AI | https://pyvisualizer.dev/ (primary), https://pythontutor.com/ (observed alternative) | **WARNING/NOT VERIFIED** (no embed policy/CSP/header verification; SPA fetch inconclusive for PyVisualizer) | **NOT VERIFIED** | **NOT VERIFIED** for PyVisualizer; Python Tutor source/licensing not verified in this pass | **NOT VERIFIED** | **PASS (limited scope)** for algorithm/step traces; **WARNING** for full Python runtime visualization | Native StudyMate “execution concept visualizer” for selected patterns (lists/loops/recursion/data-flow) + Tier 0 DOT fallback; no direct embed by default | Full Python execution sandbox/visualizer is complex; arbitrary code execution is risky; dynamic unseen-topic code tracing needs constrained templates |
| Software Engineering | https://techindiagrams.cloud/ | **WARNING/NOT VERIFIED** (iframe/CSP/XFO unknown) | **NOT VERIFIED / likely none public** | **NOT FEASIBLE (no source found)** | **NOT VERIFIED** | **PASS** | Native SVG/HTML diagram renderer (architecture, CI/CD, lifecycle, component maps) driven by blueprint + curated templates | No direct data contract; “impressive” interactivity must be built; avoid claiming parity with reference site |
| Computer Assembly | (basic diagrams; no single required external engine) | **N/A** | **N/A** | **WARNING** (icons/images must have compatible licenses) | **N/A for reference** | **PASS** | Native labelled SVG component diagrams (motherboard/CPU/RAM/GPU/PSU/power-data flow) with simple hover/click annotations | Need rights-cleared assets or hand-drawn SVG; avoid photorealistic 3D; dynamic generation limited to known component templates |
| Professional Practices | https://epc.ac.uk/resources/toolkit/ethics-toolkit/ and /ethics-explorer/ | **WARNING/NOT VERIFIED** (Ethics Explorer exists as separate URL; embed permission/CSP unknown) | **NOT VERIFIED** | **NOT FEASIBLE** without permission/license | **NOT VERIFIED** (EPC content; assume restricted unless stated) | **PASS** | Native decision-tree/scenario flow visualizer (blueprint-driven dilemmas, stakeholders, consequences) + static case-study cards | Must not copy EPC content; ethical scenarios for unseen topics need template/rule generation; avoid US/UK-only framing unless topic requires |
| Civics and Economy | https://afdes.org/civic-academy, https://econviz.org/, https://ourworldindata.org/ | **WARNING** for AFDES/EconViz (embed/license unknown); **WARNING** for OWID chart embeds (license open but embed technical/policy details need verification) | **PARTIAL** (OWID has data/search affordances; not a drop-in “render this topic” visual API) | **WARNING** (OWID open-licensed content is reusable with attribution; code/data reuse details need verification) | **OWID: PASS/WARNING (open access/licensed, attribution required)**; AFDES/EconViz: **NOT VERIFIED** | **PASS** | Native civics process diagrams + simple economy charts/simulators (supply-demand, circular flow) using blueprint variables; OWID as optional cited external reference/data source, not embedded dependency | US-centric AFDES examples unsuitable as default for all syllabi; EconViz is macro/MMT-framed and not a general embed engine; dynamic charts need careful data sourcing |
| Data Structures | https://algolab.rajpurohit.me/ (primary), https://visualgo.net/en (reference) | **WARNING/NOT VERIFIED** (iframe/CSP unknown) | **NOT VERIFIED / likely none** | **AlgoLab: WARNING** (README says MIT but LICENSE file not verified by raw fetch); **VisuAlgo: NOT FEASIBLE** by terms | **AlgoLab: WARNING (MIT claimed, unverified file)**; **VisuAlgo: restrictive terms** | **PASS** (best candidate) | Native DSA animation engine (step engine + SVG/canvas renderer) inspired by references; optionally reuse small MIT-verified algorithms/snippets only after license verification | Full parity with AlgoLab/VisuAlgo is high effort; VisuAlgo cannot be copied/forked; dynamic arbitrary DS topics need supported operation templates |

---

## Section C — Dashboard integration architecture

### How it fits the existing StudyMate app (actual structure)

Current real flow (inspected): `app.py` -> `render_page()` in `src/studymate/ui/layout.py`. Layout already renders:
1. chat workspace
2. Phase 3 Topic Analysis (`render_topic_analysis`)
3. **Phase 6 Visual Learning (`render_visual_learning`)** — standalone, after analysis
4. Phase 4 Research (`render_research`)
5. Phase 5 Notes (`render_notes`)

This is the correct insertion point. The new visual experience should **extend** `visual_section.py` and `visualization/` without moving or rewriting Phase 5.

### Proposed integration (additive)

```mermaid
flowchart TD
    A[Student selects subject + enters topic] --> B[Phase 3 Analysis Service]
    B --> C[Validated TopicAnalysis blueprint]
    C --> D[Phase 4 Research Evidence]
    C --> E[Visual Planner / Selector]
    D -. optional context .-> E

    E --> F{Experience type}
    F -->|Tier 0| G[Existing Graphviz Spec Builder]
    F -->|Tier 1| H[Rich static SVG/diagram builder]
    F -->|Tier 2| I[Interactive HTML/SVG/JS payload builder]
    F -->|No safe renderer| J[Fallback explanation card]

    G --> K[Validation + Safety checks]
    H --> K
    I --> K
    J --> K

    K --> L[visual_section.py]
    L --> M[st.graphviz_chart]
    L --> N[st.components.v1.html / custom component]
    L --> O[textual outline + captions + controls]

    M --> P[Existing Streamlit Dashboard]
    N --> P
    O --> P

    P --> Q[Phase 5 Notes remains separate]
```

### Exact integration points

- **Extend, not replace:** `src/studymate/visualization/service.py` can orchestrate planner + renderer selection; keep current DOT builders as fallback.
- **New modules (proposed, not implemented):** `planner.py` (maps blueprint->experience), `specs/` or `engines/` per subject, `renderers/html.py` or `renderers/streamlit.py`, `fallbacks.py`.
- **UI:** `visual_section.py` continues to own rendering. It should render a list of `VisualExperience` items:
  - `kind=graphviz` -> existing `st.graphviz_chart` path.
  - `kind=html_svg` -> `st.components.v1.html(...)` with sanitized/self-contained HTML.
  - `kind=external_link` (rare, verified only) -> plain link card, never required.
- **State:** use existing analysis state (`get_analysis`) as source of truth. No separate stale cache needed initially; render from current in-scope analysis. If caching is added later, key by `(subject, original_topic, schema_version, blueprint hash)`.
- **Stale prevention:** existing guard in `visual_section.py` already checks selected subject and in-scope analysis; keep this guard.
- **Phase 5 isolation:** do not import or change `studymate.notes.diagrams`; keep notes section call after visual section as currently arranged.

### Streamlit rendering mechanics (feasibility)

- `st.graphviz_chart` — already used; supports DOT rendering (works in current app).
- `st.components.v1.html(html, height=..., scrolling=...)` — can render self-contained HTML/SVG/JS (suitable for animations/step controls) without new Python package. Requires careful JS size/safety and no external CDN dependency for core function.
- `st.components.v1.iframe` — can embed external URL but subject to browser/CSP/XFO and external availability; not recommended as primary.
- Custom Streamlit component (frontend build) — powerful but adds build/dependency/maintenance complexity; avoid unless HTML component is insufficient.

**Recommendation:** start with `st.components.v1.html` for interactive native visuals; avoid custom component build unless necessary.

---

## Section D — Recommended technology

## Per-subject recommendation

| Subject | Recommended tech (PKR 0) | Why | Verification |
|---|---|---|---|
| Programming for AI | Native Python-generated step model + HTML/SVG/JS renderer via `st.components.v1.html`; optional static Graphviz flow fallback | Can visualize concept flows, variable-state tables, array/list transformations, recursion trees for supported patterns without external service | Streamlit component mechanism is standard; PyVisualizer not verified for reuse/embed |
| Software Engineering | Native SVG/HTML diagrams (boxes/arrows/swimlanes), generated from blueprint; Mermaid/Graphviz fallback | CI/CD, layers, client-server, components map well to deterministic diagrams | Tech in Diagrams gives UX inspiration only; no reuse rights verified |
| Computer Assembly | Hand-authored SVG templates + label overlays + clickable hotspots (HTML/SVG) | Basic educational diagrams need clarity, not 3D; fully local/free | No external dependency required |
| Professional Practices | Native decision-tree/flowchart engine (SVG/HTML/JS) with scenario cards from blueprint | Ethics/professional dilemmas are structured decisions/stakeholders/consequences | EPC Ethics Explorer is reference for pedagogy only; no content reuse verified |
| Civics and Economy | Native process-flow SVG for civics; simple chart/simulator via inline JS (or Plotly if already approved later) for supply-demand/circular flow. OWID as cited data/reference only | Civics needs process clarity; economics needs small interactive parameter controls | EconViz/AFDES not embed-verified; OWID states open access/openly licensed |
| Data Structures | Native step-animation engine (Python builds step JSON; JS renders arrays/trees/graphs) + existing Graphviz fallback | Best ROI for “wow” factor: AVL rotations, stacks/queues, BFS/DFS, sorting steps | AlgoLab demonstrates feasibility; README claims MIT but LICENSE file not raw-verified; VisuAlgo terms restrict reuse/fork/hosting |

### Libraries/frameworks worth considering (only if approved later)

- **No new dependency required for MVP:** Python stdlib + existing Streamlit + inline HTML/SVG/JS.
- **Optional (free/open source):** Plotly (`plotly` + `st.plotly_chart`) for economics charts; Altair/Vega-Lite for simple charts; NetworkX only if already present/not needed (not required). None are required now.
- **Avoid for this phase:** paid chart services, hosted embed SDKs, heavy 3D/WebGL stacks, external JS CDNs required at runtime.

### Official/primary links
- StudyMate local app entry: `app.py` (local)
- DSAVisualizer (AlgoLab): https://algolab.rajpurohit.me/ and https://github.com/RamcharanRajpurohit/DSAVisualizer
- VisuAlgo: https://visualgo.net/en
- Python Tutor: https://pythontutor.com/
- PyVisualizer: https://pyvisualizer.dev/ (reference only; integration not verified)
- Tech in Diagrams: https://techindiagrams.cloud/
- EconViz: https://econviz.org/
- Our World in Data: https://ourworldindata.org/
- EPC Ethics Toolkit: https://epc.ac.uk/resources/toolkit/ethics-toolkit/
- EPC Ethics Explorer: https://epc.ac.uk/resources/toolkit/ethics-toolkit/ethics-explorer/
- AFDES Civic Academy: https://afdes.org/civic-academy

---

## Section E — Example student workflows (unseen topics)

### 1) Programming for AI — unseen topic: “Python list comprehensions transform and filter data”
- Student selects Programming for AI and enters the topic.
- Phase 3 blueprint identifies concepts (iterable, expression, filter condition, output list), sequence, example.
- Visual Planner chooses: (a) data-flow animation, (b) step table.
- Visual Learning shows an animated pipeline: source list -> filter predicate per item -> transform expression -> output list; controls: `Prev/Next/Play`.
- Side panel shows current item, condition result (`True/False`), current output list.
- Fallback: existing DOT hierarchy/sequence if animation payload unavailable.

### 2) Software Engineering — unseen topic: “Continuous integration and automated testing pipeline”
- Blueprint gives sequence (commit -> build -> test -> report/deploy gate) and components.
- Visual shows interactive CI/CD pipeline swimlane: clickable stages reveal purpose, inputs/outputs, failure path.
- A “failure scenario” toggle highlights where pipeline stops when tests fail.
- Fallback: DOT sequence flow + textual outline.

### 3) Computer Assembly — unseen topic: “Power supply unit functions and connectors”
- Blueprint identifies components (PSU, motherboard, CPU power, SATA/Molex/PCIe connectors, fan).
- Visual shows labelled SVG block diagram of PSU and connectors; hover/click highlights connector type, voltage/purpose, and destination component.
- A simple power-flow overlay animates AC -> DC rails -> components.
- Fallback: static labelled SVG without animation + textual outline.

### 4) Professional Practices — unseen topic: “Conflict of interest in professional engineering practice”
- Blueprint gives stakeholders, decision points, risks, responsibilities.
- Visual shows decision-tree: situation -> disclose? -> recuse/manage? -> consequences.
- Clicking nodes shows “who is affected”, “ethical risk”, “recommended professional action”.
- Fallback: hierarchy/process DOT and structured explanation.

### 5) Civics and Economy — unseen topic: “Inflation causes and effects on households”
- Blueprint gives causes/effects sequence and actors (households, firms, central bank/government depending on syllabus context).
- Visual shows two linked panels: (a) cause-effect flow diagram, (b) small interactive price/purchasing-power slider (illustrative) showing how rising prices reduce real purchasing power.
- Text explicitly labels assumptions and avoids country-specific claims unless in blueprint.
- Fallback: DOT sequence + explanation table.

### 6) Data Structures — unseen topic: “AVL tree rotations and balancing”
- Blueprint gives prerequisites (BST), operations, and sequence (insert -> imbalance -> rotation).
- Visual shows tree canvas with step controls: insert node, compute balance factors, detect LL/RR/LR/RL case, animate rotation.
- Current step highlights nodes/subtrees and shows before/after.
- Fallback: DOT hierarchy/sequence; never claim animation if not supported.

---

## Section F — Dynamic generation

## How Phase 3/4 drive visuals

- **Phase 3 (primary driver):** `TopicAnalysis` provides `subject`, `original_topic/interpreted_topic`, `core_concepts`, `subtopics`, `learning_sequence`, `prerequisites`, `relevant_examples`, `technical_content`, `recommended_visualisations`, `boundaries`, `scope_status`.
- **Phase 4 (secondary context):** research evidence can provide supporting labels/examples/citations for explanations; should not be required for a visual to render.
- **Phase 5 (independent):** notes visuals remain notes-owned.

## Mapping strategy

| Visual element | Source |
|---|---|
| Topic root / title | `original_topic` / `interpreted_topic` |
| Hierarchy nodes | `subtopics`, `core_concepts` |
| Sequence/animation steps | `learning_sequence` (ordered) |
| Prerequisite panel | `prerequisites` |
| Example callouts | `relevant_examples` |
| Technical overlays | `technical_content` (math/algorithmic/programming) |
| Visual hints | `recommended_visualisations` (mapped to known renderer types; unknown -> fallback) |
| Safety/scope gate | `scope_status` must be in-scope; existing guard remains |

## Classification

| Type | Examples | Dynamic? |
|---|---|---|
| Dynamically generated visuals | Hierarchy/sequence/prerequisite maps from blueprint; concept flow charts; simple scenario/decision trees from blueprint concepts/steps | **Yes** (from blueprint) |
| Template-based visuals | PSU/motherboard labelled SVG; CI/CD pipeline template; supply-demand axes template; ethics decision template | **Partially** (template + blueprint labels/steps) |
| Reusable interactive engines | DSA step engine (tree/list/graph operations), parameter slider chart engine, step-by-step process player | **Yes, engine reusable; content parameterized** |
| External visual integrations | AFDES/EconViz/OWID/TechInDiagrams/EPC/AlgoLab/VisuAlgo embeds | **Not recommended now** (unverified/limited/no contract) |

## Important feasibility note
“Any unseen topic” is feasible for **structured explanatory visuals** (hierarchy/flow/process/decision maps) because blueprint is structured. It is **not fully feasible** for high-fidelity simulations of every arbitrary topic without topic-family detectors and supported engines. The planner must return a supported visual type or fallback.

---

## Section G — Cost and licensing audit

## Cost (PKR 0)
- **PASS:** native SVG/HTML/JS/Graphviz generation in-app (no API cost).
- **PASS:** keeping existing local Streamlit dashboard.
- **PASS/WARNING:** Our World in Data content is free/open access; using their data/API endpoints may have rate/availability constraints but no paid plan required. Embedding should be verified.
- **NOT RECOMMENDED:** any hosted premium diagram/visualization SaaS, paid LLM visual tools, or paid asset libraries.

## Licensing/reuse audit

| Item | Status | Notes |
|---|---|---|
| DSAVisualizer (AlgoLab) GitHub README | **WARNING** | README states MIT License; but raw LICENSE file fetch returned 404. Verify actual LICENSE file/branch before copying any code. |
| VisuAlgo | **NOT FEASIBLE for reuse/fork/hosting** | Site terms state: do not download client-side files and host on your website; do not fork or create VisuAlgo variants. Can use as inspiration/reference only. |
| Tech in Diagrams | **NOT VERIFIED** | No license/source/API/embed terms found in fetched page. Treat as inspiration only. |
| PyVisualizer | **NOT VERIFIED** | No license/source/API/embed terms verified. |
| Python Tutor | **NOT VERIFIED in this pass** | Public tool exists; reuse/embedding/license needs verification before integration. |
| EconViz | **NOT VERIFIED** | No explicit reuse/embed license found in fetched pages; content appears educational. Needs permission/license check. |
| AFDES Civic Academy | **NOT VERIFIED** | No reuse/embed license found in fetched page. Also US-specific civics content. |
| EPC Engineering Ethics Toolkit | **NOT VERIFIED** | Public educational resource on EPC site; reuse/embedding terms not verified. |
| Our World in Data | **PASS/WARNING** | “All free: open access and openly licensed” visible on site; attribution and specific chart/data license terms should be confirmed before reuse/embedding. |
| Icons/images for computer assembly | **WARNING** | Must use self-made SVG or verified free-license assets (e.g., CC0/MIT/Apache-compatible) with attribution record. |

## API/embedding constraints

- Iframe embedding may be blocked by `X-Frame-Options` or CSP `frame-ancestors` (not verified for external sites).
- External sites may change URLs/content; dependency risk.
- External embeds can leak student context via URL/query params; avoid passing user data.
- For OWID/other data, cache/static snapshots preferred; do not add runtime dependency required for core feature.

---

## Section H — Implementation roadmap (proposed, no implementation now)

### Stage 0 — Design lock (docs only)
- **What:** finalize visual experience spec, renderer contract, safety rules, fallback rules.
- **Subjects:** all 6 (architecture).
- **Files/modules likely:** `docs/PHASE_6_*`, `src/studymate/visualization/models.py` (later), `visual_section.py` contract.
- **Tests:** doc/schema review checklist; no code tests.
- **Browser acceptance:** none.
- **Dependencies:** none.
- **Risks:** scope creep.

### Stage 1 — Visual planner + fallback-preserving integration
- **What:** add planner that maps blueprint to visual experiences; keep existing Graphviz results as fallback.
- **Subjects:** all 6.
- **Files:** `visualization/planner.py`, `service.py`, `visual_section.py`, `models.py`.
- **Tests:** unit tests for planner selection, no-regression on existing 31+ visualization tests.
- **Browser acceptance:** existing 6-subject flow still shows visuals/fallback.
- **Dependencies:** none.
- **Risks:** regress existing Phase 6.

### Stage 2 — Rich static subject visuals (SVG/HTML)
- **What:** native template-based visuals for SE/CA/PP/CE process diagrams.
- **Subjects:** Software Engineering, Computer Assembly, Professional Practices, Civics/Economy.
- **Files:** `visualization/renderers/html_svg.py`, `visualization/templates/*`, `visual_section.py`.
- **Tests:** renderer snapshot/unit tests, sanitization tests, fallback tests.
- **Browser acceptance:** 6 subjects desktop/mobile; hover/click labels work; no overflow.
- **Dependencies:** none (inline SVG/JS).
- **Risks:** ugly/inconsistent CSS; over-designed templates.

### Stage 3 — Data Structures interactive engine (highest value)
- **What:** step engine for array/stack/queue/BST/AVL/graph traversal basics; step JSON + JS player.
- **Subjects:** Data Structures (primary), Programming for AI simple traces (secondary).
- **Files:** `visualization/engines/dsa.py`, `renderers/step_player.py`, `visual_section.py`.
- **Tests:** deterministic step generation tests, AVL rotation cases, bounds/invalid-input fallback.
- **Browser acceptance:** AVL rotation, BST insert, BFS/DFS unseen-topic cases animate step-by-step.
- **Dependencies:** none.
- **Risks:** complexity; wrong animations; performance.

### Stage 4 — Programming for AI concept execution visuals
- **What:** constrained trace visualizer for lists/dicts/loops/functions/recursion patterns (not arbitrary full Python sandbox).
- **Subjects:** Programming for AI.
- **Files:** `visualization/engines/python_concepts.py`.
- **Tests:** golden step traces for supported patterns; unsupported pattern fallback.
- **Browser acceptance:** list comprehension / loop / recursion topics show step controls.
- **Dependencies:** none.
- **Risks:** users expect full Python Tutor parity.

### Stage 5 — Economics micro-simulators and civics process maps
- **What:** small parameterized supply-demand/circular-flow/inflation visuals; civics process/state-role maps.
- **Subjects:** Civics and Economy.
- **Files:** `visualization/engines/economics.py`, `engines/civics.py`.
- **Tests:** formula/unit tests, scenario bounds, labeling tests.
- **Browser acceptance:** sliders update chart/labels; no external calls.
- **Dependencies:** none preferred.
- **Risks:** oversimplified or misleading economics; country-specific assumptions.

### Stage 6 — Hardening, accessibility, and evidence
- **What:** accessibility (alt, keyboard, text outlines), performance, stale-state protection, telemetry-safe logging.
- **Subjects:** all.
- **Files:** `visual_section.py`, `renderer`, CSS, tests.
- **Tests:** full regression + visual-engine tests + browser acceptance artifacts.
- **Browser acceptance:** 6 subjects, unseen topic, desktop/mobile, no console errors.
- **Dependencies:** none.
- **Risks:** hidden regressions in Streamlit reruns.

---

## Section I — Final senior-engineer recommendation

### 1) Which reference technologies should we integrate directly?
**None as required runtime integrations now.**
- **OWID** may be used as an *optional cited data/reference source* later (open access/openly licensed) but not as a required embed for core learning.
- **AFDES/EconViz/TechInDiagrams/PyVisualizer/EPC Explorer/VisuAlgo**: do not directly embed as dependencies without verified embed permission, CSP/XFO compatibility, and stable contract.

### 2) Which should we reuse as open-source engines?
- **AlgoLab/DSAVisualizer: MAYBE, only after license verification** (README claims MIT; LICENSE file not verified by raw fetch). If verified, reuse only small algorithm/animation ideas or isolated code with attribution.
- **VisuAlgo: NO.** Terms prohibit forking/creating variants and prohibit downloading/hosting client-side files.
- Others: no verified reusable source.

### 3) Which should we build natively?
- **Build natively (recommended):** Data Structures step animator; Programming for AI concept-flow/trace visualizer (constrained); Software Engineering architecture/CI-CD interactive diagrams; Computer Assembly labelled SVG component diagrams; Professional Practices decision/stakeholder flow; Civics/Economy process diagrams and small simulators.
- Native build gives control, no cost, no external dependency, and dynamic topic support from blueprints.

### 4) What should remain simple?
- Computer Assembly: clear labelled 2D SVGs (no 3D).
- Civics: process/role diagrams (no country-specific hardcoding unless topic states it).
- Economics: small parameterized charts, not a full macro simulation platform.
- External references: links/cards only, optional.

### 5) What should receive the greatest visual investment?
1. **Data Structures** (highest visual payoff; step-by-step animations/rotations clearly valuable).
2. **Programming for AI** (execution/state intuition; but constrain scope).
3. **Software Engineering** (interactive system/CI-CD maps).
4. Civics/Economy and Professional Practices next.
5. Computer Assembly remain clean/simple.

### 6) Best way to deliver all six subject experiences inside the current dashboard
- Keep the existing **Standalone Visual Learning section** in `layout.py` (already integrated).
- Evolve `visualization/service.py` into a planner+renderer orchestrator.
- Render experiences by type:
  - Graphviz (`st.graphviz_chart`) for reliable structured diagrams.
  - Self-contained HTML/SVG/JS (`st.components.v1.html`) for interactivity/animation.
  - Textual outline/captions always present as fallback/accessibility.
- Select visuals from Phase 3 blueprint (`recommended_visualisations`, concepts, sequence, prerequisites, technical_content) with subject profile rules.
- Preserve Phase 5 notes/diagrams unchanged and keep Phase 6 section independent.
- Ship in stages: planner/fallback parity first, then DS/Programming/SE interactive engines, then civics/economy/professional practices templates.

## Final recommendation (clear)
**Adopt a hybrid native-renderer architecture inside the existing Streamlit Visual Learning section. Do not depend on external reference sites. Use references for UX inspiration only; reuse open-source code only after license verification (AlgoLab MIT claim needs verification, VisuAlgo is not reusable). Invest first in Data Structures and constrained Programming-for-AI interactive step visuals, while keeping the current Graphviz engine as a guaranteed fallback.**

**STOP. No implementation performed. Await explicit owner approval before changing the Phase 6 plan or implementing anything.**