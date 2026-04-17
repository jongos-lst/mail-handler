# Plan: Mail Handler Website (SaaS Dashboard + Landing)

## Summary
A personal-showcase SaaS wrapper around the existing Gmail → LLM → Sheets pipeline: public marketing landing page, Google-OAuth sign-in, and a logged-in dashboard where a user connects their Gmail + Sheet, picks an LLM provider, triggers runs, and browses classified emails. Next.js 15 (App Router) frontend + FastAPI backend reusing the existing `GmailClient` / `SheetsClient` / `ExtractionAgent`. Self-hosted first (single docker-compose), Vercel-compatible frontend with a separately deployed API.

## User Story
As a developer evaluating the Mail Handler tool,
I want to sign in with Google, connect my Gmail + Sheet, configure categories and LLM, trigger a run, and see classified emails in a clean dashboard,
So that I can try the automation without cloning the repo or editing `.env` files.

## Problem → Solution
**Current:** CLI tool requiring local Python install, `credentials.json`, `token.json`, `.env` editing, and a cron entry. No visibility into what was classified beyond raw sheet rows and log files.
**Desired:** Public website that explains the product, one-click Google sign-in, in-app onboarding (pick sheet, choose LLM), "Run now" button, and a dashboard that shows per-category counts, a filterable email table, run history, and live log tail.

## Metadata
- **Complexity:** XL — recommend executing as 4 sequential sub-phases (see **Implementation Phases** below) rather than a single pass
- **Source PRD:** N/A (free-form request)
- **PRD Phase:** N/A
- **Estimated Files:** ~60 (web/ ~45, api/ ~12, infra ~3)
- **Audience:** Personal showcase / portfolio — multi-user-capable but no billing, no analytics SaaS, no SLAs

---

## UX Design

### Visual Direction
- **Tone:** precision-engineering meets calm inbox. Think Linear × Raycast × Superhuman.
- **Palette:**
  - Background: `#0B0D10` (near-black) and `#F7F7F5` (warm paper) — dual light/dark
  - Primary: `#FF5C1A` (signal-orange) — used sparingly for CTAs and active states
  - Accents per category (pill tints): Job Alerts `#6366F1`, Job Applications `#10B981`, Subscriptions `#F59E0B`, E-Invoices `#EF4444`, Travel Bookings `#06B6D4`, Others `#71717A`
- **Typography:** `Geist Sans` for UI, `Geist Mono` for IDs/log tails, `Instrument Serif` for landing-page hero
- **Radius / spacing:** 8px base radius, 12px cards, 4/8/12/16/24 spacing scale
- **Motion:** 120ms ease-out on interactive elements; list rows fade-in on filter change; no marketing-page parallax

### Before
```
┌──────────────────────────────────────────────────────────┐
│ $ python main.py                                         │
│ 2026-04-17 09:00 - INFO - Classified "..." → Job Alerts  │
│ 2026-04-17 09:00 - INFO - Written to "Job Alerts" ...    │
│ ...                                                      │
│ (opens Google Sheet in separate tab to see results)      │
└──────────────────────────────────────────────────────────┘
```

### After
```
┌── mail-handler.app ───────────────────────────────────────┐
│  [Logo]                  [Docs] [GitHub]  [Sign in →]     │
│                                                           │
│   Turn your inbox into a spreadsheet.                     │
│   Automatic, private, yours.                              │
│                                                           │
│   [▶ Try with Google]      [See how it works ↓]           │
│                                                           │
│   ─── animated pipeline diagram (Gmail→LLM→Sheet) ───     │
│   ─── categories grid · pricing=free · FAQ · footer ───   │
└───────────────────────────────────────────────────────────┘

┌── app.mail-handler — Dashboard ───────────────────────────┐
│  ≡  Overview                                 [▶ Run now]  │
│                                                           │
│  Processed this week  ▍▍▍▍▍▋▋▋▋▋▋▋▍▍  138                 │
│  ┌─Job Alerts 42─┐ ┌─E-Invoices 31─┐ ┌─Others 40─┐ ...    │
│                                                           │
│  Latest classified                          [filter ▾]    │
│  ┌─────────────────────────────────────────────────────┐  │
│  │ ● 09:42  LinkedIn Jobs     [Job Alerts]   3 rows    │  │
│  │ ● 09:40  Netflix           [Subscriptions] 1 row    │  │
│  │ ● 09:38  Agoda promo       [Others]        —        │  │
│  └─────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────┘
```

