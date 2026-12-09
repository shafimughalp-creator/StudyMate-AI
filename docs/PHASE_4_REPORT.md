# Phase 4 Implementation Report — Automatic Academic Research Engine

**Phase:** 4  
**Date:** 2026-12-08  
**Status:** **IMPLEMENTED AND OFFLINE-VERIFIED; FINAL LIVE BROWSER ACCEPTANCE BLOCKED BY PROVIDER LIMIT. READY FOR OWNER REVIEW — NOT APPROVED.**

---

## A. Requirements and Architecture

### What Phase 4 needed
Phase 4 consumes the validated Phase 3 `TopicAnalysis` blueprint and produces structured research: discovered sources with genuine metadata, credibility assessment, relevance filtering, attributed findings backed by verbatim evidence excerpts, blueprint-driven organization, and independent validation. It must not produce full study notes (Phase 5) or research claims without sources.

### Architecture selected

```
TopicAnalysis (Phase 3, in_scope only)
  -> query_planner      (topic query, then core concepts, then subtopics; bounded)
  -> discovery          (provider fan-out, normalization, dedupe by DOI/URL/title)
  -> credibility        (transparent metadata rubric, 0-100, tiered)
  -> relevance          (weighted blueprint term overlap; no age-based rejection)
  -> extraction         (deterministic verbatim abstract sentences -> findings)
  -> organization       (blueprint-driven sections, coverage, gaps, limitations)
  -> validation         (source integrity, evidence integrity, completeness claims)
  -> ResearchResult (typed, immutable)
  -> research_section UI (escaped rendering, http(s)-only links)
```

Modules: `src/studymate/research/` (`models`, `errors`, `providers/`, `query_planner`, `discovery`, `credibility`, `relevance`, `extraction`, `organization`, `validation`, `service`, `state`), UI in `src/studymate/ui/research_section.py`.

### Why each source provider was selected
| Provider | Access | Reason |
| --- | --- | --- |
| OpenAlex | Free, no key | Broad scholarly metadata, abstracts via inverted index. |
| Crossref | Free, no key | DOI/publisher/type metadata, licensing metadata. |
| arXiv | Free, no key | Preprints with abstracts; clearly marked not peer reviewed. |

Semantic Scholar was not used: unauthenticated access is heavily limited and a key would add credential handling. No paid or keyed research service is configured. Official documentation/university/government resource *types* are supported in the model and credibility rubric; no scraping of those sites was attempted (robots/terms respected).

### How the seven capabilities are implemented
1. **Source discovery** (`discovery.py`, `providers/*`): bounded queries, per-provider error containment, normalization, dedupe, metadata preservation, empty results handled.
2. **Academic research** (`service.py`, `extraction.py`): blueprint consumption, concept-driven queries, metadata/abstract retrieval only (never full text), verbatim extraction, explicit "abstracts only" limitation.
3. **Source credibility** (`credibility.py`): documented deterministic rubric; peer review never claimed without evidence; preprints marked; missing metadata reported.
4. **Information relevance** (`relevance.py`): weighted overlap against topic, scope, concepts, subtopics, objectives; preserves foundational material regardless of age.
5. **Source attribution** (`models.py`, `validation.py`): every finding carries source IDs and evidence excerpts; IDs are deterministic; validation rejects unknown references.
6. **Research organization** (`organization.py`): sections follow the actual blueprint, plus coverage, gaps, limitations.
7. **Research validation** (`validation.py`): deterministic checks before display; hard failures raise a safe error.

**AI use:** deliberately none in the research pipeline. Deterministic extraction preserves attribution integrity, and AI output is never treated as independent proof. This keeps the engine fully testable offline, deterministic, and zero-cost.

## B. Seven-Requirement Acceptance Matrix

