# mail-handler — web

Marketing landing page and (forthcoming) dashboard for the Mail Handler pipeline.

## Stack

- Next.js 16 (App Router, Turbopack by default)
- React 19
- Tailwind CSS v4 (CSS-first `@theme` config in `app/globals.css`)
- TypeScript 5
- `lucide-react` for icons, `framer-motion` for motion, `clsx` + `tailwind-merge` via `lib/cn.ts`

## Local

```bash
npm install
npm run dev           # http://localhost:3000
```

Other scripts:

| Command | Purpose |
|---|---|
| `npm run typecheck` | `tsc --noEmit` |
| `npm run lint` | ESLint flat config (Next.js defaults) |
| `npm run build` | Production build (Turbopack) |
| `npm run start` | Serve the production build |

## Routes

| Path | Purpose |
|---|---|
| `/` | Public marketing landing page |
| `/styleguide` | Visual token reference (noindex) — validates the design system |
| `/dashboard` | Placeholder — to be built in Phase 3 |

## Shared sources of truth

| File | Keeps in lockstep with |
|---|---|
| `shared/categories.json` | `../main.py:35-42` (`CATEGORY_REGISTRY`) — category names, tab names, and slug mapping |
| `shared/design-tokens.json` | `../design/tokens.md` — typography, colors, radii, motion |
| `app/globals.css` | `../design/tokens.md` — CSS variables and `@theme` utilities |

Changing a category name here without updating the Python side (or vice versa) will break classification routing.

## Deploying to Vercel

1. Push the repo to GitHub.
2. In Vercel → **New Project**, point at this repo and set the **Root Directory** to `web`.
3. Framework preset: **Next.js** (auto-detected). Build / install / dev commands come from `vercel.json`.
4. Deploy. No env vars needed for the landing page; Phase 3 will add `NEXT_PUBLIC_API_URL`.

## Phase status

- [x] Phase 1 — Design + landing page (this file)
- [ ] Phase 2 — FastAPI backend (separate deploy target; Vercel Python timeouts rule out hosting the pipeline on Vercel)
- [ ] Phase 3 — Dashboard, onboarding, emails, runs, settings
- [ ] Phase 4 — Polish + docker-compose + production deploy