### Interaction Changes
| Touchpoint | Before | After | Notes |
|---|---|---|---|
| Connect account | Edit `credentials.json` locally | Click "Sign in with Google" | OAuth adds gmail.modify + sheets scopes |
| Pick sheet | Paste ID into `.env` | Picker lists user's sheets via Drive API | Creates 6 tabs automatically if empty |
| Run pipeline | `python main.py` in terminal | "▶ Run now" button → live progress | Server-sent events stream classification updates |
| Pick LLM | Edit `LLM_PROVIDER` in `.env` | Settings page dropdown + API-key field | Stored encrypted per user |
| See results | Open Google Sheet tab | Dashboard table with filters + sheet-deep-link | Sheet remains source of truth |
| Schedule | `crontab -e` | Toggle "Run daily at 09:00" | Backend scheduler (APScheduler) |

---

## Implementation Phases (recommended split)

| Phase | Scope | Deliverable | Status |
|---|---|---|---|
| **P1 — Design + Landing** | Visual system, wireframes, marketing site only | Deployed landing page on Vercel | ✅ Implemented (2026-04-17) — see `.claude/PRPs/reports/mail-handler-website-phase1-report.md`. Vercel deploy pending user account. |
| **P2 — Backend SaaS shim** | FastAPI, DB, multi-tenant OAuth, wrap existing clients | API live, tested via curl/Thunder | ⏳ Pending — blocked on API host choice + OAuth client strategy |
| **P3 — Dashboard UI** | Auth, onboarding, overview, emails, settings, runs | Full app working against P2 | ⏳ Pending |
| **P4 — Polish + Deploy** | Rate limits, error states, docs, docker-compose + Vercel | Live on a subdomain | ⏳ Pending |

This file covers **P1–P4** in detail so a reader sees the whole picture; execution is expected phase-by-phase.

---

## Mandatory Reading

| Priority | File | Lines | Why |
|---|---|---|---|
| P0 | `main.py` | 1-160 | Core pipeline orchestration — API must re-expose these exact steps per user |
| P0 | `src/ai_agent.py` | 1-214 | Classification + extraction — reused as-is by the API layer |
| P0 | `src/gmail_client.py` | 1-96 | Gmail operations — already credential-parameterized, good for multi-tenant |
| P0 | `src/sheet_client.py` | all | Sheet writes — confirm signature before wrapping |
| P0 | `src/model.py` | 1-71 | Pydantic schemas — reused verbatim for API response types |
| P1 | `config.py` | 1-40 | Current OAuth flow — to be REPLACED with per-user token storage |
| P1 | `requirements.txt` | all | Existing Python deps — extend, don't duplicate |
| P2 | `README.md` | all | Source of marketing copy (categories table, flow diagram) |

## External Documentation

| Topic | Source | Key Takeaway |
|---|---|---|
| Next.js 15 App Router + Auth.js v5 | https://authjs.dev/getting-started/installation | Use `auth()` in server components, `GoogleProvider` with offline access + refresh tokens |
| Google OAuth refresh tokens | https://developers.google.com/identity/protocols/oauth2/web-server#offline | Request `access_type=offline` and `prompt=consent` on first sign-in to guarantee refresh token |
| Gmail API scopes | https://developers.google.com/gmail/api/auth/scopes | Need `gmail.modify` (already in `config.py:18-21`) |
| Sheets + Drive picker | https://developers.google.com/drive/picker/guides/overview | Drive Picker is easier than implementing our own list; or call `drive.files.list?q=mimeType='application/vnd.google-apps.spreadsheet'` |
| FastAPI background tasks | https://fastapi.tiangolo.com/tutorial/background-tasks/ | Use for fire-and-forget runs; upgrade to Celery/RQ only if needed |
| Server-Sent Events (SSE) for progress | https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse | `StreamingResponse` with `text/event-stream` — simpler than WebSockets for one-way progress |
| shadcn/ui | https://ui.shadcn.com/docs/installation/next | Copy-in components, not a dep; pairs with Tailwind v4 |
| Tailwind v4 | https://tailwindcss.com/docs/v4-beta | CSS-first config; `@theme` block replaces `tailwind.config.js` |
| APScheduler | https://apscheduler.readthedocs.io/ | In-process cron replacement for per-user scheduled runs |
| Vercel Python runtime limits | https://vercel.com/docs/functions/runtimes/python | Max 60s on Hobby; **long-running pipeline cannot live on Vercel** — API goes to a VPS / Fly.io / Render; Next.js front-end goes to Vercel |

