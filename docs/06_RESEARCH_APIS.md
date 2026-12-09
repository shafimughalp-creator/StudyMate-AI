# 06 — Research APIs

**Status:** Phase 0 research baseline  
**Last updated:** 2026-12-07  
**Constraint:** Free access only; no payment.

## 1. Purpose

Ground StudyMate AI answers in real, citable scholarly sources using APIs that
offer free access. Research grounding is a Phase 4 feature; this document records
the landscape and constraints.

## 2. Candidate APIs

### 2.1 OpenAlex

- **Free:** Yes. Basic queries work without a key.
- **Free key:** Available via an account; raises the daily budget (10×) and is
  required for cursor paging past the first page.
- **Use for:** Broad scholarly metadata, works, authors, concepts.
- **Plan:** Use a free key (polite pool) for reliable, higher-volume access.
- **Docs:** https://docs.openalex.org/

### 2.2 Crossref

- **Free:** Yes. REST API for metadata.
- **Best practice:** Include a `mailto` in requests to join the polite pool.
- **Use for:** DOI metadata, journal articles, citation lookup.
- **Docs:** https://www.crossref.org/documentation/retrieve-metadata/rest-api/

### 2.3 arXiv

- **Free:** Yes. API for preprints.
- **Constraints:** Follow the API terms of use; rate-limit requests; prefer bulk
  over frequent polling.
- **Use for:** Preprints in CS, AI, and related fields.
- **Docs:** https://info.arxiv.org/help/api/tou.html

### 2.4 Semantic Scholar

- **Free:** Yes, with API key; unauthenticated access is heavily rate-limited.
- **Use for:** Paper search, citations, abstracts.
- **Note:** Free key requested via the product page; respect rate limits.
- **Docs:** https://www.semanticscholar.org/product/api

### 2.5 Open Library

- **Free:** Yes. No key required for basic use.
- **Use for:** Book metadata for textbooks and references.
- **Docs:** https://openlibrary.org/developers/api

## 3. Recommended Order

1. **OpenAlex** — primary metadata source (broad coverage, free key).
2. **Crossref** — DOI verification and journal metadata.
3. **arXiv** — preprints for technical subjects.
4. **Semantic Scholar** — citation graph enrichment (when key available).
5. **Open Library** — books/textbooks.

## 4. Client Design (Phase 4 target)

- One adapter per API under `src/studymate/research/`.
- Shared HTTP helper with timeout, retry, and polite headers.
- Normalize results into a common `Reference` model:
  `title`, `authors`, `year`, `doi`, `url`, `source`, `abstract?`.
- Cache responses to respect rate limits and reduce load.
- Every citation shows its source and a resolvable URL.

## 5. Rate-Limit and Politeness Rules

- Set a descriptive `User-Agent` and a contact `mailto` where supported.
- Back off on 429/5xx with bounded retries.
- Cache aggressively; avoid duplicate queries.
- Never scrape HTML when an API exists.
- Respect each API's published terms.

## 6. Failure Handling

- If a research API fails, answer without citations and label the answer clearly.
- Never fabricate a citation, DOI, or URL.
- If metadata is incomplete, show what is available.

## 7. Secrets

- `OPENALEX_EMAIL`, `OPENALEX_API_KEY`, `SEMANTIC_SCHOLAR_API_KEY`,
  `CROSSREF_MAILTO` are placeholders in `.env.example`.
- Real values live only in local `.env` or Cloud `st.secrets`.

## 8. Open Questions for Phase 4

- Exact current OpenAlex free-key daily budget.
- Semantic Scholar key turnaround time.
- Best caching layer (in-memory vs file) within Streamlit constraints.
- Citation formatting standard for the app (APA/MLA/IEEE).