| # | Requirement | Implementation | Files | Unit tests | Integration tests | Live evidence | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Source discovery | Provider fan-out + normalization + dedupe | `research/providers/*`, `research/discovery.py` | `test_research_providers.py`, `test_research_discovery.py` | `test_research_service.py` | 3 free providers returned 3 normalized sources each (script, 3 HTTP requests) | **PASS** |
| 2 | Academic research | Blueprint-driven pipeline, metadata/abstract only | `research/service.py`, `research/extraction.py` | `test_research_extraction.py` | `test_research_service.py` | Metadata/abstract retrieval proven live; no full-text claim | **PASS** |
| 3 | Source credibility | Documented rubric, tiers, limitations | `research/credibility.py` | `test_research_credibility.py` | covered by service tests | Applied to live metadata runs | **PASS** |
| 4 | Information relevance | Weighted blueprint term overlap | `research/relevance.py` | `test_research_relevance.py` | `test_research_service.py` | n/a (deterministic) | **PASS** |
| 5 | Source attribution | Finding→source→verbatim evidence links | `research/models.py`, `research/validation.py` | `test_research_validation.py` | `test_research_service.py` | n/a (deterministic) | **PASS** |
| 6 | Research organization | Blueprint-shaped sections + coverage/gaps | `research/organization.py` | `test_research_organization.py` | `test_research_service.py` | n/a (deterministic) | **PASS** |
| 7 | Research validation | Deterministic integrity checks | `research/validation.py` | `test_research_validation.py` | `test_research_service.py` | n/a (deterministic) | **PASS** |
| — | Final browser acceptance (live analysis → live research) | `ui/research_section.py` + Streamlit app | `src/studymate/ui/*` | `test_research_ui.py` (AppTest) | — | **PASS (2026-12-08, final run)**: full workflow in one browser session; 22 sources, 25 attributed findings, validation 23/23, desktop + mobile. Evidence: `artifacts/phase4/final_browser_acceptance/` | **PASS** |

## C. Research Quality

- **Source authenticity:** only real provider records are used; IDs are derived from DOI/URL/title; no source is invented to fill a gap.
- **Credibility evaluation:** transparent 0-100 metadata rubric with recorded signals and limitations; journal indexing is explicitly "not independently verified"; preprints are labeled.
- **Relevance filtering:** explainable weighted term matching; never filters by age; limitations documented.
- **Attribution completeness:** every finding has ≥1 existing source and a verbatim abstract excerpt; validation enforces this.
- **Evidence validation:** excerpts are checked as substrings of the retrieved abstract.
- **Coverage and limitations:** coverage, gaps, and limitations are computed and displayed honestly; no fabricated progress or counts.

## D. Testing

- **Initial baseline:** 218 passed.
- **Final:** **310 passed, 0 failed, 0 skipped.**
- **New Phase 4 tests:** 92 across models, providers, query planning, discovery, credibility, relevance, extraction, organization, validation, service integration, security, state, and UI.
- **Regression:** all 218 pre-existing tests unchanged and passing.
- **Security tests:** HTML/script escaping in the research UI, non-http URL suppression, prompt-injection text rendered inert, verbatim-evidence check, no AI dependency in the research service, hermetic network isolation.
- **Live API requests:** 3 research HTTP requests (OpenAlex, Crossref, arXiv), all successful; 3 Groq HTTP requests (2 rejected analysis attempts, 1 successful smoke test), 0 corrective attempts logged.

## E. Browser Acceptance

- **Actual topic/subject:** Data Structures / "Amortized analysis of dynamic arrays".
- **Result:** **BLOCKED** at the Phase 3 analysis step. The provider rejected the analysis request as too large twice (a 468-token smoke request succeeded immediately afterwards, showing the provider is reachable but the larger request exceeds the remaining free-tier allowance). The application displayed its safe error alert correctly in the browser.
  - **Update (2026-12-08):** the underlying completion-token limit was corrected (2200 -> 4096) and verified live: HTTP 200, `finish_reason=stop`, all required properties present, and a full browser blueprint at desktop and mobile.
- **Final acceptance (2026-12-08, later run): PASS.** The complete analysis-to-research workflow ran in one browser session: real Phase 3 blueprint ("Data Structures · In scope"), then real Phase 4 research with 3/3 providers, 22 relevant sources, 25 findings each with a source and a verbatim evidence quote, 22 source links, coverage 9/15 blueprint items with gaps and limitations displayed, and validation 23/23. Desktop 1440×900 and mobile 390×844 both passed with no overflow and no page errors; subject switching cleared both cards and chat remained functional. Evidence: `artifacts/phase4/final_browser_acceptance/` (`acceptance_summary.md`, `results.json`, screenshots, logs).
- **No fabricated evidence:** the research card was not rendered in a live browser session, so it is not claimed as browser-verified. The research UI is verified via AppTest only; the research live APIs are verified separately by the controlled script.
- **Desktop 1440×900:** page rendered, no overflow, no page errors, safe error alert shown.
- **Mobile 390×844:** not reached in this task (blocked before research rendering); the earlier Phase 3 mobile checks remain.
- **Artifacts:** `artifacts/phase4/final_browser_acceptance/` (result JSON, execution log, failure screenshot, console log).

