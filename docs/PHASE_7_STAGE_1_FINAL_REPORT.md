# Phase 7 Stage 1 Final Report — Ask StudyMate AI Rendering Correction

**Status:** **IMPLEMENTED AND VERIFIED — PENDING OWNER INSPECTION/APPROVAL**
**Date:** 2026-12-09
**Project:** `D:\AI CHATBOT PROJECT/StudyMate_AI`
**Phase context:** Phase 6 was inspected and approved/closed by the owner on 2026-12-09. Phase 7 Stage 1 was opened by explicit owner instruction. Stage 2 and later are **not started**.
**Budget:** PKR 0 preserved. No paid service, billing, deployment, or Git operation was used.

> This report requests owner inspection. It does **not** declare Stage 1 approved and does **not**
> start Stage 2.
>
> **Update (2026-12-09 12:15):** after the owner reported the same literal-formatting symptom on
> the live dashboard, the running server was found to predate the fix. A clean restart plus one live
> question through the real UI confirmed correct rendering. See Section 10.1 and the live evidence
> files in `artifacts/phase7/stage1_acceptance/`.

---

## 1. Original defect and confirmed root cause

The reported defect was that Ask StudyMate AI showed literal formatting characters — `###`, `**`,
table pipes, backslashes, code fences, and math source — instead of a formatted educational answer.

The Stage 0 diagnosis (`docs/PHASE_7_STAGE_0_DIAGNOSTIC_REPORT.md`, issue **P7-S0-01**) was confirmed
against the current source before editing:

1. Groq returns the assistant text. The provider only extracts `choices[0].message.content` and
   calls `.strip()`; it does not corrupt Markdown, LaTeX, pipes, or backslashes
   (`src/studymate/ai/providers/groq_provider.py`).
2. The AI service validates that the text is non-empty and returns it unchanged
   (`src/studymate/ai/service.py`).
3. The UI escaped the entire assistant text with `html.escape()` and injected it into a
   `<div class="chat-bubble">` through `st.html` (`src/studymate/ui/layout.py`,
   `src/studymate/ui/components.py`).
4. `.chat-bubble` used `white-space: pre-wrap`, so the escaped Markdown was preserved literally
   (`assets/styles/main.css`).

**Confirmed root cause:** an output-contract/renderer mismatch. The model was free to emit
Markdown-like prose, but the chat UI deliberately rendered escaped plain text. This was not a Groq
transport corruption, a secret-handling defect, an XSS defect, or a failure of the Phase 3–6
structured pipelines.

The Phase 6 baseline was preserved: 724 passing tests before this stage. Stage 1 adds 25 focused
tests for a total of 749 passing tests.

---

## 2. Files inspected

### Application and rendering

- `src/studymate/ui/layout.py` — chat state, message loop, bubble rendering, Ask callback.
- `src/studymate/ui/components.py` — `esc()` / HTML escaping.
- `assets/styles/main.css` — chat bubble, theme, responsive layout.
- `app.py` — real entry point and stylesheet injection.
- `src/studymate/state/session.py` — history storage, subject-switch reset, request counting.
- `src/studymate/ai/service.py` — prompt/history assembly and trimming.
- `src/studymate/ai/prompts.py` — chat and analysis system prompts.
- `src/studymate/ai/provider_factory.py`, `src/studymate/ai/base.py`, `src/studymate/ai/errors.py`.
- `src/studymate/ai/providers/groq_provider.py` — payload, HTTP, parsing, safe error mapping.
- `src/studymate/config/settings.py` — token/history/context limits.
- `src/studymate/ui/analysis_section.py`, `notes_section.py`, `research_section.py`, `visual_section.py` — comparison rendering paths.

### Tests and evidence

