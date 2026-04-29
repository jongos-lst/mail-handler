# Deployment Runbook

This document is the single source of truth for deploying Mail Handler, rotating secrets, and rolling back.

## Architecture

| Surface | Provider | Trigger | Source of truth |
|---|---|---|---|
| Backend API (FastAPI) | Fly.io app `mail-handler` (region `sin`) | `.github/workflows/deploy-backend.yml` on push to `main` | GHCR image `ghcr.io/jongos-lst/mail-handler:<sha>` |
| Database migrations (Alembic) | Fly `release_command` | Runs in a one-shot machine before each deploy promotion | `api/alembic/versions/` |
| Frontend (Next.js) | Vercel | Vercel's GitHub integration on push to `main` (prod) and PR (preview) | `web/` directory |
| SAST | GitHub CodeQL | Per-PR + weekly Monday 06:00 UTC | `.github/workflows/codeql.yml` |
| Dependency updates | Dependabot | Weekly | `.github/dependabot.yml` |

The frontend is **not** deployed from GitHub Actions. Vercel handles it natively and posts preview URLs as PR checks.

---

## Secrets

### GitHub Actions secrets

Set in **Repo Settings → Secrets and variables → Actions**.

| Name | Source | Used by |
|---|---|---|
| `FLY_API_TOKEN` | `flyctl auth token` | `deploy-backend.yml` |
| `GITLEAKS_LICENSE` | Optional. Free for OSS; required for orgs. Leave unset on personal repos. | `ci.yml` |

`GITHUB_TOKEN` is provided automatically — no action needed for GHCR auth.

### Fly secrets

Set with `flyctl secrets set NAME=value` (one restart per call; batch with multiple `KEY=value` args).

| Name | Purpose |
|---|---|
| `DATABASE_URL` | Postgres connection string (Neon `ap-southeast-1`) |
| `APP_ENCRYPTION_KEY` | Key used to encrypt OAuth refresh tokens at rest. **Rotation requires re-encrypt migration — see below.** |
| `GOOGLE_CLIENT_ID` | OAuth client id |
| `GOOGLE_CLIENT_SECRET` | OAuth client secret |
| `GOOGLE_REDIRECT_URI` | Must match Google Cloud Console config exactly |
| `WEB_URL` | Frontend public URL (used for redirects) |

List the current names (not values) with `flyctl secrets list`.

### Vercel environment variables

Set in **Vercel Dashboard → Project → Settings → Environment Variables** for both Production and Preview scopes.

| Name | Value |
|---|---|
| `NEXT_PUBLIC_API_URL` | `https://mail-handler.fly.dev` |

That is the only frontend env var. If it changes, Vercel must be redeployed.

---

## Deploy flow

1. Open a PR. CI runs three parallel jobs (backend, frontend, security). Vercel posts a preview URL.
2. Get an approving review (CODEOWNERS auto-requests it).
3. Merge to `main` (linear history is enforced; rebase or squash).
4. `deploy-backend.yml` triggers automatically:
   1. Build multi-stage Docker image.
   2. Push to `ghcr.io/jongos-lst/mail-handler:<sha>` (and `:latest`).
   3. `flyctl deploy --image <ghcr>:<sha> --remote-only`.
   4. Fly's `release_command` runs `alembic upgrade head` in a one-shot VM.
   5. New machines come up with the new image.
   6. Smoke check: `curl https://mail-handler.fly.dev/healthz` (5 retries, 10 s apart).

If any step fails, the deploy aborts and the prior release stays live.

---

## Rollback

The image registry is the source of truth. To roll back:

```bash
# 1) Find the SHA you want to roll back to.
flyctl releases --app mail-handler

# 2) (Or) list GHCR tags.
gh api /users/jongos-lst/packages/container/mail-handler/versions \
  | jq -r '.[].metadata.container.tags[]'

# 3) Re-deploy that tag.
flyctl deploy \
  --app mail-handler \
  --image ghcr.io/jongos-lst/mail-handler:<prev-sha> \
  --remote-only

# 4) Verify.
curl -fsS https://mail-handler.fly.dev/healthz
```

Note: rolling back the app does **not** roll back DB migrations. If the failed release introduced a migration, write a forward-only "fixing" migration instead.

---

## Secret rotation

### Routine secrets (Google OAuth, DATABASE_URL, WEB_URL)

```bash
flyctl secrets set NAME=newvalue --app mail-handler
# Fly restarts the app automatically (one machine at a time).
```

Verify with `flyctl logs` and a /healthz curl.

### `APP_ENCRYPTION_KEY` rotation (NOT routine)

The OAuth refresh tokens stored in `users.google_refresh_token_enc` are encrypted with this key. Rotating it without re-encrypting the column makes existing tokens unreadable — every user has to re-authorize.

Procedure (out of scope for this runbook; treat as a tracked migration):

1. Add new key alongside old key in Fly secrets (e.g. `APP_ENCRYPTION_KEY_NEW`).
2. Write a one-off migration that decrypts each row with the old key and re-encrypts with the new key.
3. Run the migration via Fly's `release_command` on a deploy.
4. Swap secrets: old `APP_ENCRYPTION_KEY` is removed, `APP_ENCRYPTION_KEY_NEW` is renamed to `APP_ENCRYPTION_KEY`.
5. Re-deploy.

If you skip the re-encryption step, expect every user to be logged out and requested to re-authorize.

---

## Adding a new secret

1. Add the key to `.env.example` with a placeholder value (no real secret).
2. `flyctl secrets set NAME=value --app mail-handler`.
3. Append the new entry to the **Fly secrets** table above.
4. If the frontend needs it, also set the `NEXT_PUBLIC_*` variant in Vercel.

---

## Branch protection

Applied once via:

```bash
gh api -X PUT repos/jongos-lst/mail-handler/branches/main/protection \
  -F required_status_checks.strict=true \
  -F 'required_status_checks.contexts[]=backend (lint + test)' \
  -F 'required_status_checks.contexts[]=frontend (lint + typecheck + build)' \
  -F 'required_status_checks.contexts[]=security (gitleaks + pip-audit + npm audit)' \
  -F enforce_admins=false \
  -F required_pull_request_reviews.required_approving_review_count=1 \
  -F required_pull_request_reviews.dismiss_stale_reviews=true \
  -F restrictions= \
  -F required_linear_history=true \
  -F allow_force_pushes=false \
  -F allow_deletions=false
```

Verify:

```bash
gh api /repos/jongos-lst/mail-handler/branches/main/protection
```

Required status check names must match the job names in `.github/workflows/ci.yml`. Update both together.

---

## First-deploy gotchas

1. The first push of an image creates the `mail-handler` package on GHCR as **private**. Fly cannot pull private GHCR images without auth. Visit `https://github.com/users/jongos-lst/packages/container/mail-handler/settings` and toggle to **Public**.
2. CodeQL's first run takes ~10 minutes; subsequent runs are cached.
3. Release Drafter creates the first draft only after the first PR merge to `main`.