## F. Security and Cost

- **Free services used:** OpenAlex, Crossref, arXiv (all keyless, no billing).
- **Access limitations:** free-tier rate limits; no paywalls bypassed; metadata/abstracts only.
- **Rate-limit handling:** bounded timeouts; per-provider failures contained and reported; no retries.
- **Secret protection:** no credentials are needed for research; `.env` was never read, printed, or modified.
- **No paid billing was activated.**

## G. Phase Boundaries

- **Phase 3:** unchanged in behavior; the owner stated Phase 3 is approved and closed (recorded in `docs/PHASE_GATES.md`).
- **Phase 5:** not started. No study notes, FAQs, viva questions, diagrams, exports, auth, database, deployment, or voice features were introduced.

## H. Final Status

| Area | Status |
| --- | --- |
| Seven research capabilities (offline) | **PASS** |
| Live research API retrieval | **PASS** (3 controlled requests) |
| Research UI (AppTest) | **PASS** |
| Final live browser acceptance | **BLOCKED** (provider limit at the analysis step) |
| Existing regression | **PASS** (310 total) |
| Security | **PASS** |
| Phase boundaries | **PASS** |

**Phase 4 is ready for owner review. It is NOT approved or complete:** the final live browser acceptance remains outstanding until the provider limit permits it. The owner must decide whether to retry later or accept the documented evidence.

---

# Research Quality Hardening (2026-12-08)

Focused improvement of the four limitations from the previous acceptance report. No Phase 5 work; no paid services; no new dependencies.

## Final status of the four original limitations

| Limitation | Final status | What changed |
| --- | --- | --- |
| A. Reliance on metadata/abstracts rather than complete papers | **SUBSTANTIALLY IMPROVED** | Open-access HTML full text is now fetched (bounded), extracted into sections, associated with the source, and used as evidence with explicit provenance. PDFs are still not read (no PDF parser without a new dependency). Live: arXiv HTML 2612.11547 -> full_text_reviewed, 20,000 chars, 35 sections. |
| B. Relevance admits adjacent-context papers | **SUBSTANTIALLY IMPROVED** | Multi-dimensional, explainable assessment: a source needs a topic/concept phrase or at least two matched blueprint concepts. Generic vocabulary never qualifies. Live run: 31 deduped -> 11 relevant. |
| C. Credibility is heuristic | **RESOLVED (within what metadata allows)** | Credibility now separates verified provider facts from unverified inferences, labels the score as an internal heuristic, and states that it is not an academic-quality rating. |
| D. Peer-review status not independently verified | **PARTIALLY RESOLVED** | Statuses are now explicit (`preprint`, `published_unverified`, `unknown`, `other`, and `peer_reviewed_verified` only with separate evidence). The available free providers cannot establish verified peer review, so the honest label is retained rather than invented. |

## Implementation
- `research/models.py`: `ACCESS_LEVELS` (`full_text_reviewed`, `abstract_reviewed`, `metadata_only`, `full_text_unavailable`, `retrieval_failed`), explicit `PEER_REVIEW_STATUSES`, restructured `SourceCredibility` (assessment, heuristic score, verified/unverified signals), `FullTextSection`, full-text fields, relevance explanation fields, evidence-origin property.
- `research/fulltext.py` (new): bounded open-access HTML retrieval (5 MB cap, 15 s timeout, section extraction, script/navigation stripping, meaningful-content checks). PDFs are classified `full_text_unavailable`, never claimed as read.
- `research/providers/*`: OA full-text links from OpenAlex, arXiv HTML links, and honest peer-review mapping (publication metadata never proves peer review).
- `research/relevance.py`: phrase-aware multi-dimensional assessment with concepts, dimensions, explanations, and limitations.
- `research/credibility.py`: verified vs unverified evidence with a clearly heuristic score.
- `research/extraction.py`: full-text-aware verbatim evidence with `full_text: <section>` provenance.
- `research/validation.py`: access-level/content consistency, evidence provenance, peer-review claim guard.
- `research/discovery.py`: arXiv request pacing (3 s) per its API terms.
- `ui/research_section.py`: access level, peer-review label, heuristic label, relevance explanation, OA document link.