- `tests/test_phase2_ai_service.py`, `tests/test_phase2_provider.py`, `tests/test_phase2_workflows.py`, `tests/test_phase2_settings.py`.
- `tests/conftest.py`, `tests/test_live_guard.py` — hidden real key and blocked outbound network.
- `tests/test_phase3_ui.py`, `tests/test_phase3_parser.py`, `tests/test_phase3_prompts_security.py`.
- `tests/test_notes_citations.py`, `tests/test_notes_security.py`, `tests/test_notes_validation.py`.
- `artifacts/phase6/final_acceptance/results.json`, `browser_console.txt`, `test_run.txt`.
- `docs/PHASE_6_REPORT.md`, `docs/PHASE_6_PLAN.md`, `docs/PHASE_GATES.md`, `docs/PHASE_7_STAGE_0_DIAGNOSTIC_REPORT.md`.

### Environment verified

- Python `3.14.7`
- Streamlit `1.67.0` (native Markdown + KaTeX available)
- Pygments present (already installed; used by Streamlit for code highlighting)
- No Markdown package (`markdown`, `markdown-it`, `mistune`) was required or installed.

---

## 3. Files changed and why

| File | Change | Reason |
|---|---|---|
| `src/studymate/ui/layout.py` | Assistant bodies now render through `st.markdown(content, unsafe_allow_html=False)` inside keyed chat containers. Student messages remain literal escaped text. Empty/unknown roles are skipped. | Replace the plain-text renderer with safe native Markdown while preserving the existing conversation loop and state. |
| `assets/styles/main.css` | Isolated chat-only styling: preserved user bubble; assistant bubble border/background; heading, paragraph, list, table, code, link, blockquote, image, and KaTeX spacing/overflow rules. Heading permalink icons hidden inside chat. | Keep the approved dark/lime visual design and make formatted answers readable, including narrow screens. No global redesign. |
| `tests/test_phase7_chat_rendering.py` | New focused suite, 25 tests covering all required rendering/security categories. | Lock the corrected behaviour and adversarial cases hermetically. |
| `docs/PHASE_6_REPORT.md` | Corrected current status lines from “pending owner approval” to “approved and closed by owner (2026-12-09)”. Historical implementation evidence untouched. | Documentation correction required by the owner’s Phase 6 closure. |
| `docs/PHASE_6_PLAN.md` | Corrected the current status/owner-authorization lines only. | Same Phase 6 status correction; historical plan text preserved. |
| `docs/PHASE_GATES.md` | Recorded Phase 6 as approved/closed; added the Phase 7 Stage 1 gate and Stage 2+ block. | Keep the gate record truthful. |
| `docs/PHASE_7_STAGE_0_DIAGNOSTIC_REPORT.md` | Added dated status-update notes only; Stage 0 findings preserved as a history snapshot. | Remove the outdated Phase 6 “pending” claim without rewriting the diagnostic evidence. |
| `artifacts/phase7/stage1_acceptance/` | New fixture app, acceptance scripts, JSON results, logs, and screenshots. | Reproducible controlled browser evidence without Groq quota. |

**Not changed:** AI service, prompts, provider, settings, session logic, Analyze Topic, Academic
Research, Study Notes, Visual Learning, dependency files, `.env`, Streamlit secrets, or any Phase
0–6 source behaviour.

---

## 4. Rendering approach selected and technical justification

### Selected approach

- **Assistant message:** Streamlit native `st.markdown(..., unsafe_allow_html=False)`.
- **Student message:** escaped literal text inside the original `.chat-bubble` style.
- **Containers:** keyed `st.container` wrappers for history/message/bubble, styled by scoped CSS.
- **No new dependency:** Streamlit 1.67.0 already bundles Markdown and KaTeX rendering.

### Why this approach

1. **Safe by construction.** `unsafe_allow_html=False` keeps model HTML inert. A hand-written
   Markdown-to-HTML renderer would create a new injection surface and duplicate a problem Streamlit
   already solves.
2. **Native feature coverage.** The installed version supports headings, emphasis, paragraphs,
   lists, nested lists, tables, inline/fenced code, blockquotes, links, Unicode, and KaTeX math.
   This was verified in a real Chromium DOM and not assumed from documentation.
3. **Minimal architectural change.** The existing chat state, message ordering, subject selection,
   reset controls, and error handling are untouched. Only the body renderer and its scoped styling
   changed.
