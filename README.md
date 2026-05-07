# Mail Handler

[![CI](https://github.com/jongos-lst/mail-handler/actions/workflows/ci.yml/badge.svg)](https://github.com/jongos-lst/mail-handler/actions/workflows/ci.yml)
[![Deploy backend](https://github.com/jongos-lst/mail-handler/actions/workflows/deploy-backend.yml/badge.svg)](https://github.com/jongos-lst/mail-handler/actions/workflows/deploy-backend.yml)
[![CodeQL](https://github.com/jongos-lst/mail-handler/actions/workflows/codeql.yml/badge.svg)](https://github.com/jongos-lst/mail-handler/actions/workflows/codeql.yml)

An automated email processing pipeline that fetches Gmail messages, classifies them using an LLM, extracts structured data, and writes the results to a Google Sheet.

See [`.github/DEPLOYMENT.md`](.github/DEPLOYMENT.md) for the deployment runbook, secret rotation, and rollback steps.

## How It Works

```
Gmail (unread or date-range)
        │
        ▼
  LLM Classification        ← decides category per email
        │
        ▼
  LLM Extraction            ← extracts structured fields (function calling or JSON)
        │
        ▼
  Google Sheets             ← appends row(s) to the matching tab
        │
        ▼
  Mark as Read              ← prevents reprocessing
```

## Categories

| Category | Sheet Tab | Extracted Fields |
|---|---|---|
| Job Alerts | Job Alerts | company, job title, location, salary, application link |
| Job Applications | Job Applications | company, role, status, next steps, date applied |
| Subscriptions | Subscriptions | service, amount, frequency, next billing date |
| E-Invoices | E-Invoices | vendor, invoice #, total, date, tax |
| Travel Bookings | Travel Bookings | type, provider, confirmation #, dates, cost |
| Others | Others | subject, summary, body |

All categories also include **sender**, **summary**, and **important_links**. The **date_received** column is injected from the email header (not LLM-generated). Job Alert emails with multiple positions are fanned out to one row per job.

## LLM Providers

| Provider | Config Value | Notes |
|---|---|---|
| Google Gemini | `gemini` | Uses function calling via `with_structured_output` |
| OpenRouter | `openrouter` | Uses function calling via `with_structured_output` |
| Ollama (local) | `ollama` | Uses JSON mode fallback (manual prompt + parsing) |

Set `LLM_PROVIDER` in `.env` to switch providers.

## Project Structure

```
mail_handler/
├── api/                  # FastAPI backend (deployed to Render)
│   ├── main.py           # ASGI entrypoint
│   ├── routers/          # auth, emails, runs, drafts, settings, sheets, proxy
│   ├── services/         # OAuth, pipeline, scheduler, image proxy, sanitize
│   ├── alembic/          # DB migrations
│   └── db/               # SQLAlchemy models
├── src/
│   ├── ai_agent.py       # LLM classification + extraction (multi-provider)
│   ├── gmail_client.py   # Gmail API client
│   ├── sheet_client.py   # Google Sheets API client
│   └── model.py          # Pydantic schemas for each category
├── web/                  # Next.js frontend (deployed to Vercel)
├── tests/                # pytest suite
├── Dockerfile.api        # Multi-stage image used by Render
└── render.yaml           # Render Blueprint (migrations run via Dockerfile CMD on Render Free)
```

## Local Development

### Prerequisites

- Python 3.11+, Node 20+
- A [Google Cloud project](https://console.cloud.google.com/) with **Gmail API** + **Google Sheets API** enabled
- A Postgres database (Neon, Supabase, or local)
- An LLM provider: [Gemini](https://aistudio.google.com/), [OpenRouter](https://openrouter.ai/), [Groq](https://groq.com/), or local [Ollama](https://ollama.ai/)

### Backend

```bash
cd api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r ../requirements-dev.txt
cp .env.example .env   # then fill in the values
alembic upgrade head
uvicorn api.main:app --reload --port 8000
```

### Frontend

```bash
cd web
npm install
npm run dev     # http://localhost:3000
```

`NEXT_PUBLIC_API_URL` should point at `http://localhost:8000` for local dev.

### Tests

```bash
pytest tests/                                    # backend
cd web && npm run lint && npm run typecheck      # frontend
```

## Deployment

The backend deploys automatically to Render on every push to `main` (configured by `render.yaml`); a smoke-check job in `.github/workflows/deploy-backend.yml` verifies the rollout. The frontend deploys via Vercel's GitHub integration.

See [`.github/DEPLOYMENT.md`](.github/DEPLOYMENT.md) for the full runbook — secrets, branch protection, and rollback procedure.
