# 14 — Rate Limits and Quotas

**Status:** Current reference (Phase 2 implemented; single free provider)  
**Last updated:** 2026-12-07

## 1. Why This Matters

Every free tier has limits. StudyMate AI must detect those limits, tell the user
clearly, and stop safely. It must **never** switch to a paid tier or silently
fall back to another provider.

**Current rule:** one provider only — Groq Cloud Free plan. A 429/quota failure
becomes a safe user-facing error. There is no provider rotation and no paid
fallback.

## 2. Active Provider Limits

### 2.1 Groq Free Plan (configured)

- Model `openai/gpt-oss-20b`.
- **30 RPM, 1,000 RPD, 8K TPM, 200K TPD** at the time of writing.
- Limits are provider-controlled and can change without notice.
- The app also keeps a local per-session request cap as a safeguard; it does
  not replace the provider's limits.

### 2.2 Evaluated but Not Configured (historical research context)

These were considered earlier. None is active in the current implementation.

| Provider | Free-tier position at research time | Status |
| --- | --- | --- |
| Google Gemini | Free RPM/RPD not published on the rate-limits page; free-tier content may be used to improve Google products; EEA/UK/Switzerland require paid services | Not configured |
| OpenRouter free models | 20 RPM, 50 RPD for accounts with fewer than 10 credits purchased | Not configured |
| Mistral | API requires prepaid credits (HTTP 402) | Excluded |
| Cerebras | Trial credits only, after adding a payment method | Excluded |

## 3. Research API Limits (future phase, not implemented)

| API | Free access | Notes |
| --- | ----------- | ----- |
| OpenAlex | Yes; free key raises budget 10× | Key needed for cursor paging past page 1 |
| Crossref | Yes | Include `mailto` for polite pool |
| arXiv | Yes | Follow API terms; avoid aggressive polling |
| Semantic Scholar | Yes with key | Unauthenticated access heavily limited |
| Open Library | Yes | No key for basic use |

Exact numeric limits vary; verify at each provider before Phase 4.

## 4. Handling Strategy

1. **Detect:** catch 429/quota errors and read retry hints.
2. **Inform:** show a clear message with suggested retry timing when known.
3. **Stop safely:** keep the student's input, do not fabricate a response, and do
   not retry automatically in Phase 2 (Phase 3 design is also single-attempt).
4. **Cache:** only where a future phase explicitly adds safe caching; not in
   Phase 2.
5. **Never:** rotate providers, loop infinitely, hide the failure, or use a paid
   tier.

## 5. Budget Guards

- Track per-session request counts (`app_request_limit`).
- Prefer concise prompts and bounded history/completion tokens.
- Avoid unnecessary provider calls.
- Keep the Phase 3 analysis action explicit so chat usage is not doubled.

## 6. User-Facing Messaging

- "Free-tier limit reached. Try again in X seconds." (when known)
- "The free AI service is temporarily unavailable. Please retry later."
- "The free AI service is not configured. Add a Groq key to continue."
- Never mention internal keys, raw provider payloads, or a nonexistent backup
  provider.

## 7. Review Cadence

- Re-check limits at the start of every phase that touches an external provider.
- Update this document and `05_AI_PROVIDER_STRATEGY.md` together.