4. **Design preservation.** The user bubble keeps its original lime-tinted background and
   whitespace behaviour. The assistant bubble keeps the approved border, radius, background,
   typography, and dark/lime palette. Spacing is 6 px between role label and body and 14 px between
   messages, matching the previous chat rhythm.
5. **No provider coupling.** Rendering works on the text after the provider returns it. No prompt
   rewrite, provider change, or live API call is needed.

### Why not other options

- **Keep plain text and rely on the prompt:** this would leave the renderer unable to guarantee
  formatting and would not satisfy the owner’s requirement for headings, tables, code, and math.
- **`unsafe_allow_html=True`:** rejected; it would execute model-generated HTML.
- **New Markdown library:** rejected; unnecessary dependency and new sanitisation surface.
- **Full custom component:** rejected as a major architectural change outside Stage 1 scope.

---

## 5. Markdown features supported

Verified in the real browser fixture at both acceptance viewports:

| Feature | Verified result |
|---|---|
| Heading hierarchy | `h3` and `h4` rendered at 18.4 px / 16.32 px in chat, with no visible `###`. |
| Bold / italic | `<strong>` and `<em>` rendered; no literal `**` / `*`. |
| Paragraphs | Separate paragraphs with readable spacing. |
| Bulleted lists | 5 `<ul>` elements in the fixture. |
| Numbered lists | 1 `<ol>` element. |
| Nested lists | 13 `<li>` elements including nested children. |
| Tables | 1 table, 3 header cells, 9 body cells; readable and contained. |
| Inline code | Rendered with monospace styling and dark background. |
| Fenced Python code | 2 `<pre>` blocks, highlighted, horizontally scrollable when needed. |
| Blockquotes | Styled with the lime accent border (CSS rule present). |
| Links | `https://numpy.org` preserved; `javascript:` link rewritten by Streamlit to `#`. |
| Unicode | `E = mc²`, `∑`, `✓`, `—`, `café` preserved. |
| Long answers | 12 long paragraphs plus an unbroken 288-character token wrapped without page overflow. |
| Malformed Markdown | Unclosed fence degrades to a code block; no exception or page crash. |
| Empty/whitespace bodies | Skipped; no empty chat bubble is rendered. |
| Raw HTML | Displayed as inert text; no element is created. |
| Multiple messages | 3 assistant and 3 student messages remained distinct in history. |

The fixture intentionally includes a malformed fence, a malformed table, hostile HTML, a
JavaScript-scheme link, Unicode, backslashes, pipes, and a long unbroken token.

---

## 6. Mathematical notation support and limitations

**Engine:** Streamlit 1.67.0 uses KaTeX for `$...$` (inline) and `$$...$$` (display) math. This was
observed in the browser DOM: 2 `.katex` elements and 1 `.katex-display` element for the fixture.

### Verified working

- `E = mc^2` → rendered inline.
- `x^2 + y^2 = z^2` → rendered.
- `\frac{a}{b}` → rendered fraction.
- `\sqrt{x}` → rendered square root.
- `\sum_{i=1}^{n} x_i` → rendered summation with limits.
- Display math block → rendered and horizontally scrollable if a narrow viewport requires it.

### Unsupported notation — recorded, not hidden

A controlled probe (`artifacts/phase7/stage1_acceptance/math_limits_probe_app.py` and
`probe_math_limits.py`) produced `artifacts/phase7/stage1_acceptance/math_limits_results.json`:

- **Unknown macro** `\notarealcommand{x}`: KaTeX renders the unknown macro name in red together with
  `x`; the source is visible, not silently deleted.
- **Unknown environment** `\begin{unknown} x \end{unknown}`: KaTeX emits one `.katex-error` span whose
  text is exactly `\begin{unknown} x \end{unknown}`, with a parse-error title. The expression is
  preserved as readable red source rather than compiled output.
- **Console/page errors:** 0 in the probe.
- **Plain text outside math:** `\notarealcommand{x}` and `\alpha` remain literal with their
  backslashes intact.

