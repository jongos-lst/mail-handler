# Implementation Report: Mail Handler Website — Phase 1 (Design + Landing)

## Summary
Phase 1 of the XL plan: locked the visual system, produced wireframes for all five primary screens, scaffolded a Next.js 16 + Tailwind v4 workspace under `web/`, and shipped a public landing page plus a styleguide route for visual validation. No backend code touched yet — Phases 2–4 remain.

## Assessment vs Reality

| Metric | Predicted (plan) | Actual |
|---|---|---|
| Complexity | XL (phased) — Phase 1 itself is "Small to Medium" | Medium; no surprises |
| Confidence | 7/10 overall, higher per-phase | Phase 1 single-pass with one minor fix |
| Files Changed | ~15 in Phase 1 | 19 created, 3 updated |

## Tasks Completed

| # | Task | Status | Notes |
|---|---|---|---|
| 1.1 | Lock visual system | Complete | Tokens in `design/tokens.md`; derived `web/shared/design-tokens.json` and `app/globals.css` `@theme` block |
| 1.2 | Wireframe five screens | Complete | `design/wireframes.md` covers landing, onboarding (3 steps), dashboard, emails, run detail, plus empty/error state inventory |
| 1.3 | Scaffold Next.js + Tailwind v4 | Complete | Used `npx create-next-app@latest` with npm + Turbopack; skipped shadcn (Tailwind v4 gave us enough primitives for landing) |
| 1.4 | Build landing page | Complete | Nav, Hero, animated PipelineDiagram, CategoriesGrid, HowItWorks, FAQ, Footer. All sections use `shared/categories.json` as single source of truth |
| 1.5 | Prepare Vercel deploy | Complete | `vercel.json`, `web/README.md`, `.gitignore` updates. Actual deploy requires user's Vercel account |

## Validation Results

| Level | Status | Notes |
|---|---|---|
| Static Analysis | Pass | `tsc --noEmit` — zero errors |
| Lint | Pass | `eslint` (Next flat config) — zero warnings |
| Unit Tests | N/A | Phase 1 is pure presentation; no logic worth unit-testing yet. Styleguide route is the visual "test" |
| Build | Pass | `next build` (Turbopack) — 3 static routes prerendered |
| Integration | Pass | Dev server smoke: `curl /` and `curl /styleguide` both 200; content assertions for hero copy + category names match |
| Edge Cases | Pass | `prefers-color-scheme: dark` + `prefers-reduced-motion: reduce` handled in `globals.css` |

## Files Changed

| File | Action | Notes |
|---|---|---|
| `design/tokens.md` | CREATE | Visual system source of truth |
| `design/wireframes.md` | CREATE | ASCII wireframes for 5 screens + states inventory + copy bank |
| `web/` (entire tree) | CREATE | `create-next-app` scaffold |
| `web/shared/categories.json` | CREATE | Mirror of Python `CATEGORY_REGISTRY` |
| `web/shared/design-tokens.json` | CREATE | Machine-readable tokens |
| `web/lib/cn.ts` | CREATE | `clsx` + `tailwind-merge` helper |
| `web/lib/categories.ts` | CREATE | Typed accessors for shared categories |
| `web/components/category-pill.tsx` | CREATE | Reusable colored pill |
| `web/components/nav.tsx` | CREATE | Sticky header with inline GitHub mark |
| `web/components/hero.tsx` | CREATE | Landing hero (Instrument Serif headline) |
| `web/components/pipeline-diagram.tsx` | CREATE | Animated Gmail → LLM → Sheet diagram (framer-motion) |
| `web/components/categories-grid.tsx` | CREATE | 6-card grid reading from `shared/categories.json` |
| `web/components/how-it-works.tsx` | CREATE | 3 numbered steps |
| `web/components/faq.tsx` | CREATE | Native `<details>`-based accordion, 5 items |
| `web/components/footer.tsx` | CREATE | Footer with links |
| `web/app/layout.tsx` | UPDATE | Added Instrument Serif font; replaced placeholder metadata |
| `web/app/globals.css` | UPDATE | Replaced defaults with token-driven `@theme` block, dark + reduced-motion support |
| `web/app/page.tsx` | UPDATE | Replaced scaffold with composed landing page |
| `web/app/styleguide/page.tsx` | CREATE | Noindex visual reference for tokens + primitives |
| `web/next.config.ts` | UPDATE | Pinned `turbopack.root` to silence multi-lockfile warning |
| `web/vercel.json` | CREATE | Framework preset + noindex header on `/styleguide` |
| `web/README.md` | UPDATE | Replaced scaffold README with project-specific docs |
| `web/package.json` | UPDATE | Added `typecheck` script; added `lucide-react`, `framer-motion`, `clsx`, `tailwind-merge` |
| `.gitignore` | UPDATE | Added `web/node_modules`, `web/.next`, `.vercel`, archived-plans folder |

## Deviations from Plan

| # | Plan called for | Actual | Why |
|---|---|---|---|
| 1.3 | Install shadcn + copy `button`, `card`, `input`, `select`, `table`, `badge`, `toast` | Skipped | Phase 1 landing uses zero form controls; Tailwind v4 utilities cover buttons/cards/pills cleanly. Adding shadcn now would generate ~30 files with no consumer — deferred to Phase 3 (dashboard) where forms, combobox, and toast are needed |
| Icons | `lucide-react` for all icons incl. GitHub | Inlined a GitHub SVG | Lucide v1.8 removed brand icons (including `Github`). Inline 24px SVG avoids pulling a separate brand-icons lib |
| Task 1.5 | "Deploy landing to Vercel" | Prepared `vercel.json` + docs, no actual deploy | Deploy requires the user's Vercel account + domain choice. Ready when the user says go |

## Issues Encountered

1. **Lucide `Github` export missing** — type-check failed on first pass. Fixed by inlining an SVG mark (7 lines) instead of adding a brand-icons dependency.
2. **Next.js 16 treats `_styleguide/` as a private folder** — initial build didn't route it. Renamed to `styleguide/` and used `metadata.robots` + `vercel.json` header for noindex instead.
3. **Multi-lockfile warning** — Next.js detected `~/Desktop/package-lock.json` above the repo and picked it as workspace root. Pinned `turbopack.root = __dirname` in `next.config.ts` to make the warning deterministic and the module resolution unambiguous.

## Tests Written

None. Phase 1 is presentation-only. Visual validation is delegated to:
- `/styleguide` route (tokens + primitives rendered explicitly)
- `curl` spot-check in the validation loop (hero copy + category names present)

Unit tests start in Phase 2 when the backend pipeline service is extracted.

## Next Steps

- **User decision point 1** — visual direction: look at `http://localhost:3000` and `/styleguide`. If the tone/palette misses, course-correct before Phase 3 builds 15 components on top.
- **User decision point 2** — API host for Phase 2 (Fly.io, Railway, Render, or self-host). Flagged in the plan; Phase 2 can't scaffold `docker-compose.yml` without this.
- **User decision point 3** — OAuth client strategy: one shared (unverified, scary consent screen) vs bring-your-own `credentials.json`.
- Actual Vercel deploy of Phase 1 when you're ready: push to GitHub, import repo in Vercel, set root dir to `web`.
- Run `/prp-plan` for Phase 2 specifics if needed, or proceed straight to `/prp-implement` against the existing plan for Phase 2 tasks.
