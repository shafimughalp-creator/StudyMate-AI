# 15 — Risk Register

**Status:** Living document (current as of Phase 2 closure)  
**Last updated:** 2026-12-07

Likelihood and impact are Low / Medium / High.

| ID | Risk | Likelihood | Impact | Mitigation |
| -- | ---- | ---------- | ------ | ---------- |
| R-01 | Free AI tier limits are too low for real use | High | High | Single-provider safe error; local per-session cap; concise prompts; no paid fallback |
| R-02 | Provider terms change or free tier ends | Medium | High | Keep adapters modular; document alternatives; monitor docs |
| R-03 | Free-tier data handling (Groq) is unacceptable to a user | High | Medium | Disclose in UI; forbid sensitive input; avoid private data |
| R-04 | Streamlit Cloud Python version incompatible with 3.14.7 | High | Medium | Pin a supported Python version before Phase 10 |
| R-05 | Graphviz binary unavailable on Cloud | Medium | Medium | Mermaid + text fallback; verify in Phase 10 |
| R-06 | Research API rate limits or outages | Medium | Medium | Cache; degrade to uncited answers; multiple sources |
| R-07 | Model hallucinates citations or facts | High | High | Ground with real APIs; never fabricate DOIs; label uncertainty |
| R-08 | Secret accidentally committed | Low | High | `.gitignore`; tests; review; rotate on exposure |
| R-09 | Scope creep beyond six subjects | Medium | Medium | Config-driven scope guard; tests; docs |
| R-10 | Free-tier app sleeps / cold starts | High | Low | Keep startup fast; inform users |
| R-11 | Dependency breakage on upgrade | Medium | Medium | Pin versions; test before bump |
| R-12 | Out-of-scope or unsafe user input | Medium | Medium | Input validation; scope guard; no code execution |
| R-13 | Documentation drifts from code | Medium | Low | Update docs in the same change |
| R-14 | Storage/memory limits on free Cloud | Medium | Medium | Lean deps; bound session state; cache carefully |
| R-15 | Provider API shape changes | Medium | Medium | Isolate each provider in its own adapter |

## Review Process

- Review this register at the start of each phase.
- Add new risks as they appear.
- Close risks only when the mitigation is actually in place.
- Escalate High/High risks to the project owner immediately.