### Backslash and pipe policy

- No code path globally strips or rewrites backslashes, pipes, asterisks, underscores, or `#`.
- The provider performs only `.strip()`; `html.escape()` does not add or remove backslashes.
- Backslashes observed in the fixture are legitimate model/LaTeX content, not a serialization layer
  adding duplicates.
- A literal Windows path `C:\temp\notes` and `\alpha` survive unchanged.
- The bitwise pipe example `` `a | b` `` survives unchanged.

### Limitations

- KaTeX is not a full LaTeX distribution. Unsupported commands/environments show red error styling
  rather than compiled output. The source remains visible.
- No MathJax or additional math dependency was added. Adding one is a separate decision.
- Display math wider than the bubble scrolls inside the bubble; the page itself does not overflow.
- Math inside an unclosed code fence is treated as code, not math (correct CommonMark behaviour).

---

## 7. Security protections and adversarial test results

### Protections

- **`unsafe_allow_html=False` is explicit and tested.** It is never toggled based on model content.
- **Raw HTML is inert.** `<script>`, `<img onerror=...>`, and `<iframe>` are displayed as text; no
  script, iframe, or image element is created.
- **Event handlers are not executable.** No `onerror` / `onclick` attribute was created.
- **JavaScript links are neutralised.** Streamlit rendered the malicious Markdown link as `href="#"`.
- **Student text remains escaped.** Student messages still use `html.escape()`; they are not
  reinterpreted as Markdown.
- **The only allowed HTML is the static role label**, whose text is chosen from a fixed
  `"You"` / `"StudyMate AI"` literal, never from model content.
- **No raw model HTML is concatenated into a style, script, attribute, or URL.**

### Adversarial results

| Payload | Browser result |
|---|---|
| `<script>alert('test')</script>` | Displayed as inert text; 0 script elements in bubbles. |
| `<img src=x onerror=alert(1)>` | Displayed as inert text; 0 injected images; 0 inline handlers. |
| `<iframe src="javascript:alert(1)"></iframe>` | Displayed as inert text; 0 iframes. |
| `[click](javascript:alert(1))` | Rendered link href became `#`; 0 `javascript:` links. |
| `<a href="javascript:alert(1)">click</a>` | Displayed as inert text; no anchor created. |
| Raw HTML markdown payload through the unit seam | `st.markdown` receives the original text with `unsafe_allow_html is False`. |

The browser fixture recorded `scriptsInBubbles: 0`, `iframesInBubbles: 0`, `injectedImg: 0`,
`inlineHandlers: 0`, and `javascriptLinks: 0` at both viewports. The safe `https://numpy.org` link
remained usable.

### Link-scheme limitation (documented honestly)

Streamlit 1.67.0 neutralises `javascript:` URLs but does not rewrite every scheme. A supplementary
probe showed that a `file:///...` Markdown link keeps that href in the DOM; clicking is a
user-initiated navigation and Chromium blocks `file:` navigation from an HTTP page. No script
executes. If the owner wants a strict http/https-only link allowlist, that requires a separate
sanitisation decision in a later stage; it is not needed to prevent script execution here.

Markdown image syntax is also passive but can load a remote image. This is documented under known
limitations; a future hard privacy mode could neutralise image syntax.

---

## 8. Regression test results

**Focused suite:** `tests/test_phase7_chat_rendering.py`

```
25 passed in 8.94s
```

Command:

```powershell
$env:PYTHONPATH='src;tests'; python -m pytest tests/test_phase7_chat_rendering.py -q
```

Evidence: `artifacts/phase7/stage1_acceptance/focused_test_run.txt`.

Coverage mapping:

1. Heading hierarchy — parametrized test.
2. Bold and italic — parametrized test.
3. Paragraph separation — parametrized test.
4. Bulleted lists — parametrized test.
5. Numbered lists — parametrized test.
6. Nested lists — parametrized test.
7. Tables — parametrized test.
8. Inline code — parametrized test.
9. Fenced Python code — parametrized test.
10. Mathematical expressions — parametrized test.
11. Backslashes — parametrized test.
12. Pipe characters — parametrized test.
13. Unicode — parametrized test.
14. Long responses — dedicated test.
15. Empty/whitespace responses — dedicated test.
16. Malformed Markdown — dedicated test.
17. Raw HTML — adversarial parametrized test.
18. Script/event-handler injection — adversarial parametrized test.
19. Unsafe links — adversarial parametrized test plus `unsafe_allow_html` seam test.
20. Multiple user/assistant messages — dedicated test.

Additional tests cover literal escaping of student messages and unchanged source for unsupported math.

**Important honesty note:** AppTest/string assertions prove what reaches Streamlit's Markdown element;
they do **not** prove browser DOM rendering by themselves. The browser acceptance in Section 10 is
the DOM-level verification.

---

## 9. Full test-suite results

**Result:** **749 passed, 0 failed, 0 skipped** in **37.47s**.

Command:

```powershell
$env:PYTHONPATH='src;tests'; python -m pytest tests/ -q
```

Evidence: `artifacts/phase7/stage1_acceptance/test_run.txt`.

Breakdown:

- Preserved Phase 6 baseline: 724 passing tests.
- New Phase 7 rendering/security tests: 25.
- Total: 749.

The suite was run against `tests/` rather than the repository root because pytest 9 also discovers
generated `artifacts/**/test_run.txt` files when invoked at the root; that is a collection artifact,
not a code failure. The `tests/` target is the documented full-suite target in `AGENTS.md`, and all
724 previously passing tests plus the 25 new tests passed.

No live Groq request was used by the suite. `tests/conftest.py` hides the real key and blocks
outbound network access.

---

## 10. Real browser acceptance results

### Targets

1. **Real application:** `http://localhost:8512` — loaded in Chromium and checked for unchanged
   design, console health, and horizontal overflow.
2. **Controlled rendering fixture:** `http://localhost:8599` — canned messages rendered through the
   real `studymate.ui.layout.render_page` function. This exercised the actual chat rendering code
   without a Groq call or quota use.
3. **Math-limits probe:** temporary local page on `http://localhost:8600` (now stopped), used only
   to record unsupported-notation behaviour.

### Real application result

The real dashboard loaded with the hero, subject selector, workspace card, and empty conversation
state. The chat was empty during the first acceptance run, so no live generated answer was captured
there at that time (deliberately, to avoid unnecessary Groq consumption). The controlled fixture
used the same `render_page` code path for the formatted-answer checks.

The owner later reported the same literal-formatting symptom on the live dashboard. A live
end-to-end re-check was then performed (Section 10.1); it found a long-running server process that
predated the fix, and it confirmed that the corrected code renders a real generated answer
correctly.

| Check | Desktop 1440×900 | Mobile 390×844 |
|---|---|---|
| Page loaded, hero present | PASS | PASS |
| Subject selector present | PASS | PASS |
| Workspace card present | PASS | PASS |
| Lime accent border | PASS (`rgb(197, 255, 65)`) | PASS |
| Console errors | 0 | 0 |
| Page errors | 0 | 0 |
| Horizontal page overflow | none | none |

### 10.1 Live end-to-end verification after the owner's report (2026-12-09 12:12)

After the owner reported that Ask StudyMate AI still showed literal Markdown on the live
dashboard, the running process was investigated:

- The `http://localhost:8512` server had started at **02:29:29** on 2026-12-09.
- `src/studymate/ui/layout.py` was last modified at **11:55:05** and the stylesheet at **12:03:57**.
- The process was therefore running code loaded before the fix. The live symptom persisted until the
  process was restarted, which is consistent with the process still serving the `layout` module it
  had imported at startup; a browser refresh alone does not guarantee that a long-running Streamlit
  process re-imports a changed module.
- The process was stopped and restarted at **12:12:43** on the updated source. The same live UI then
  rendered the answer correctly, so the remaining failure was operational, not a code defect.

