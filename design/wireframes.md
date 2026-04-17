# Mail Handler — Wireframes

Low-fi ASCII wireframes for all primary screens. These are implementation contracts — the rendered UI should read as a faithful translation of these layouts.

Breakpoints: desktop `≥ 1024px` (primary target for dashboard), tablet `≥ 768px`, mobile `< 768px` (landing responsive, dashboard graceful degrade only).

---

## 1. Landing — `/`

Desktop (≥1024px):

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ [✉ mail-handler]                             Docs   GitHub   [Sign in →]     │  ← nav · 64px · sticky
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│                                                                              │
│                   Turn your inbox into                                       │
│                   a spreadsheet.                                             │  ← hero · Instrument Serif
│                                                                              │    72/76 · -0.02em
│                   Automatic. Private. Yours.                                 │  ← sub · Geist Sans 20/28
│                                                                              │    fg-muted
│                   [ ▶ Try with Google ]   [ See how it works ↓ ]             │  ← primary + secondary
│                                                                              │
│                                                                              │
│              ┌──────────────────────────────────────────────┐                │
│              │      Gmail  →  LLM  →  Sheet                 │                │  ← animated pipeline
│              │   (inbox)   (classify)  (append row)         │                │    diagram · loops
│              │      ●────────●───────────●                  │                │    every 4s
│              └──────────────────────────────────────────────┘                │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  CATEGORIES                                                                  │  ← caption
│                                                                              │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐                                │
│  │ Job Alerts │ │ Job Appl.. │ │ Subscript. │     6 cards · 3-col grid       │
│  │ ●          │ │ ●          │ │ ●          │     each: colored dot,         │
│  │ company,   │ │ company,   │ │ service,   │     title, field list          │
│  │ title,     │ │ role,      │ │ amount,    │                                │
│  │ location…  │ │ status…    │ │ billing…   │                                │
│  └────────────┘ └────────────┘ └────────────┘                                │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐                                │
│  │ E-Invoices │ │ Travel Bk. │ │ Others     │                                │
│  │ …          │ │ …          │ │ …          │                                │
│  └────────────┘ └────────────┘ └────────────┘                                │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  HOW IT WORKS                                                                │
│                                                                              │
│   01. Connect                  02. Pick a sheet              03. Run         │
│   Google sign-in, once.        We create the 6 tabs.         Once or cron.   │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  FAQ                                                                         │
│  ▸ Does it store my emails?                                                  │  ← accordion · 5 items
│  ▸ Which LLM runs?                                                           │
│  ▸ Can I self-host?                                                          │
│  ▸ What permissions does it need?                                            │
│  ▸ Is it free?                                                               │
├──────────────────────────────────────────────────────────────────────────────┤
│  ✉ mail-handler          Docs   GitHub   Privacy           Built by jongos   │  ← footer
└──────────────────────────────────────────────────────────────────────────────┘
```

Mobile (<768px):

```
┌──────────────────────┐
│ ✉ mail   [Sign in]   │
├──────────────────────┤
│                      │
│  Turn your           │
│  inbox into a        │
│  spreadsheet.        │
│                      │
│  Automatic.          │
│  Private. Yours.     │
│                      │
│  [▶ Try with Google] │
│  [See how ↓]         │
│                      │
│  ┌────────────────┐  │
│  │ Gmail → LLM →  │  │
│  │ Sheet          │  │
│  └────────────────┘  │
├──────────────────────┤
│  CATEGORIES          │
│  (1-col stack)       │
│  ...                 │
└──────────────────────┘
```

Copy commitments:
- Hero H1: **"Turn your inbox into a spreadsheet."**
- Sub: **"Automatic. Private. Yours."**
- Primary CTA: **"Try with Google"**
- Secondary CTA: **"See how it works"**
- No marketing superlatives ("best", "fastest"). No exclamations.

---

## 2. Onboarding — `/onboarding`

Three-step flow, one step at a time. Progress bar across the top.

### Step 1: Pick sheet

```
┌──────────────────────────────────────────────────────────────┐
│  Setup                                                ● ○ ○  │  ← 3-dot progress
├──────────────────────────────────────────────────────────────┤
│                                                              │
│   Which spreadsheet should we use?                           │  ← H2
│   We'll create 6 tabs inside it. Your data stays yours.      │  ← sub · fg-muted
│                                                              │
│   ┌──────────────────────────────────────────────────────┐   │
│   │  Search your sheets…                            [▾]  │   │  ← combobox
│   └──────────────────────────────────────────────────────┘   │
│   ├ 📄 Inbox OS                                 · yesterday  │
│   ├ 📄 Personal Budget                          · 3 weeks    │
│   ├ 📄 2026 Plan                                · last month │
│                                                              │
│   or  [+ Create a new sheet]                                 │  ← link-style
│                                                              │
│                                   [Back]    [Continue →]     │
└──────────────────────────────────────────────────────────────┘
```

### Step 2: Initialize tabs

```
┌──────────────────────────────────────────────────────────────┐
│  Setup                                                ● ● ○  │
├──────────────────────────────────────────────────────────────┤
│   Prepare the sheet                                          │
│   We need these 6 tabs. Missing ones will be created.        │
│                                                              │
│     Job Alerts         [ already exists ]                    │
│     Job Applications   [ will be created ]                   │
│     Subscriptions      [ already exists ]                    │
│     E-Invoices         [ will be created ]                   │
│     Travel Bookings    [ will be created ]                   │
│     Others             [ already exists ]                    │
│                                                              │
│                                   [Back]   [Prepare sheet]   │
└──────────────────────────────────────────────────────────────┘
```

### Step 3: Pick LLM

```
┌──────────────────────────────────────────────────────────────┐
│  Setup                                                ● ● ●  │
├──────────────────────────────────────────────────────────────┤
│   Choose your LLM                                            │
│   You provide the key. We don't store emails, just results.  │
│                                                              │
│   Provider                                                   │
│   ( ) Gemini        (•) OpenRouter      ( ) Ollama (local)   │
│                                                              │
│   API key                                                    │
│   ┌──────────────────────────────────────────────────────┐   │
│   │ sk-or-v1-••••••••••••••••••••••••••              👁 │   │  ← masked
│   └──────────────────────────────────────────────────────┘   │
│                                                              │
│   [ ] Test connection on save                                │
│                                                              │
│                                   [Back]     [Finish setup]  │
└──────────────────────────────────────────────────────────────┘
```

---

## 3. Dashboard — `/dashboard`

```
┌────────┬─────────────────────────────────────────────────────────────────────┐
│        │  Overview                                             [▶ Run now]   │
│ ✉ mh   │                                                                     │
│        │  ┌────────────────────────────────────────────────────────────┐     │
│ ──┐    │  │   Processed this week            138 emails   · +24 vs. last│     │
│  • │   │  │                                                             │    │
│Over   │  │   ▎▎▎▎▎▍▎▎▎▎▋▋▍▎▎▎▎▋▍▎▎  sparkline                           │    │
│view   │  └────────────────────────────────────────────────────────────┘     │
│       │                                                                     │
│  ∙    │  ┌─────────────┬─────────────┬─────────────┬─────────────┐           │
│Emails │  │ Job Alerts  │ Job Appl.   │ Subscript.  │ E-Invoices  │           │
│       │  │ ●  42       │ ●  18       │ ●  12       │ ●  31       │           │  ← 6 KPI cards
│  ∙    │  │ +4 today    │ —           │ -2 vs wk    │ +9 today    │           │    2-row, 3-col grid
│Runs   │  └─────────────┴─────────────┴─────────────┴─────────────┘           │
│       │  ┌─────────────┬─────────────┐                                       │
│  ∙    │  │ Travel Bk.  │ Others      │                                       │
│Settings  │ ●  5        │ ●  30       │                                       │
│       │  │ —           │ +6 today    │                                       │
│       │  └─────────────┴─────────────┘                                       │
│       │                                                                      │
│       │  Recent classified                                   [View all →]    │
│       │  ┌──────────────────────────────────────────────────────────────┐    │
│       │  │ ● 09:42  LinkedIn Jobs          Job Alerts      3 rows  →    │    │
│       │  │ ● 09:40  Netflix                Subscriptions   1 row   →    │    │
│       │  │ ● 09:38  Agoda promo            Others          —       →    │    │
│       │  │ ● 09:36  Amazon order           E-Invoices      1 row   →    │    │
│       │  │ ● 09:34  Booking.com            Travel          1 row   →    │    │
│       │  └──────────────────────────────────────────────────────────────┘    │
│       │                                                                      │
│       │  Recent runs                                          [View all →]   │
│       │  ┌──────────────────────────────────────────────────────────────┐    │
│       │  │ 09:30   ✓ completed    12 emails    45s        →             │    │
│       │  │ yest.   ✓ completed    28 emails    2m 11s     →             │    │
│       │  │ 2d      ⚠ quota hit    7 / 24       1m 08s     →             │    │
│       │  └──────────────────────────────────────────────────────────────┘    │
│       │                                                                      │
├───────┤                                                                      │
│ jongos│                                                                      │  ← user chip · bottom
│ ✉     │                                                                      │
└───────┴──────────────────────────────────────────────────────────────────────┘
  72px                                                                     max-width 1200px
