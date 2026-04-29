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
├── main.py               # Pipeline entrypoint + orchestration
├── config.py             # Env vars + Google OAuth credentials
├── run_agent.sh          # Shell wrapper for cron
├── src/
│   ├── ai_agent.py       # LLM classification + extraction (multi-provider)
│   ├── gmail_client.py   # Gmail API client
│   ├── sheet_client.py   # Google Sheets API client
│   └── model.py          # Pydantic schemas for each category
├── logs/
│   ├── app.log           # Per-email classification + extraction logs
│   └── cron.log          # Cron execution logs
├── credentials.json      # Google OAuth2 app credentials (not committed)
└── token.json            # OAuth2 user token (not committed)
```

## Setup

### 1. Prerequisites

- Python 3.11+
- A [Google Cloud project](https://console.cloud.google.com/) with **Gmail API** and **Google Sheets API** enabled
- An LLM provider: [Gemini API key](https://aistudio.google.com/), [OpenRouter API key](https://openrouter.ai/), or a local [Ollama](https://ollama.ai/) instance

### 2. Google OAuth Credentials

1. In Google Cloud Console → APIs & Services → Credentials, create an **OAuth 2.0 Client ID** (Desktop app)
2. Download the JSON and save it as `credentials.json` in the project root
3. On first run, a browser window will open for consent — this generates `token.json`

### 3. Google Sheet

Create a new Google Sheet with **6 tabs** named exactly:

`Job Alerts`, `Job Applications`, `Subscriptions`, `E-Invoices`, `Travel Bookings`, `Others`

Copy the Sheet ID from the URL: `https://docs.google.com/spreadsheets/d/<SHEET_ID>/edit`

### 4. Install Dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 5. Configure Environment

```bash
cp .env_example .env
```

Edit `.env`:

```env
GOOGLE_SHEET_ID=your_sheet_id
LLM_PROVIDER=gemini              # or 'openrouter' or 'ollama'
GOOGLE_AI_API_KEY=your_key       # for gemini
OPENROUTER_API_KEY=your_key      # for openrouter
OLLAMA_BASE_URL=http://localhost:11434  # for ollama
```

## Running

### Process All Unread Emails (default)

```bash
python main.py
```

### Process Emails by Date Range

```bash
# Single day
python main.py --mode date-range --from-date 2024-01-15

# Date range (inclusive)
python main.py --mode date-range --from-date 2024-01-01 --to-date 2024-01-31
```

### Cron Schedule

```bash
# Run daily at 11pm (UTC+8) — add with: crontab -e
0 15 * * * /path/to/mail_handler/run_agent.sh
```

`run_agent.sh` defaults to processing today's emails (UTC+8) when run without arguments.

## Logs

| File | Contents |
|---|---|
| `logs/app.log` | Per-email classification, extraction results, errors |
| `logs/cron.log` | Cron timestamps and full pipeline stdout/stderr |