One real question was then submitted through the actual UI (one free-tier Groq request):

> Explain NumPy arrays. Use one Markdown heading, three bullet points, a two-column table with three
> rows, a short Python code block, and one inline formula.

The generated answer rendered as formatted content, not literal source:

| Check | Desktop 1440×900 | Mobile 390×844 |
|---|---|---|
| Assistant bubbles / student bubbles | 1 / 1 | 1 / 1 |
| Heading (`h1`) | 1 | 1 |
| Bold (`strong`) | 3 | 3 |
| Bullet list (`ul` / `li`) | 1 / 3 | 1 / 3 |
| Table (`table` / header / body cells) | 1 / 2 / 6 | 1 / 2 / 6 |
| Fenced code (`pre`) | 1 | 1 |
| Literal heading marks, bold marks, table dividers, code fences, escaped newlines in prose | none | none |
| Inline math (KaTeX) | 0 (model wrote `(A + B)` instead of `$...$`) | 0 |
| Scripts / iframes / inline handlers / `javascript:` links | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Assistant/student bubble content overflow | 0 | 0 |
| Page horizontal overflow | none | none |
| Console / page errors | 0 / 0 | 0 / 0 |
| User vs assistant background | distinct | distinct |
| Role-to-body gap | 6 px | 6 px |

Notable details:

- The answer included a heading, three bold bullet labels, a two-column table, and a highlighted
  Python code block; the DOM contained none of the literal Markdown markers in its prose.
- The model chose plain `(A + B)` instead of a `$...$` expression, so no KaTeX element appeared in
  this particular live answer. KaTeX rendering is separately verified by the fixture and the
  math-limits probe (Sections 5, 6, and 8).
- Evidence: `artifacts/phase7/stage1_acceptance/live_ask_results.json`,
  `live_ask_run_log.txt`, `live_ask_acceptance.py`, and
  `screenshots/live_ask_desktop_1440x900.jpeg` / `screenshots/live_ask_mobile_390x844.jpeg`.

**Operational note:** the restart reset the in-memory chat session, so any open tab must be reloaded
(`http://localhost:8512`) and the question asked again. This is normal Streamlit session behaviour,
not a data-loss defect; no persistent database is in scope for Stage 1.

### Controlled fixture result

| Check | Desktop 1440×900 | Mobile 390×844 |
|---|---|---|
| Assistant bubbles | 3 | 3 |
| Student bubbles | 3 | 3 |
| Headings (`h3`/`h4`) | 3 / 2 | 3 / 2 |
| Bold / italic | 1 / 1 | 1 / 1 |
| Lists (`ul`/`ol`/`li`) | 5 / 1 / 13 | 5 / 1 / 13 |
| Table / header / body cells | 1 / 3 / 9 | 1 / 3 / 9 |
| Fenced code / inline code | 2 / 2 | 2 / 2 |
| KaTeX / display math | 2 / 1 | 2 / 1 |
| Literal heading marks, bold marks, table dividers, dollar signs | none | none |
| Unicode, paths, `\alpha`, pipes preserved | PASS | PASS |
| Script / iframe / injected image / handler | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| `javascript:` links | 0 | 0 |
| Assistant bubbles overflowing content | 0 | 0 |
| Student bubbles overflowing content | 0 | 0 |
| Page horizontal overflow | none | none |
| Console / page errors | 0 / 0 | 0 / 0 |
| User vs assistant background | distinct | distinct |
| Role-to-body gap / message gap | 6 px / 14 px | 6 px / 14 px |

Mobile-specific observations:

- Table content was wider than the bubble and scrolled **inside** the table area: client width 270 px,
  scroll width 324 px. The page itself stayed at 390 px with no horizontal overflow.
- The long answer bubble was 302 px wide with a 302 px scroll width, so the unbroken token wrapped
  instead of widening the page. Its rendered height was 3558.42 px; the page scrolled vertically
  normally.
- Code blocks scroll horizontally inside the bubble when a line is longer than the viewport.