```

Empty states:
- No runs yet → center "Nothing to process. Run your first pipeline." + `[▶ Run now]`
- Quota hit recently → amber banner "LLM quota hit on the last run. 7 of 24 emails processed." + `[Retry remaining]`

---

## 4. Emails — `/emails`

```
┌────────┬─────────────────────────────────────────────────────────────────────┐
│   nav  │  Emails                                                              │
│        │                                                                     │
│        │  ┌──────────┐ ┌──────────────────┐ ┌──────────────┐ ┌───────────┐   │
│        │  │ Category▾│ │ Search sender/… │ │ Last 30 days▾│ │ Reset     │   │  ← filter bar
│        │  └──────────┘ └──────────────────┘ └──────────────┘ └───────────┘   │
│        │                                                                     │
│        │  ┌────────────────────────────────────────────────────────────────┐ │
│        │  │  Date    Sender              Subject           Category   Rows│ │
│        │  ├────────────────────────────────────────────────────────────────┤ │
│        │  │  04-17  LinkedIn Jobs      Jobs for you…     [Job Alerts]  3 │ │
│        │  │  04-17  Netflix            Renewal notice    [Subscriptions]1│ │
│        │  │  04-16  Agoda              Promo             [Others]      —│ │
│        │  │  04-16  Amazon.com         Your order A12    [E-Invoices]  1│ │
│        │  │  04-16  Booking.com        Reservation #88   [Travel Book.]1│ │
│        │  │  ...                                                          │ │
│        │  └────────────────────────────────────────────────────────────────┘ │
│        │                                                  ‹ 1 2 3 … 12 ›    │
│        │                                                                     │
└────────┴─────────────────────────────────────────────────────────────────────┘
```

Row click opens side drawer:

```
                                         ┌─────────────────────────────────┐
                                         │ ●  Job Alerts            [ ✕ ]  │
                                         │                                 │
                                         │ From     LinkedIn Jobs          │
                                         │ Subject  Jobs you might like…   │
                                         │ Received 04-17 09:42            │
                                         │                                 │
                                         │ ──────────                      │
                                         │                                 │
                                         │ 3 extracted rows                │
                                         │                                 │
                                         │ ┌─────────────────────────┐     │
                                         │ │ Acme Co · Staff SWE     │ →   │
                                         │ │ Remote · 180k           │     │
                                         │ └─────────────────────────┘     │
                                         │ ┌─────────────────────────┐     │
                                         │ │ Globex · Sr SWE         │ →   │
                                         │ └─────────────────────────┘     │
                                         │ ┌─────────────────────────┐     │
                                         │ │ Initech · Principal     │ →   │
                                         │ └─────────────────────────┘     │
                                         │                                 │
                                         │  [Open in Sheet ↗]              │
                                         └─────────────────────────────────┘
