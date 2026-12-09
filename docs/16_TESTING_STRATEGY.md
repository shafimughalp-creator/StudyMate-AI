# 16 — Testing Strategy

**Status:** Phase 2 implemented; test isolation hardened; Phase 3 planning only  
**Last updated:** 2026-12-07

## 1. Goals

- Prove the foundation and the approved Phase 2 behavior are correct.
- Catch scope drift, secret leaks, and broken structure early.
- Keep every automated test free, fast, deterministic, and offline.
- Never report a mocked test as a live integration test.

## 2. Current Suites

### 2.1 Phase 0 foundation — 17 checks

`tests/test_phase0_foundation.py`:

1. Project root exists.
2. Required root files exist.
3. `config/subjects.json` is valid JSON.
4. Exactly six subjects are defined.
5. Subject names match the approved six exactly.
6. Every subject has required fields.
7. Subject `order` values are unique and cover 1–6.
8. `APPROVED_SUBJECTS` in the package matches the config.
9. `AGENTS.md` exists and is non-trivial.
10. `README.md` exists and is non-trivial.
11. `requirements.txt` lists required dependencies.
12. `.gitignore` excludes secret files.
13. `.env.example` contains only empty placeholders.
14. Secret files, **when present**, are protected by `.gitignore` (a local
    `.env` is expected during development; its absence is no longer required).
15. All required docs files exist and are non-empty.
16. `PHASE_0_REPORT.md` contains sections A–V.
17. No obvious secret patterns appear in scanned text files (`.env` is not
    scanned).

### 2.2 Phase 1 application — config, scope, state, UI

- `tests/test_phase1_config.py` — subject loader/validation.
- `tests/test_phase1_scope_guard.py` — structural subject/topic validation.
- `tests/test_phase1_state.py` — session state, submit/reset, subject switching,
  stale-error clearing with the configured input limit.
- `tests/test_phase1_ui.py` — Streamlit AppTest shell and interaction checks.

### 2.3 Phase 2 AI tutor

- `tests/test_phase2_settings.py` — settings defaults and masked secret status.
- `tests/test_phase2_factory.py` — provider selection, missing key, unknown
  provider.
- `tests/test_phase2_provider.py` — mocked Groq HTTP success/auth/rate-limit/
  server/empty-response behavior.
- `tests/test_phase2_ai_service.py` — prompt assembly, history trimming, provider
  call, empty-response rejection.
- `tests/test_phase2_workflows.py` — end-to-end UI workflows with a fake AI
  service (first question, follow-up context, subject switching, reset,
  validation, safe provider errors, missing key, no key rendering).

### 2.4 Security isolation

- `tests/test_security_isolation.py` — proves that the real key is hidden, a
  local `.env` cannot configure the AI during tests, and requests/socket calls
  are blocked.

## 3. Hermetic Test Isolation

`tests/conftest.py` installs two autouse fixtures:

1. **Credential isolation**
   - imports settings first (so its one-time `.env` load has already happened);
   - removes `GROQ_API_KEY` from the environment;
   - disables `load_dotenv` for any future reload;
   - wraps `get_secret` so `GROQ_API_KEY` always resolves to an empty string
     during tests.

2. **Network isolation**
   - patches `requests.adapters.HTTPAdapter.send` to raise;
   - patches `socket.create_connection` to raise.

Consequences:

- Tests pass with or without a local `.env`.
- A stray live call fails loudly instead of consuming free-tier quota.
- Production configuration is unchanged; the patches exist only inside pytest.
- Tests that need a configured provider pass a fake key in an `AISettings`
  object and monkeypatch the service layer.

## 4. How to Run

```powershell
python -m pytest tests/ -v
python -m pytest tests/ -q
```

Record the actual output. Do not fabricate or omit failures.

## 5. Test Conventions

- pytest style (`test_*` functions, plain asserts).
- No network calls in the standard suite.
- No real secrets or keys.
- Deterministic; no random data.
- Clear failure messages.
- Do not delete or weaken tests to improve the pass count.
- Mocked providers must return responses matching the existing
  `ProviderResponse` contract.

## 6. Live Checks (outside pytest)

- `scripts/live_smoke.py` is an explicit live check against Groq.
- It makes one small request through `AIService` and prints only provider, model,
  finish reason, token counts, and pass/fail.
- It never prints the key or raw model text.
- Run it only when intentional; it consumes free-tier quota.

## 7. Phase 3 Planned Test Matrix (not implemented)

- **Models:** typed blueprint, nested records, serialisation, original-topic
  preservation.
- **Schema:** strict JSON Schema shape, `additionalProperties: false`, required
  properties, enums.
- **Parser:** plain JSON, Markdown fences, extra prose, invalid JSON, empty text,
  arrays/scalars, truncated JSON.
- **Validation:** missing fields, wrong types, invalid enums, placeholders,
  duplicates, list bounds, subject mismatch, out-of-scope, ambiguous.
- **Service:** valid, unseen, ambiguous, out-of-scope, malformed, truncated,
  auth/rate/network/provider failures, no provider call on invalid input, ambiguity
  clarification flow, no blueprint before clarification.
- **UI/state:** analyze action, rendering, subject-change clearing, clear
  analysis, safe errors, HTML escaping, no live calls.
- **Live:** a separate small smoke check; never part of pytest. Post-approval, a
  controlled structured-output live check with strict success criteria; maximum two
  live requests.

Phase 3 content validation must be proportional to the topic. The earlier draft's
fixed minimum counts are removed; only structural completeness and meaningful
content are required. Final consolidated matrix:
`docs/PHASE_3_ACCEPTANCE_TEST_MATRIX.md`.