An additional in-app Chromium check at **1000×700 CSS px @ DPR 1.25** was used during development for
DOM inspection (KaTeX, code, table, inert HTML). It is not counted as the formal acceptance viewport.

---

## 11. Actual viewport sizes

| Acceptance run | CSS viewport | DPR | Screenshot pixels |
|---|---|---|---|
| Fixture desktop | 1440 × 900 | 1 | 1440 × 900 |
| Fixture mobile | 390 × 844 | 1 | 390 × 844 |
| Real app desktop | 1440 × 900 | 1 | 1440 × 900 |
| Real app mobile | 390 × 844 | 1 | 390 × 844 |
| Live real-app answer (desktop) | 1440 × 900 | 1 | 1440 × 900 |
| Live real-app answer (mobile) | 390 × 844 | 1 | 390 × 844 |
| Supplementary in-app check | 1000 × 700 | 1.25 | — |

Browser: **Playwright Chromium (headless)** for the formal viewport runs; OpenCode in-app Chromium
for the supplementary check. Both are real Chromium rendering engines; no viewport result is claimed
for a size that was not actually used.

---

## 12. Screenshot evidence locations

All screenshots are in `artifacts/phase7/stage1_acceptance/screenshots/`:

| File | Dimensions | What it shows |
|---|---|---|
| `fixture_desktop_1440x900_chat_top.jpeg` | 1440 × 900 | Desktop chat start: headings, bold/italic, lists, table, code, math. |
| `fixture_desktop_1440x900_table_code.jpeg` | 1440 × 900 | Desktop table/code area. |
| `fixture_mobile_390x844_chat_top.jpeg` | 390 × 844 | Mobile chat start. |
| `fixture_mobile_390x844_table_code.jpeg` | 390 × 844 | Mobile table/code readability and internal scrolling. |
| `real_app_desktop_1440x900.jpeg` | 1440 × 900 | Real application workspace, unchanged design. |
| `real_app_mobile_390x844.jpeg` | 390 × 844 | Real application workspace at mobile width. |
| `live_ask_desktop_1440x900.jpeg` | 1440 × 900 | Real live generated answer after restart: heading, bullets, table, code. |
| `live_ask_mobile_390x844.jpeg` | 390 × 844 | The same live answer at mobile width. |

Machine-readable evidence:

- `browser_results.json` — full DOM/layout/security metrics for all four runs.
- `browser_run_log.txt` — captured acceptance output.
- `screenshot_dimensions.json` — verified image dimensions.
- `math_limits_results.json` — unsupported-math probe output.
- `live_ask_results.json` — live real-UI answer metrics at both viewports.
- `live_ask_run_log.txt` — captured live-ask acceptance output.
- `test_run.txt` — full suite output.
- `focused_test_run.txt` — focused suite output.
- `render_fixture_app.py`, `run_browser_acceptance.py`, `math_limits_probe_app.py`,
  `probe_math_limits.py`, `live_ask_acceptance.py` — reproducible acceptance tooling.

---

## 13. `.env` and secrets confirmation

- `.env` was **not read, printed, copied, modified, or deleted**.
- No API key, token, credential, Streamlit secret, or credential store was inspected or printed.
- The hermetic test suite made **no live Groq request**. One real Groq free-tier request was made
  for the live end-to-end verification in Section 10.1; no secret was logged or exposed by it.
- Tests ran with `tests/conftest.py` active: the real key is hidden and outbound network is blocked.
- Provider headers and error mapping were not changed.
- No secret appears in any artifact, screenshot, log, or report.

---

## 14. Git, deployment, paid services, and unrelated phases

- **Git:** no repository was initialised; no Git command, commit, branch, or push was performed.
- **Deployment/publishing:** none.
- **Paid services/billing:** none; PKR 0 maintained.
- **New dependencies:** none. Streamlit 1.67.0 and its existing KaTeX/Pygments support were used.
- **Phase 0–6 behaviour:** Analyze Topic, Academic Research, Study Notes, and Visual Learning code
  was not changed. Their existing tests remain passing inside the 749-test suite.