```

---

## 5. Run Detail — `/runs/[id]`

```
┌────────┬─────────────────────────────────────────────────────────────────────┐
│   nav  │ ← Runs                                                              │
│        │                                                                     │
│        │  Run · 2026-04-17 09:30                   [  ● running · 00:14  ]   │
│        │  mode: unread        triggered by: you                              │
│        │                                                                     │
│        │  ┌─────────────┬─────────────┬─────────────┬─────────────┐          │
│        │  │ Processed   │ Classified  │ Written     │ Skipped     │          │  ← KPI row
│        │  │   7 / 12    │   7         │   9 rows    │   0         │          │
│        │  └─────────────┴─────────────┴─────────────┴─────────────┘          │
│        │                                                                     │
│        │  Timeline                                      [Logs ↗]             │
│        │  ┌───────────────────────────────────────────────────────────────┐  │
│        │  │ 09:30:04  ▸ fetched 12 unread                                 │  │
│        │  │ 09:30:08  ● classified "Jobs for you…" → Job Alerts           │  │
│        │  │ 09:30:11  ● wrote 3 rows → Job Alerts                         │  │
│        │  │ 09:30:14  ● classified "Renewal notice" → Subscriptions       │  │
│        │  │ 09:30:17  ● wrote 1 row → Subscriptions                       │  │
│        │  │ 09:30:19  ● classified "Promo" → Others                       │  │
│        │  │ 09:30:20  ○ waiting…                                          │  │
│        │  └───────────────────────────────────────────────────────────────┘  │
│        │                                                                     │
│        │                                     [Cancel run]   [Open in Sheet]  │
└────────┴─────────────────────────────────────────────────────────────────────┘
```

Completed state swaps the running pill for `[ ✓ completed · 1m 08s ]`, disables `Cancel run`, and shows `[Open in Sheet]` + `[Run again]`.

Failed state:

```
  Run · 2026-04-15 11:10                        [  ⚠ quota hit · 1m 08s ]
  7 of 24 emails processed.  LLM quota exhausted.
  Remaining emails left unread — retry when quota resets.

  [Retry remaining]     [Open in Sheet]