GOTCHA: **Vercel's 10s/60s function timeout means the pipeline backend must NOT run on Vercel.** Architecture below reflects this: Next.js on Vercel, FastAPI on a container host (Fly.io / Railway / self-hosted docker-compose).

---

## Patterns to Mirror

### PYDANTIC_SCHEMA
```python
# SOURCE: src/model.py:16-24
class JobAlert(BaseModel):
    sender: Optional[str] = Field(default=None, description="Sender of the email")
    summary: Optional[str] = Field(default=None, description="A brief summary of the email content")
    company_name: Optional[str] = Field(default=None, description="Name of the hiring company")
    job_title: Optional[str] = Field(default=None, description="Title of the job position")
    ...
```
All API responses reuse these schemas; no duplication.

### GOOGLE_CREDENTIAL_INJECTION
```python
# SOURCE: src/gmail_client.py:10-11
class GmailClient:
    def __init__(self, credentials: Credentials):
        self.service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
```
Constructor already takes `Credentials` — build per-request with the logged-in user's token. No refactor needed.

### ORCHESTRATION_LOOP
```python
# SOURCE: main.py:71-120
def process_emails(emails, agent, sheets, gmail):
    for email in emails:
        try:
            category_name = agent.classify_email(...)
            ...
            if category_name == "Job Alerts":
                jobs = agent.extract_job_alerts(...)
                for job in jobs:
                    sheets.append_row(category["tab"], _to_row(job, date_received))
            else:
                parsed = agent.extract_data(..., schema=category["schema"])
                sheets.append_row(category["tab"], _to_row(parsed, date_received))
            gmail.mark_as_read(email["id"])
        except (RateLimitError, ...):
            break
        except Exception as e:
            logger.error(...)
```
Extract this into `api/services/pipeline.py` as `run_pipeline(user_id, run_id, progress_callback)` where the callback pushes SSE events.

### CATEGORY_REGISTRY
```python
# SOURCE: main.py:35-42
CATEGORY_REGISTRY: dict[str, CategoryEntry] = {
    "Job Alerts":       {"schema": JobAlert,       "tab": "Job Alerts"},
    ...
}
```
Frontend imports a parallel TS version generated from this — keep names and colors in one `shared/categories.json` to prevent drift.

### LLM_PROVIDER_FACTORY
```python
# SOURCE: src/ai_agent.py:56-71
def build_llm(provider: str, api_key: str | None = None, base_url: str | None = None):
    if provider == "gemini": ...
    elif provider == "openrouter": ...
    elif provider == "ollama": ...
```
API reads `provider` + `api_key` from the user's settings row, not env. Env stays as fallback for self-host.

### LOGGING
```python
# SOURCE: main.py:22-27
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("logs/app.log"), logging.StreamHandler()],
)
```
Keep format. Add a `run_id` context var so dashboard can tail one run cleanly. Switch `FileHandler` to per-run file: `logs/runs/{run_id}.log`.

---

## Target Architecture

```
┌─────────────────────┐       ┌──────────────────────┐       ┌────────────────┐
│  Next.js (Vercel)   │──────▶│  FastAPI (container) │──────▶│  Google APIs   │
│  App Router + SSR   │  JWT  │  existing src/*.py   │       │  Gmail, Sheets │
│  Auth.js v5         │       │  + APScheduler       │       │  Drive Picker  │
└─────────┬───────────┘       └──────────┬───────────┘       └────────────────┘
          │                              │
          │                              ▼
          │                    ┌──────────────────┐
          └───────────────────▶│ SQLite / Postgres │
                    read-only  │ users, runs,     │
                    (via API)  │ settings, tokens │
                               └──────────────────┘
```

