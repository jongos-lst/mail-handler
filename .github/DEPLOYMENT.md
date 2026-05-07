# Deployment Runbook

This document is the single source of truth for deploying Mail Handler, rotating secrets, and rolling back.

## Architecture

| Surface | Provider | Trigger | Source of truth |
|---|---|---|---|
| Backend API (FastAPI) | Render Web Service `mail-handler` | Render's GitHub integration on push to `main` (configured by `render.yaml`) | This repo |
| Database migrations (Alembic) | Container CMD (`alembic upgrade head && exec uvicorn …`) | Runs at the start of every container boot — Render Free doesn't allow `preDeployCommand`, so we chain it in the entrypoint instead. A failed migration exits non-zero; Render keeps the prior release live. | `api/alembic/versions/` |
| Cron safety-net poll | GitHub Actions (`cron-poll.yml`) | Every 15 min — POSTs `/internal/poll` with a shared secret | `.github/workflows/cron-poll.yml` |
| Frontend (Next.js) | Vercel | Vercel's GitHub integration on push to `main` (prod) and PR (preview) | `web/` directory |
| Container image (audit trail) | GHCR `ghcr.io/jongos-lst/mail-handler:<sha>` | `deploy-backend.yml` build job on push to `main` | `Dockerfile.api` |
| SAST | GitHub CodeQL | Per-PR + weekly Monday 06:00 UTC (skipped on private repos until GHAS / public) | `.github/workflows/codeql.yml` |
| Dependency updates | Dependabot | Weekly | `.github/dependabot.yml` |

The frontend is **not** deployed from GitHub Actions. Vercel handles it natively and posts preview URLs as PR checks.

The backend's GHCR image is published as a CI smoke + audit trail. Render builds independently from source on each push — this is by design (Render Free can't pull from private registries without paid add-ons).

---

## First-time setup

### Render