- **Phase 7 scope:** only rendering correction, focused tests, documentation/status correction,
  and acceptance evidence. Adaptive teaching, prompt rewrite, persistent memory, summarisation,
  research/citation integration, fact-checking, notes/diagram/FAQ verification, auth, database,
  voice/audio, and deployment were **not** implemented.
- **Phase 7 Stage 2:** not started.

---

## 15. Known limitations and outstanding issues

1. **A long-running Streamlit process can keep the pre-fix module in memory.** This is what the
   owner saw: the live server had started at 02:29, before `layout.py` was changed at 11:55. A clean
   restart at 12:12 loaded the corrected code and the live answer rendered correctly (Section 10.1).
   The fixture and unit paths were already correct. Always restart the Streamlit process after
   changing an imported module; a browser refresh alone is not a reliable code reload.
2. **Live generated answers are non-deterministic.** The live verification produced a heading,
   bullets, a table, and a code block, but chose plain `(A + B)` rather than a `$...$` formula, so
   that single answer contained no KaTeX. Math rendering is verified deterministically by the
   fixture instead.
3. **Unsupported LaTeX is shown as red source, not compiled output.** This is KaTeX behaviour and is
   preserved rather than hidden. The source remains readable; no backslashes are stripped.
4. **Very wide display math scrolls inside the bubble.** This is intentional containment; it does not
   widen the page.
5. **Remote Markdown images can load.** They do not execute script, but a future privacy-hardening
   decision could neutralise image syntax or enforce an allowlist.
6. **Non-http link schemes are not all rewritten.** `javascript:` is neutralised to `#`; a `file:`
   href can remain in the DOM but Chromium blocks `file:` navigation from an HTTP page. A strict
   http/https-only allowlist would require a separate sanitisation layer.
7. **Rendering behaviour depends on Streamlit 1.67.0.** A future Streamlit upgrade could change
   Markdown/KaTeX output. Rerun the focused suite and browser acceptance after any upgrade.
8. **Student messages are deliberately literal.** They are not Markdown-rendered; this preserves the
   student's exact words and the original bubble appearance.
9. **No custom Markdown sanitizer is used.** Safety relies on Streamlit's native
   `unsafe_allow_html=False` rendering, which was adversarially tested in this environment.
10. **Mobile tables require horizontal scrolling inside the table region.** This is contained and does
    not overflow the page; it is a readability trade-off for dense academic tables.
11. **Restarting the server clears the in-memory conversation.** Stage 1 has no persistence layer, so
    a restart loses the current chat session; this is expected and outside Stage 1 scope.

None of these limitations involves a known script-execution, credential, or page-crash defect.

---

## 16. Final Stage 1 status

- **Original rendering defect corrected:** yes — assistant answers now render as formatted Markdown.
- **Markdown features verified in a real browser:** yes — headings, emphasis, paragraphs, lists,
  nested lists, tables, inline/fenced code, Unicode, links, long answers, malformed Markdown.
- **Supported math verified:** yes — inline/display KaTeX for common expressions.
- **Unsupported math preserved:** yes — visible red source, no silent deletion, no console errors.
- **Malicious HTML inert:** yes — 0 scripts, iframes, injected images, handlers, or JavaScript links.
- **Focused regression tests:** 25 passed, 0 failed.
- **Full test suite:** 749 passed, 0 failed, 0 skipped.
- **Real browser acceptance:** completed at 1440×900 and 390×844, plus the real app design check.
- **Live real-UI answer:** verified after a server restart — heading, bullets, table, and code block
  rendered with no literal Markdown markers at both viewports.
- **Screenshots and evidence:** saved under `artifacts/phase7/stage1_acceptance/`.
- **`.env`/secrets:** untouched and unread.
- **Git/deploy/paid services/unrelated phases:** none.
- **Owner approval claimed:** no.
- **Stage 2 started:** no.

**Stage 1 is ready for owner inspection. The owner must personally inspect the real Ask StudyMate AI
interface and explicitly approve Stage 1 before any later stage begins.**