Monorepo layout:
```
mail_handler/                       # existing root
├── main.py, src/, config.py        # UNCHANGED (keep CLI working)
├── api/                            # NEW — FastAPI
│   ├── main.py                     # app entry, CORS, router mount
│   ├── deps.py                     # get_current_user, get_db, get_creds
│   ├── db.py                       # SQLAlchemy + Alembic
│   ├── models.py                   # User, Run, Settings, OAuthToken
│   ├── routers/
│   │   ├── auth.py                 # OAuth callback (stores refresh token)
│   │   ├── runs.py                 # POST /runs, GET /runs, GET /runs/{id}/events (SSE)
│   │   ├── emails.py               # GET /emails?category=&from=&to=
│   │   ├── settings.py             # GET/PUT /settings (llm, sheet_id, schedule)
│   │   └── sheets.py               # GET /sheets/available (Drive list)
│   ├── services/
│   │   ├── pipeline.py             # run_pipeline(user_id, run_id) — extracted from main.py
│   │   ├── crypto.py               # encrypt/decrypt API keys w/ Fernet
│   │   └── scheduler.py            # APScheduler wiring
│   └── requirements.txt            # FastAPI, sqlalchemy, alembic, cryptography, apscheduler
├── web/                            # NEW — Next.js 15
│   ├── app/
│   │   ├── (marketing)/page.tsx    # landing
│   │   ├── (marketing)/docs/page.tsx
│   │   ├── (app)/layout.tsx        # dashboard shell (auth-gated)
│   │   ├── (app)/dashboard/page.tsx
│   │   ├── (app)/emails/page.tsx
│   │   ├── (app)/runs/page.tsx
│   │   ├── (app)/runs/[id]/page.tsx
│   │   ├── (app)/settings/page.tsx
│   │   ├── (app)/onboarding/page.tsx
│   │   └── api/auth/[...nextauth]/route.ts
│   ├── components/
│   │   ├── ui/                     # shadcn primitives
│   │   ├── category-pill.tsx
│   │   ├── email-table.tsx
│   │   ├── run-progress.tsx        # SSE consumer
│   │   ├── pipeline-diagram.tsx    # animated landing hero
│   │   └── sheet-picker.tsx
│   ├── lib/
│   │   ├── api.ts                  # fetch wrapper, forwards JWT
│   │   ├── categories.ts           # imports shared/categories.json
│   │   └── auth.ts                 # Auth.js config
│   ├── shared/categories.json      # single source-of-truth (symlink or codegen)
│   └── package.json
├── docker-compose.yml              # NEW — api + postgres + caddy
├── Dockerfile.api                  # NEW
└── .env.example                    # NEW — both web and api vars
```

---

## Files to Change

Representative highlights; full list is the tree above.

