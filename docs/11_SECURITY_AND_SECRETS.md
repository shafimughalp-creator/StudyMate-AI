# 11 — Security and Secrets

**Status:** Phase 0 baseline  
**Last updated:** 2026-12-07

## 1. Golden Rules

1. **Never commit secrets.** No API keys, tokens, passwords, or `.env` files.
2. **Never print secrets** to logs, terminal, docs, or chat.
3. **Never store real keys in tests or fixtures.**
4. **Least privilege.** One key per provider; restrict scope where possible.
5. **Rotate on exposure.** If a key leaks, revoke and replace immediately.

## 2. Secret Storage

| Environment | Mechanism | Committed? |
| ----------- | --------- | ---------- |
| Local dev | `.env` (loaded locally) | No (git-ignored) |
| Streamlit Cloud | `st.secrets` / `secrets.toml` | No (git-ignored) |
| Template | `.env.example` (empty placeholders) | Yes (safe) |

- `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `secrets.toml`,
  and `.streamlit/secrets.toml`.
- Never paste a real value into `.env.example` or documentation.

## 3. Required Secret Names (placeholders only)

```
GEMINI_API_KEY=
GROQ_API_KEY=
OPENROUTER_API_KEY=
OPENALEX_EMAIL=
OPENALEX_API_KEY=
SEMANTIC_SCHOLAR_API_KEY=
CROSSREF_MAILTO=
```

## 4. Handling Free-Tier Data

- Free AI tiers may log or review content; do not send sensitive data.
- Show a short notice in the app that free-tier providers may process content.
- Do not promise confidentiality on free tiers.

## 5. GitHub Security

- Account: `shafimughalp-creator`.
- Phase 0 is read-only: no pushes, no repo changes, no Actions.
- Token is stored in the OS keyring by the GitHub CLI; never print it.
- Future pushes use authenticated CLI sessions, not embedded tokens.

## 6. Dependency and Supply-Chain Hygiene

- Pin versions in `requirements.txt`.
- Review new dependencies before adding.
- Prefer widely used, maintained packages.
- Avoid packages that require paid services.

## 7. Input Safety

- Treat model output and API responses as untrusted.
- Do not execute code from model output.
- Validate diagram syntax before rendering.
- Escape text before document export.
- Enforce subject scope before provider calls.

## 8. Detection

The Phase 0 test suite checks:

- `.env` and `secrets.toml` are absent.
- `.env.example` contains only empty placeholders.
- No obvious key patterns (e.g., `sk-`, long tokens) appear in tracked text files.
- `.gitignore` excludes secret files.

## 9. Incident Response

1. Stop the action that exposed the secret.
2. Revoke/rotate the key at the provider.
3. Remove the secret from the working tree.
4. If committed, purge history and notify the owner.
5. Document the incident and prevention step.

## 10. Sources

- Streamlit secrets: https://docs.streamlit.io/develop/concepts/connections/secrets-management
