# 12 — GitHub Workflow

**Status:** Phase 0 baseline  
**Last updated:** 2026-12-07  
**Account:** `shafimughalp-creator`

## 1. Phase 0 Rules (Read-Only)

During Phase 0:

- **Do not** create, modify, push, rename, or delete repositories.
- **Do not** create GitHub Actions workflows.
- **Do not** change repository settings.
- Inspection and planning only.

The GitHub CLI is authenticated as `shafimughalp-creator`; the token is stored in
the OS keyring and must never be printed or documented.

## 2. Preconditions Verified

- GitHub CLI authenticated.
- Token scopes: `gist`, `read:org`, `repo`, `workflow`.
- 10 public repositories on the account.
- No existing StudyMate repository was found.

## 3. Planned Repository (Phase 1+, after approval)

- **Name:** `StudyMate_AI` (or `studymate-ai`).
- **Visibility:** private during development; public only if the owner decides.
- **Default branch:** `main`.
- **Protection:** require PR review and passing checks once CI exists.

## 4. Branching Model

| Branch | Purpose |
| ------ | ------- |
| `main` | Stable, deployable. |
| `feat/<scope>` | New feature work. |
| `fix/<scope>` | Bug fixes. |
| `docs/<scope>` | Documentation only. |
| `chore/<scope>` | Tooling/maintenance. |

Rules:

- Short-lived branches; squash-merge into `main`.
- Descriptive commit messages (imperative mood).
- One logical change per PR.

## 5. Commit Convention

```
<type>(<scope>): <summary>

<body optional>
```

Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`.

Examples:

- `docs(phase0): add provider strategy`
- `test(foundation): add subject config checks`
- `feat(scope): reject out-of-scope subjects`

## 6. Pull Requests

- Link the phase/issue.
- Include what changed, why, and how it was tested.
- Paste real test output; never fabricate.
- Request review before merging to `main`.

## 7. Secrets in GitHub

- Never commit `.env` or `secrets.toml`.
- If CI is added later, use repository secrets, not plaintext.
- Do not add Actions until the owner approves Phase 1+ work.

## 8. Release Tags

- Tag phases (`v0.1.0-phase0`, etc.) after acceptance.
- Keep a changelog entry per tag.

## 9. Phase 0 Boundary

No repository is created or modified in Phase 0. This is a plan for later phases.