| File | Action | Justification |
|---|---|---|
| `api/main.py` | CREATE | FastAPI app entry |
| `api/services/pipeline.py` | CREATE | Extracted from `main.py:71-120`, parameterised by user |
| `api/routers/runs.py` | CREATE | `POST /runs` kicks off background job, SSE endpoint streams progress |
| `api/models.py` | CREATE | SQLAlchemy: `User`, `OAuthToken`, `UserSettings`, `Run`, `ClassifiedEmail` |
| `main.py` | UPDATE | Extract `process_emails` into `api/services/pipeline.py`, re-import here so CLI still works |
| `config.py` | UPDATE | Make env-based creds optional (fallback for CLI self-host) |
| `requirements.txt` | UPDATE | Add: `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `alembic`, `cryptography`, `apscheduler`, `python-jose` |
| `web/app/(marketing)/page.tsx` | CREATE | Landing page |
| `web/app/(app)/dashboard/page.tsx` | CREATE | Overview |
| `web/components/run-progress.tsx` | CREATE | SSE consumer rendering live classification events |
| `web/shared/categories.json` | CREATE | Single source of category names + UI colors |
| `docker-compose.yml` | CREATE | `api`, `postgres`, `caddy` (reverse proxy + TLS) |
| `README.md` | UPDATE | Add "Web app" section pointing to `web/` and `api/` |
| `.gitignore` | UPDATE | `web/.next`, `web/node_modules`, `api/*.db`, `logs/runs/` |

## NOT Building
- Billing / Stripe / plan tiers
- Team accounts, role-based permissions
- Custom user-defined categories (schemas stay hard-coded)
- Custom LLM prompt editor
- In-app sheet-data editor (Sheet remains source of truth; we deep-link)
- Mobile app / responsive below tablet (dashboard is desktop-first; landing is responsive)
- Email sending / notifications
- Analytics pixel / telemetry
- i18n (English only)
- Admin panel / user management UI (DB access directly)

---

## Step-by-Step Tasks

### Phase 1 — Design + Landing

#### Task 1.1: Lock the visual system
- **ACTION:** Produce a `design/tokens.md` capturing palette, type, spacing, radii, motion, category color map. Codegen: write `web/shared/design-tokens.json` and `web/app/globals.css` `@theme` block from it.
- **IMPLEMENT:** See **Visual Direction** above. Derive Tailwind v4 `@theme` tokens.
- **MIRROR:** No direct codebase pattern (new surface).
- **VALIDATE:** Open a single Storybook-free demo route `/_styleguide` rendering pills, buttons, inputs, table rows for every category.

#### Task 1.2: Wireframe five screens
- **ACTION:** Produce low-fi wireframes (ASCII in plan OR Figma link) for: landing, onboarding, dashboard overview, emails table, run detail.
- **IMPLEMENT:** Commit `design/wireframes.md` with ASCII blocks matching the **After** section style above, extended to every screen.
- **VALIDATE:** Review with user before coding any screen.

#### Task 1.3: Scaffold Next.js + Tailwind v4 + shadcn
- **ACTION:** `pnpm create next-app web --ts --app --tailwind --eslint --src-dir=false`. Install shadcn, add `button`, `card`, `input`, `select`, `table`, `badge`, `toast`.
- **IMPLEMENT:** Set up `app/globals.css` with `@theme` from Task 1.1. Configure fonts via `next/font/google` (Geist Sans, Geist Mono, Instrument Serif).
- **GOTCHA:** Tailwind v4 beta has breaking config syntax vs v3; follow v4 docs exactly.
- **VALIDATE:** `pnpm dev` shows a default page; `/_styleguide` renders all tokens correctly.

#### Task 1.4: Build landing page
- **ACTION:** Implement `app/(marketing)/page.tsx`.
- **IMPLEMENT:** Sections in order — hero (two CTAs), animated pipeline diagram (`components/pipeline-diagram.tsx` using Framer Motion), categories grid (6 cards driven by `shared/categories.json`), "how it works" (3 steps), FAQ (5 items derived from README), footer (links to GitHub + Docs).
- **MIRROR:** Categories grid reads the exact names from `CATEGORY_REGISTRY` (`main.py:35-42`) — no drift.
- **VALIDATE:** Lighthouse ≥95 on performance/a11y; every category name matches the README verbatim.

#### Task 1.5: Deploy landing to Vercel
- **ACTION:** Wire a new Vercel project pointed at `web/`.
- **VALIDATE:** Live URL loads, meta/OG image renders.

### Phase 2 — Backend SaaS Shim

#### Task 2.1: FastAPI scaffold + health route
- **ACTION:** Create `api/` tree. Add `api/main.py` with CORS (allow `web/`'s origin) and `GET /healthz`.
- **IMPORTS:** `from fastapi import FastAPI; from fastapi.middleware.cors import CORSMiddleware`
- **VALIDATE:** `uvicorn api.main:app --reload` serves `{"ok": true}` at `/healthz`.

#### Task 2.2: Data model + Alembic
- **ACTION:** Define SQLAlchemy models: `User(id, email, google_sub, created_at)`, `OAuthToken(user_id, access_token_enc, refresh_token_enc, expiry)`, `UserSettings(user_id, llm_provider, llm_api_key_enc, sheet_id, schedule_cron)`, `Run(id, user_id, status, mode, started_at, finished_at, total, written)`, `ClassifiedEmail(id, run_id, gmail_id, subject, sender, category, rows_written)`.
- **IMPLEMENT:** Alembic `alembic init api/migrations`; generate initial migration.
- **MIRROR:** Categories are **not** a DB entity — they stay in `shared/categories.json`.
- **GOTCHA:** SQLite for dev, Postgres in docker-compose. Use `DATABASE_URL` env var.

#### Task 2.3: OAuth callback + token storage
- **ACTION:** Auth.js v5 on the Next side calls backend `POST /auth/callback` with Google id_token + refresh_token. Backend validates id_token, upserts `User`, stores `OAuthToken` (encrypted with Fernet).
- **IMPLEMENT:** `api/services/crypto.py` wraps `cryptography.fernet.Fernet` with key from `APP_ENCRYPTION_KEY` env.
- **MIRROR:** Reuse `SCOPES` from `config.py:18-21`.
- **GOTCHA:** Google returns refresh_token **only on first consent**. Pass `access_type=offline&prompt=consent` on the sign-in URL.
- **VALIDATE:** After sign-in, `SELECT * FROM oauth_tokens` shows an encrypted refresh token.

#### Task 2.4: Per-user Credentials helper
- **ACTION:** `api/deps.py::get_user_credentials(user) -> Credentials` decrypts tokens, refreshes if expired, persists new access token.
- **MIRROR:** Structure mirrors `config.py::get_google_credentials` but per-user.
- **VALIDATE:** Unit test: expired access_token triggers refresh via fake clock.

#### Task 2.5: Extract pipeline into service
- **ACTION:** Move `process_emails` logic from `main.py:71-120` into `api/services/pipeline.py::run_pipeline(user_id, run_id, progress_cb)`.
- **IMPLEMENT:** Accept `progress_cb: Callable[[dict], None]` invoked on each classification/extraction. Write to DB: one `ClassifiedEmail` row per email; update `Run.total` / `Run.written`.
- **MIRROR:** Keep the `CATEGORY_REGISTRY` import from `main.py:35-42`.
- **GOTCHA:** Existing `time.sleep(10)` between classify/extract is an anti-rate-limit guard. Keep it but make it configurable (`PIPELINE_THROTTLE_S`, default 10).
- **VALIDATE:** `python main.py` still works end-to-end (CLI regression).

#### Task 2.6: Runs router + SSE
- **ACTION:** `POST /runs` schedules `run_pipeline` as a background task, returns `{run_id}`. `GET /runs/{id}/events` streams SSE; each classification emits `{type:"classified", email_id, category}` and each write emits `{type:"written", rows}`.
- **IMPLEMENT:** In-process `asyncio.Queue` keyed by `run_id`; `progress_cb` puts events on the queue; SSE endpoint consumes.
- **GOTCHA:** For self-host with one process this is fine; if multi-worker, move to Redis pub/sub. Note this in README.
- **VALIDATE:** `curl -N http://localhost:8000/runs/.../events` shows streaming events during a live run.

#### Task 2.7: Emails + settings + sheets routers
- **ACTION:** `GET /emails?category=&from=&to=` returns paginated `ClassifiedEmail` rows. `GET/PUT /settings` exposes `UserSettings`. `GET /sheets/available` calls Drive API for the user's spreadsheets. `POST /sheets/initialize` creates 6 tabs if missing.
- **MIRROR:** Sheet creation pattern must match the README's exact tab names.
- **VALIDATE:** Thunder/Postman collection covers all routes.

#### Task 2.8: Scheduler
- **ACTION:** `api/services/scheduler.py` runs APScheduler in FastAPI's lifespan. On startup, load all `UserSettings.schedule_cron`, schedule `run_pipeline`.
- **GOTCHA:** Don't double-schedule if uvicorn `--workers > 1`. Document single-worker requirement or add a `scheduler_leader.lock` row.
- **VALIDATE:** Set a user's schedule to `*/2 * * * *`, confirm a run row appears every two minutes.

### Phase 3 — Dashboard UI

#### Task 3.1: Auth.js v5 sign-in
- **ACTION:** `web/lib/auth.ts` Google provider with offline access. Middleware gates `(app)` routes.
- **IMPLEMENT:** After sign-in, POST id_token + refresh_token to backend `/auth/callback`; store backend-issued app JWT in the session.
- **VALIDATE:** Hitting `/dashboard` while logged out redirects to `/`. After sign-in, session holds app JWT.

#### Task 3.2: Onboarding flow
- **ACTION:** `(app)/onboarding/page.tsx` — 3 steps: 1) pick sheet (shadcn Combobox powered by `/sheets/available`), 2) initialize tabs button, 3) pick LLM provider + paste API key (client never logs the key).
- **VALIDATE:** After finishing, `/dashboard` loads and shows "No runs yet · ▶ Run now".

#### Task 3.3: Dashboard overview
- **ACTION:** `(app)/dashboard/page.tsx` — KPIs (processed this week, per category), recent runs list (5), live "Run now" button.
- **IMPLEMENT:** Fetch `/runs?limit=5` and `/emails?since=7d&group_by=category`.
- **VALIDATE:** After a real run, counts match `ClassifiedEmail` table.

#### Task 3.4: Emails table
- **ACTION:** `(app)/emails/page.tsx` — filterable, paginated table. Filters: category, date range, search. Row click opens a drawer showing extracted fields + deep-link to the Sheet row.
- **MIRROR:** Field display order mirrors `model.py` field order for each category.
- **VALIDATE:** 1000-row fixture renders without layout shift; filter changes don't refetch if SWR cache is warm.

#### Task 3.5: Run detail + live progress
- **ACTION:** `(app)/runs/[id]/page.tsx` — header (status, counts), live log tail, event timeline.
- **IMPLEMENT:** `components/run-progress.tsx` consumes SSE via `EventSource`; while `run.status === "running"`, events append to timeline; on completion the page refetches summary.
- **GOTCHA:** `EventSource` can't set custom headers in browsers — pass the JWT via signed query param or short-lived run-scoped token.
- **VALIDATE:** Trigger a run in one tab, watch it update in another tab in real time.

#### Task 3.6: Settings
- **ACTION:** `(app)/settings/page.tsx` — LLM provider + API key (masked input), change sheet, schedule toggle/cron.
- **VALIDATE:** Changing LLM provider and triggering a run actually uses the new provider (visible in logs).

### Phase 4 — Polish + Deploy

#### Task 4.1: Error + empty states
- **ACTION:** For every async surface (runs list, emails table, onboarding picker) implement: loading skeleton, empty state with CTA, error state with retry.
- **VALIDATE:** Kill the API; every page shows a friendly error, not a crash.

#### Task 4.2: Rate + size limits
- **ACTION:** Backend: limit `POST /runs` to 1 concurrent run per user; cap emails per run at 500. Frontend: disable "Run now" while a run is in-flight.
- **VALIDATE:** Two rapid clicks produce one run, not two.

#### Task 4.3: `docker-compose.yml` + Caddy
- **ACTION:** Services: `api` (Dockerfile.api), `postgres`, `caddy` (auto-TLS reverse proxy). Env vars driven by `.env`.
- **VALIDATE:** `docker compose up` on a clean VPS serves the API over HTTPS at a test domain.

#### Task 4.4: Vercel deploy for web/
- **ACTION:** Set `NEXT_PUBLIC_API_URL` env in Vercel. Add `vercel.json` rewrites if needed.
- **VALIDATE:** Production URL signs in, onboards, runs pipeline against the API host.

#### Task 4.5: Docs
- **ACTION:** Update README with a "Web App" section; add `docs/self-host.md` and `docs/architecture.md`.
- **VALIDATE:** A fresh reader can deploy by following README only.

---

## Testing Strategy

### Unit Tests (backend)
| Test | Input | Expected | Edge case |
|---|---|---|---|
| `pipeline.run_pipeline` writes exactly N rows for N job alerts | email with 3 jobs | 3 rows in Job Alerts tab, 1 `ClassifiedEmail`, 3 Sheet rows | Zero jobs → falls back to error path |
| `crypto.encrypt/decrypt` round-trip | random bytes | equal | Wrong key → `InvalidToken` raised |
| `get_user_credentials` refreshes expired | expired token | refresh called, new access token persisted | No refresh token → raises `NeedsReconsent` |
| Category extraction routes dispatch correctly | `category="Travel Bookings"` | `extract_data` called with `TravelBooking` schema | Unknown category → skipped with warning (match `main.py:86-88`) |

### Unit Tests (frontend)
| Test | Input | Expected | Edge case |
|---|---|---|---|
| `<CategoryPill>` renders correct color | `category="Subscriptions"` | `bg-[#F59E0B]` class present | Unknown category → gray fallback |
| `<RunProgress>` appends events | fake `EventSource` | timeline grows per event | SSE drops → reconnect within 5s |

### Integration Tests
- Playwright: sign-in (mocked Google) → onboarding → trigger run (fake LLM) → see row in dashboard. One happy-path e2e is enough for a showcase.

### Edge Cases Checklist
- [ ] User revokes Google access mid-run → backend catches `RefreshError`, marks run `failed`, dashboard shows reconnect CTA
- [ ] LLM quota exhausted → `RateLimitError` / `ResourceExhausted` aborts run (already handled at `main.py:114-116`) — surface as "Quota exhausted" in UI
- [ ] Sheet has missing tab → backend `POST /sheets/initialize` creates it; UI shows "Fixing sheet..." state
- [ ] Zero unread emails → dashboard shows "Nothing to process. ✓"
- [ ] Two browser tabs open → SSE streams in both without duplicating writes (events are read-only; writes happen server-side)
- [ ] CLI (`python main.py`) still works after the refactor → CI regression test

---

## Validation Commands

### Static analysis
```bash
# Backend
cd api && ruff check . && mypy .
# Frontend
cd web && pnpm typecheck && pnpm lint
```
EXPECT: Zero errors.

### Unit tests
```bash
cd api && pytest -q
cd web && pnpm test
```
EXPECT: All pass.

### CLI regression
```bash
python main.py --mode date-range --from-date 2026-04-01 --to-date 2026-04-02
```
EXPECT: Pipeline completes identically to pre-refactor behaviour.

### E2E
```bash
cd web && pnpm playwright test
```
EXPECT: Happy-path spec green.

### Browser smoke
```bash
docker compose up -d
open http://localhost:3000
```
EXPECT: Sign in, onboard, run, see rows — all within <3 minutes on a fresh inbox.

### Manual checklist
- [ ] Landing Lighthouse ≥95 performance/a11y
- [ ] Dashboard renders under 100ms TTI on local
- [ ] Color contrast ≥4.5:1 for all text
- [ ] Keyboard-only navigation works on landing + dashboard
- [ ] Sign-out revokes session and clears refresh token

---

## Acceptance Criteria
- [ ] Public landing page live, matches visual direction
- [ ] User can sign in with Google, onboard, trigger a run, and see results — all without touching the CLI
- [ ] Existing `python main.py` still works unchanged for self-host users
- [ ] Dashboard shows live run progress via SSE
- [ ] Deployed: `web/` on Vercel, `api/` on a container host (or docker-compose on a VPS)
- [ ] All validation commands pass

## Completion Checklist
- [ ] Follows discovered Pydantic + LangChain patterns (no duplicate schemas)
- [ ] Category names single-sourced in `shared/categories.json`
- [ ] Error handling mirrors `main.py:114-118` (RateLimit aborts, other exceptions log + continue)
- [ ] Logging format preserved with `run_id` context
- [ ] No hardcoded sheet ID in code paths reachable from the web app
- [ ] Refresh tokens + API keys encrypted at rest (Fernet)
- [ ] Docs updated; self-host instructions verified on a clean VM

---

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Google "unverified app" scary consent screen | High | Medium | Mark as personal project in docs; users provide their own OAuth client for self-host, OR submit for verification (~1 week) |
| Vercel 60s function timeout incompatible with pipeline | Certain | High | Architecture already splits: Next.js on Vercel, FastAPI on container host. Documented. |
| SSE through Cloudflare/Caddy buffering | Medium | Medium | Set `X-Accel-Buffering: no` and `Cache-Control: no-cache`; flush per event |
| Rate-limit bans during a run (LLM or Gmail) | Medium | Low | Existing `time.sleep(10)` + early-abort retained; surface as UI state |
| Refresh token missing (user's second sign-in doesn't return one) | Medium | High | Force `prompt=consent` on first bind; detect absence and instruct reconsent |
| APScheduler duplicates runs with >1 worker | Medium | Medium | Enforce single scheduler worker OR add DB advisory lock |
| Scope creep into "custom categories" | Medium | Medium | Explicitly listed in **NOT Building**; block PRs that add this |

## Notes
- The pipeline's existing `time.sleep(10)` between classify/extract (`main.py:89,107`) is deliberate throttling; keep it but make configurable.
- Job Alerts fan-out (one email → N rows) is load-bearing product behaviour — must be preserved and visualized in UI ("this email produced 3 rows").
- `model.py` field order drives dashboard column order — don't sort alphabetically.
- CLI mode (`python main.py`) must stay fully functional post-refactor; it's the fallback for power users and prevents regressions.
- For personal showcase scope: skip Stripe, skip teams, skip analytics, skip mobile app. Add these to a "Future Work" section in README rather than the plan.