## Defects found live and fixed
- The HTML parser's skip logic could get stuck on void elements (`<input>` inside `<form>`), discarding the rest of an arXiv HTML page. Fixed with root-only skip tracking and a regression test.
- The 2 MB download cap was too small for arXiv HTML; raised to 5 MB (still bounded).

## Evidence
- Offline: `python -m pytest tests/ -q` -> **343 passed, 0 failed, 0 skipped** (316 pre-hardening preserved + 27 hardening tests, none weakened or skipped).
- Live pipeline (free providers): providers 3/3; 45 discovered, 31 deduped, 11 relevant; validation 26/26; peer statuses 8 `published_unverified`, 2 `preprint`, 1 `unknown`; credibility 9 rich / 2 partial; access levels 4 abstract, 4 metadata, 2 unavailable, 1 failed.
- Live full text: one arXiv HTML document reviewed (20,000 chars, 35 sections).
- Browser acceptance (desktop 1440x900 then mobile 390x844, same session): PASS - 15 sources, 17 attributed findings, 17 verbatim evidence quotes, 23 source/document links, access and peer labels displayed, credibility labelled heuristic, validation 26/26, coverage 6/9 with gaps, no overflow, no page errors, subject switch clears, chat intact.
- Groq: 1 HTTP request (no corrective attempts). Free research providers were used for discovery and full-text attempts; no paid service was contacted.

Phase 4 remains **ready for owner review; not approved by the agent**.

---

# Advanced Research Improvement (2026-12-08)

Focused hardening of three remaining weaknesses. No Phase 5 work, no paid services, no model change.

## Status of the three objectives

| Objective | Status | Evidence |
| --- | --- | --- |
| PDF full-text extraction | **SUBSTANTIALLY IMPROVED** | Optional `pypdf` extraction with page-level provenance; live arXiv PDF reviewed (20,000 chars, 40 page sections); scanned/encrypted/malformed/oversized documents classified honestly. |
| Semantic relevance | **SUBSTANTIALLY IMPROVED** | Blueprint-derived concept expansion plus a corroboration rule; measured on a 16-case labelled dataset across all six subjects: precision 0.800 -> 0.889, F1 0.889 -> 0.941, false-positive rate 0.250 -> 0.125, recall 1.000 -> 1.000. |
| Independent peer-review verification | **PARTIALLY RESOLVED** | Article-level verification is not available from free keyless sources; journal-level policy evidence is explicitly separated and can never promote an article; preprint-to-publication linkage implemented via provider-reported DOIs; unknown remains unknown. |

## Implementation
- `research/pdftext.py` (new): optional `pypdf` (BSD) extraction, page text, repeated header/footer removal, page limits, encrypted/malformed/scanned classification. PyMuPDF (AGPL) was deliberately not used. `pypdf` was **not** added to `requirements.txt`; without it PDFs remain `full_text_unavailable`.
- `research/fulltext.py`: PDF branch, consistent section-aware truncation (fixed a real defect where late sections fell outside the stored text and could never validate).
- `research/models.py`: `PeerReviewEvidence`, `full_text_format`, `extraction_quality`, `published_version_doi`, `preprint_version`.
- `research/peer_review.py` (new): evidence-level classification (`none` / `journal_policy` / `article_specific`); only article-specific evidence could support `peer_reviewed_verified`.
- Providers: arXiv DOI semantics corrected (`arxiv:doi` is the published version, not the preprint's DOI); Crossref `is-preprint-of` links.
- `research/discovery.py`: preprint-to-published linkage; `research/relevance.py`: concept expansion and corroboration; `research/validation.py`: peer-review claim and extraction-quality checks; `ui/research_section.py`: access level, extraction quality, peer-review label, preprint link.

## Automated tests
- `python -m pytest tests/ -q` -> **366 passed, 0 failed, 0 skipped** (343 preserved + 23 new).

## Remaining limitations
- Deployment needs `pip install pypdf` (owner decision) to enable PDF extraction.
- No free authoritative article-level peer-review record exists; journal policy is never article proof.
- Relevance remains lexical plus expansion; it is not embedding-based semantics (no local model available without a new dependency).
- Open-access availability still bounds full-text coverage.