1. Go to [Render Dashboard](https://dashboard.render.com/) → **New +** → **Blueprint** → connect this repo.
2. Render reads `render.yaml` and provisions the `mail-handler` web service. Pick the `main` branch.
3. **Set secrets** in **Render → mail-handler → Environment** (every var marked `sync: false` in `render.yaml`):

   | Name | Value |
   |---|---|
   | `DATABASE_URL` | Postgres connection string (Neon recommended) |
   | `APP_ENCRYPTION_KEY` | `python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'` |
   | `GOOGLE_CLIENT_ID` | OAuth client id |
   | `GOOGLE_CLIENT_SECRET` | OAuth client secret |
   | `GOOGLE_REDIRECT_URI` | Must match Google Cloud Console exactly, e.g. `https://mail-handler.onrender.com/auth/callback` |
   | `WEB_URL` | Frontend public URL (Vercel deployment) |
   | `CRON_SHARED_SECRET` | `python -c 'import secrets; print(secrets.token_urlsafe(32))'` |
   | `CORS_ORIGINS` | Comma-separated, e.g. `https://your-app.vercel.app,http://localhost:3000` |

4. Trigger a deploy (Render does this automatically on the first save).
5. Note the public URL (e.g. `https://mail-handler.onrender.com`) — needed for the frontend env var and the cron workflow.

### GitHub Actions

Set in **Repo Settings → Secrets and variables → Actions**.

**Repository variables** (visible, used by workflow `if:` conditions):

| Name | Value |
|---|---|
| `APP_URL` | Public Render URL, e.g. `https://mail-handler.onrender.com`. Enables the smoke-check job in `deploy-backend.yml` and the cron-poll workflow. |

**Repository secrets:**

| Name | Source | Used by |
|---|---|---|
| `CRON_SHARED_SECRET` | Same value you set in Render | `cron-poll.yml` |
| `GITLEAKS_LICENSE` | Optional. Free for OSS; required for orgs. Leave unset on personal repos. | `ci.yml` |

`GITHUB_TOKEN` is provided automatically — no action needed for GHCR auth.

### Vercel

Set in **Vercel Dashboard → Project → Settings → Environment Variables** for both Production and Preview scopes.

| Name | Value |
|---|---|
| `NEXT_PUBLIC_API_URL` | `https://mail-handler.onrender.com` (or your custom domain) |

That is the only frontend env var. If it changes, Vercel must be redeployed.

---

## Deploy flow

1. Open a PR. CI runs three parallel jobs (backend, frontend, security). Vercel posts a preview URL.
2. Get an approving review (CODEOWNERS auto-requests it).
3. Merge to `main` (linear history is enforced; rebase or squash).
4. Two things fire in parallel:
   1. **Render** auto-deploys: pulls the new commit, builds the Docker image, starts the container (which runs `alembic upgrade head` then `uvicorn`), and shifts traffic when `/healthz` returns 200. Visible in Render dashboard.
   2. **`deploy-backend.yml`** runs:
      - `build`: rebuilds + pushes the image to GHCR (audit trail).
      - `smoke`: polls `/healthz` on `${vars.APP_URL}` for up to 5 minutes, fails the workflow if the new release doesn't come up.

If either fails, fix forward and merge again — Render keeps the prior release live until the new one passes its health check.

---

## Rollback

Render's UI is the fastest path:

1. Go to **Render Dashboard → mail-handler → Events**.
2. Find a previous successful deploy.
3. Click **Rollback to this deploy**.

Render redeploys the prior commit; the container's startup script runs `alembic upgrade head` again (a no-op if the schema is already current). Note: **rolling back the app does NOT roll back DB migrations.** If the failed release introduced a schema-incompatible migration, write a forward-only "fixing" migration instead.

For an audit trail of which images were live, the GHCR tag history matches each commit SHA — but Render won't pull them; rollback is via Render's UI by commit, not by image.

---

## Secret rotation

### Routine secrets (Google OAuth, DATABASE_URL, WEB_URL, CORS_ORIGINS)

In the Render dashboard: **Environment → edit value → save**. Render restarts the service automatically.

Verify with the **Logs** tab and:

```bash
curl -fsS "$APP_URL/healthz"
```

### `APP_ENCRYPTION_KEY` rotation (NOT routine)

The OAuth refresh tokens stored encrypted in the DB use this key. Rotating it without re-encrypting the column makes existing tokens unreadable — every user has to re-authorize.

Procedure (out of scope for this runbook; treat as a tracked migration):

1. Add a second env var (e.g. `APP_ENCRYPTION_KEY_NEW`) in Render.
2. Write a one-off migration that decrypts each row with the old key and re-encrypts with the new key.
3. Deploy — the migration runs at container startup before uvicorn binds.
4. Swap env vars: rename `APP_ENCRYPTION_KEY_NEW` to `APP_ENCRYPTION_KEY`, remove the old value.
5. Redeploy.

If you skip the re-encryption step, expect every user to be logged out and asked to re-authorize.

### `CRON_SHARED_SECRET` rotation

Both the Render env var AND the GitHub repo secret must be updated to the same new value, in either order. Until they match, the cron workflow's POST gets a 403 (which is harmless — the lazy-refresh path still works for live users).

---

## Adding a new secret

1. Add the key to `.env.example` with a placeholder value (no real secret).
2. Add it to `render.yaml` under `envVars` with `sync: false`.
3. Set the actual value in **Render → Environment**.
4. If the frontend needs it, also set the `NEXT_PUBLIC_*` variant in Vercel.
5. Update the table above.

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

1. **Render Free spins down after 15 minutes idle**, with a ~30–60 s cold start. The cron-poll workflow at `.github/workflows/cron-poll.yml` runs every 15 minutes, both keeping classifications fresh and warming the service. If 1-minute polling cadence is required, swap GH Actions cron for Render Cron Jobs (`$1/mo each`) or upgrade the web service to **Starter ($7/mo)** for always-on.
2. **GitHub Actions cron has 5–15 minute jitter**, so the effective cadence on free tier is closer to "a few times an hour" than "every 15 min on the dot."
3. **CodeQL's first run takes ~10 minutes**; subsequent runs are cached. The workflow is gated on the repo being public, so it auto-skips on private/free repos until the visibility flips.
4. **Release Drafter** creates the first draft only after the first PR merge to `main`.
5. **GHCR package visibility**: the first push creates `ghcr.io/jongos-lst/mail-handler` as private. Render does **not** pull from this image (it builds from source), so this is purely an audit trail and can stay private.
