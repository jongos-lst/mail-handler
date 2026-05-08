# Mail Handler

[![CI](https://github.com/jongos-lst/mail-handler/actions/workflows/ci.yml/badge.svg)](https://github.com/jongos-lst/mail-handler/actions/workflows/ci.yml)
[![Deploy backend](https://github.com/jongos-lst/mail-handler/actions/workflows/deploy-backend.yml/badge.svg)](https://github.com/jongos-lst/mail-handler/actions/workflows/deploy-backend.yml)
[![CodeQL](https://github.com/jongos-lst/mail-handler/actions/workflows/codeql.yml/badge.svg)](https://github.com/jongos-lst/mail-handler/actions/workflows/codeql.yml)

Multi-tenant Gmail automation. An LLM classifies incoming mail into one of six categories, extracts structured fields per category, writes them to the user's Google Sheet, and surfaces everything in a Next.js dashboard. A scheduled poller keeps inboxes in sync; users can also draft replies inline.

> **Runbook:** [`.github/DEPLOYMENT.md`](.github/DEPLOYMENT.md) — secrets, branch protection, rollback. **Security:** [`SECURITY.md`](SECURITY.md).

---

## Features

- **Multi-tenant Google OAuth** — per-user Gmail + Sheets scopes, encrypted refresh tokens.
- **LLM classification + extraction** — pluggable provider (Gemini / OpenRouter / Groq / Ollama) via LangChain.
- **Six categories** with per-schema field extraction and per-tab Sheet writes.
- **Idempotent poller** — `ClassifiedEmail` dedupes; safe to re-run on the same mailbox.
- **Scheduled + on-demand runs** — 15-min cron on `/internal/poll` plus dashboard-triggered runs streamed via `run_broker`.
- **Inline reply drafting** — generate Gmail drafts from the dashboard.
- **Sanitized HTML rendering** — bleach-scrubbed email bodies, image proxy.

---

## Tech Stack

### Backend (`api/`, `src/`)
| Concern | Tool | Version | Purpose |
|---|---|---|---|
| Language | Python | 3.11 | Runtime |
| Web framework | FastAPI | ≥0.115 | ASGI app, routers, OpenAPI |
| ASGI server | Uvicorn | ≥0.34 | Production server (`--workers 1 --proxy-headers`) |
| ORM | SQLAlchemy | ≥2.0 | Models in `api/db/models.py` |
| Migrations | Alembic | ≥1.14 | `alembic upgrade head` runs at container start |
| Postgres driver | psycopg | ≥3.2 (binary) | Pooled Neon/Supabase connection |
| LLM toolkit | LangChain | ≥1.0 | `with_structured_output` / function calling |
| LLM providers | `langchain-google-genai`, `langchain-openai`, `langchain-ollama`, `langchain-groq`, `google-genai`, `openai` | ≥1.0 | See [LLM Providers](#llm-providers) |
| Schemas | Pydantic | ≥2.10 | Per-category extraction models in `src/model.py` |
| Crypto | cryptography (Fernet) | ≥44.0 | Encrypts OAuth refresh tokens at rest |
| HTML sanitizer | bleach[css] | ≥6.2 | Strips email body before render |
| Google APIs | google-api-python-client, google-auth, google-auth-oauthlib | ≥2.180 / ≥2.40 / ≥1.2 | Gmail + Sheets clients |
| HTTP | httpx | ≥0.27 | Outbound calls (image proxy, providers) |
| Multipart | python-multipart | ≥0.0.20 | FastAPI form parsing |
| Config | python-dotenv | ≥1.0 | `.env` loader (`api/.env` → repo root) |

### Frontend (`web/`)
| Concern | Tool | Version | Purpose |
|---|---|---|---|
| Framework | Next.js | 16.2.4 | App Router, server components |
| UI runtime | React | 19.2.4 | — |
| Language | TypeScript | ^5 | Strict mode |
| Styling | Tailwind CSS | ^4 | Utility-first, with `@tailwindcss/postcss` |
| Animation | framer-motion | ^12.38 | Page + component motion |
| Icons | lucide-react | ^1.8 | — |
| Class merging | clsx, tailwind-merge | ^2.1 / ^3.5 | `cn()` helper |
| Linting | ESLint, `eslint-config-next` | ^9 / 16.2.4 | `npm run lint` |

### Infrastructure
| Layer | Service | Notes |
|---|---|---|
| Backend host | Render (Docker, Singapore) | Free plan; spins down after 15 min idle |
| Frontend host | Vercel | GitHub integration; preview deploys on PRs |
| Database | Postgres | Neon / Supabase / local — set via `DATABASE_URL` |
| Container | Docker | Multi-stage `python:3.11.10-slim`, non-root `app` user |
| CI/CD | GitHub Actions | See [Testing & CI](#testing--ci) |
| Secret scanning | gitleaks | `.gitleaks.toml` config |
| Security scanning | CodeQL | `codeql.yml` workflow |

### External APIs
| API | Scope | Used for |
|---|---|---|
| Gmail API | `gmail.modify` | Read unread mail, mark as read, create drafts |
| Google Sheets API | `spreadsheets` | Append rows to per-category tabs |
| Google OAuth 2.0 | `openid`, `email`, `profile` | User identity + token issuance |
| LLM provider (one of) | API key | Classification + extraction |

---

## Pipeline

```
Gmail (unread or date-range)
        │
        ▼
  LLM Classification        ← chooses one of 6 categories
        │
        ▼
  LLM Extraction            ← function-calling / JSON-mode per schema
        │
        ▼
  Google Sheets             ← appends row(s) to the matching tab
        │
        ▼
  Mark as Read + persist    ← idempotent; ClassifiedEmail dedupes future runs
```

The poller runs on a schedule (`/internal/poll`, cron-pinged every 15 min) and on-demand via the dashboard.

## Categories

| Category | Sheet Tab | Extracted Fields |
|---|---|---|
| Job Alerts | Job Alerts | company, title, location, salary, link |
| Job Applications | Job Applications | company, role, status, next steps, date applied |
| Subscriptions | Subscriptions | service, amount, frequency, next billing date |
| E-Invoices | E-Invoices | vendor, invoice #, total, date, tax |
| Travel Bookings | Travel Bookings | type, provider, confirmation #, dates, cost |
| Others | Others | subject, summary, body |

All rows include **sender**, **summary**, **important_links**, and a header-derived **date_received**. Job-alert digests are fanned out — one row per position.

## LLM Providers

| Provider | `LLM_PROVIDER` | Mode | Required env |
|---|---|---|---|
| Google Gemini | `gemini` | Function calling (`with_structured_output`) | `GOOGLE_AI_API_KEY` |
| OpenRouter | `openrouter` | Function calling | `OPENROUTER_API_KEY` |
| Groq | `groq` | Function calling | `GROQ_API_KEY`, `GROQ_MODEL` |
| Ollama (cloud or local) | `ollama` | JSON-mode fallback | `OLLAMA_BASE_URL`, `OLLAMA_API_KEY`, `OLLAMA_MODEL` |

---

## Project Layout

```
mail_handler/
├── api/                       FastAPI service (Render, multi-tenant)
│   ├── main.py                ASGI app + CORS + router wiring
│   ├── config.py              Settings (env-driven)
│   ├── deps.py                Auth/session dependencies
│   ├── routers/               auth · emails · runs · drafts · settings · sheets · proxy · internal
│   ├── services/              oauth · pipeline · scheduler · run_broker · drafts · image_proxy · crypto · sanitize · auth_token
│   ├── alembic/               DB migrations (run at container start)
│   ├── db/                    SQLAlchemy models (User, OAuthToken, ClassifiedEmail, Run, …)
│   └── requirements.txt
├── src/                       Pipeline core (also used by the CLI)
│   ├── ai_agent.py            Multi-provider classification + extraction
│   ├── gmail_client.py        Gmail API wrapper
│   ├── sheet_client.py        Google Sheets API wrapper
│   └── model.py               Pydantic schemas per category
├── web/                       Next.js 16 dashboard (Vercel)
│   ├── app/                   auth · dashboard/{emails,drafts,runs,settings,onboarding} · privacy · terms
│   ├── components/, lib/, shared/
│   └── package.json
├── tests/                     pytest suite
├── .github/workflows/         ci · codeql · cron-poll · deploy-backend · release-drafter
├── Dockerfile.api             Multi-stage; CMD chains `alembic upgrade head` → uvicorn
├── render.yaml                Render Blueprint
└── alembic.ini
```

**Auth.** Google OAuth (Gmail + Sheets scopes) → encrypted refresh tokens (`APP_ENCRYPTION_KEY`) → JWT session in `localStorage`, sent as `Authorization: Bearer …`.

**Cross-site cookies.** Frontend (Vercel) and backend (Render) live on different domains; cookies use `SameSite=None; Secure`.

---

## Configuration

All env vars are loaded from `api/.env` (then repo-root `.env`). In production, set them in the Render dashboard — `render.yaml` declares the names with `sync: false` so secrets never touch the repo. Reference: [`api/.env.example`](api/.env.example).

| Variable | Required | Purpose |
|---|---|---|
| `APP_ENV` | yes | `dev` / `prod` |
| `APP_DEBUG` | no | `true`/`false` (default `false`) |
| `CORS_ORIGINS` | yes | Comma-separated allowlist (e.g. `http://localhost:3000,https://mail-handler.vercel.app`) |
| `WEB_URL` | yes | Frontend origin used for OAuth post-auth redirects |
| `DATABASE_URL` | yes | `postgresql+psycopg://user:pass@host/db?sslmode=require` |
| `APP_ENCRYPTION_KEY` | yes | Fernet key — encrypts OAuth refresh tokens. Generate: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `CRON_SHARED_SECRET` | yes (prod) | Guards `/internal/poll`; sent as `x-cron-secret` header by the GH Actions cron |
| `GOOGLE_CLIENT_ID` | yes | OAuth client (Gmail + Sheets scopes) |
| `GOOGLE_CLIENT_SECRET` | yes | — |
| `GOOGLE_REDIRECT_URI` | yes | e.g. `http://localhost:8000/auth/callback` |
| `LLM_PROVIDER` | yes | `gemini` / `openrouter` / `groq` / `ollama` |
| `GOOGLE_AI_API_KEY` | if `gemini` | Gemini API key |
| `OPENROUTER_API_KEY` | if `openrouter` | — |
| `GROQ_API_KEY`, `GROQ_MODEL` | if `groq` | Default model `llama-3.3-70b-versatile` |
| `OLLAMA_BASE_URL`, `OLLAMA_API_KEY`, `OLLAMA_MODEL` | if `ollama` | Default `https://ollama.com`, model `minimax-m2.7:cloud` |
| `PIPELINE_THROTTLE_S` | no | Per-message delay in the pipeline loop (default `10`) |

---

## Local Development

**Prerequisites:** Python 3.11+, Node 20+, Postgres (Neon/Supabase/local), a Google Cloud project with Gmail + Sheets APIs enabled, and one LLM provider key ([Gemini](https://aistudio.google.com/) · [OpenRouter](https://openrouter.ai/) · [Groq](https://groq.com/) · [Ollama](https://ollama.ai/)).

```bash
# Backend
cd api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r ../requirements-dev.txt
cp .env.example .env                # fill in DB, OAuth, LLM, encryption key
alembic upgrade head
uvicorn api.main:app --reload --port 8000
```

```bash
# Frontend
cd web
npm install
npm run dev                         # http://localhost:3000
# NEXT_PUBLIC_API_URL → http://localhost:8000
```

```bash
# Tests + lint
pytest tests/                                    # backend unit tests
ruff check api src tests                         # backend lint
cd web && npm run lint && npm run typecheck      # frontend
```

API docs live at `http://localhost:8000/docs` when the backend is running.

---

## Testing & CI

| Workflow | Trigger | Purpose |
|---|---|---|
| [`ci.yml`](.github/workflows/ci.yml) | push / PR | ruff lint + pytest |
| [`codeql.yml`](.github/workflows/codeql.yml) | push / schedule | Static security analysis |
| [`cron-poll.yml`](.github/workflows/cron-poll.yml) | every 15 min | Pings `/internal/poll` with `CRON_SHARED_SECRET`; also wakes the free-tier service |
| [`deploy-backend.yml`](.github/workflows/deploy-backend.yml) | post-deploy | Hits `/healthz` to smoke-check Render rollout |
| [`release-drafter.yml`](.github/workflows/release-drafter.yml) | push to `main` | Auto-drafts release notes |

---

## Deployment

- **Backend** → Render (Docker, Singapore region, free plan). `autoDeploy: true` on push to `main`. The Dockerfile `CMD` runs `alembic upgrade head` before uvicorn, so a failed migration exits non-zero and Render keeps the prior release live. The 15-min cron pings `/internal/poll` to both run the safety-net poll and wake the dyno.
- **Frontend** → Vercel via GitHub integration; preview deploys on PRs.
- **Smoke check** → `deploy-backend.yml` hits `/healthz` after each rollout.

Full secrets list, rotation, and rollback steps: [`.github/DEPLOYMENT.md`](.github/DEPLOYMENT.md).

---

## Security & Privacy

- OAuth refresh tokens are encrypted at rest with Fernet (`APP_ENCRYPTION_KEY`); they are never logged.
- Session is a short-lived JWT in `localStorage`, sent as `Authorization: Bearer …`. Cross-site cookies are `SameSite=None; Secure`.
- `/internal/poll` is gated by `CRON_SHARED_SECRET` (header `x-cron-secret`); mismatches return 403.
- Email HTML is sanitized via `bleach[css]` before render; remote images are loaded through an in-process proxy.
- Pre-commit secret scanning via gitleaks (`.gitleaks.toml`); CodeQL runs on push.
- Vulnerability reporting: [`SECURITY.md`](SECURITY.md).

---

## License

[MIT](LICENSE).