```

---

## Common: Navigation shell

```
┌────────────────────────┐
│ ✉ mail-handler         │    app name + logo
│                        │
│   Overview    (active) │    nav item · 40px tall · pill active bg
│   Emails               │
│   Runs                 │
│   Settings             │
│                        │
│ ─────────────          │
│                        │
│                        │
│                        │
│ ┌────────────────────┐ │
│ │ [avatar] jongos    │ │    user chip · click → menu (sign out)
│ └────────────────────┘ │
└────────────────────────┘
```

Width 240px desktop, collapses to 64px icon-only rail at <1024px.

---

## States inventory (every async surface)

| Surface | Loading | Empty | Error |
|---|---|---|---|
| Dashboard KPIs | skeleton bars | "No runs yet. ▶ Run now" | "Couldn't load. [Retry]" |
| Emails table | 10 skeleton rows | "No emails match these filters. [Reset]" | "Couldn't load. [Retry]" |
| Run timeline | spinner + "Connecting…" | (n/a — always has ≥1 event) | "Connection dropped. [Reconnect]" |
| Sheet picker | skeleton list | "No sheets found. [Create one]" | "Couldn't read Drive. [Retry]" |

---

## Copy bank

- Primary CTA (landing): **Try with Google**
- Primary action (dashboard): **Run now**
- Empty dashboard: **Nothing to process. Run your first pipeline.**
- Empty emails: **No emails match these filters.**
- Quota error: **LLM quota hit on this run. Processed N of M.**
- Reconnect: **Google access expired. Sign in again to keep running.**
- Success toast after first run: **Done. Wrote N rows across C categories.**
