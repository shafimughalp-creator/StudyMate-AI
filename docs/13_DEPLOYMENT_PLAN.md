# 13 — Deployment Plan

**Status:** Phase 0 plan  
**Last updated:** 2026-12-07  
**Target:** Streamlit Community Cloud (free tier)

## 1. Objective

Deploy StudyMate AI publicly at zero cost using Streamlit Community Cloud, with
secrets managed via `st.secrets`.

## 2. Platform Facts (researched)

- Free tier hosting.
- Region: US.
- Base image: Debian 11 (at time of research).
- App updates rate-limited to about 5 per minute.
- Requires a **released, security-supported Python version**.

## 3. Python Version Risk

- Local environment: Python **3.14.7**.
- Streamlit Community Cloud may not support 3.14.x yet.
- **Action before Phase 10:** confirm the exact Cloud-supported Python versions
  from the official docs and pin a supported version (e.g., via `runtime.txt` or
  the Cloud advanced settings). Update `requirements.txt` accordingly.

Do not assume local Python equals Cloud Python.

## 4. Pre-Deployment Checklist (Phase 10)

- [ ] App runs locally with `streamlit run`.
- [ ] `requirements.txt` pinned and installs cleanly.
- [ ] Python version pinned to a Cloud-supported release.
- [ ] No secrets in the repo; `secrets.toml` absent from git.
- [ ] `.env.example` contains placeholders only.
- [ ] Full test suite passes.
- [ ] Graphviz binary availability verified on Cloud (or Mermaid fallback ready).
- [ ] Resource limits understood (memory/CPU/timeouts).
- [ ] App handles provider rate limits gracefully.

## 5. Secrets on Cloud

- Add secrets in the Streamlit Cloud app settings (TOML editor).
- Never commit `secrets.toml`.
- Mirror the keys from `.env.example`.
- Rotate keys if exposed.

## 6. Deployment Steps (Phase 10)

1. Create/push the repository (after Phase 1+ approval).
2. Sign in to Streamlit Community Cloud with GitHub.
3. Create a new app pointing at the repo and entry file.
4. Set the supported Python version.
5. Add secrets in app settings.
6. Deploy and verify the health check.
7. Test rate-limit and safe-failure behavior live (no paid fallback exists).

## 7. Resource Limits

- Free tier has memory/CPU limits and sleeps after inactivity.
- Keep dependencies lean; avoid heavy models locally.
- Cache expensive work.
- Verify startup time.

## 8. Rollback

- Keep the last known-good commit tagged.
- If a deploy fails, redeploy the previous tag.
- Document the failure and fix forward.

## 9. Monitoring (free)

- Streamlit Cloud app logs.
- Provider dashboards for quota.
- Manual smoke tests after each deploy.

## 10. Phase 0 Boundary

No deployment occurs in Phase 0. This document records the plan only.

## 11. Sources

- Deploy docs: https://docs.streamlit.io/deploy/streamlit-community-cloud
- Status: https://docs.streamlit.io/deploy/streamlit-community-cloud/status
- App dependencies: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies
- Secrets: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management
