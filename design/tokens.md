# Mail Handler — Design Tokens

Visual system for the Mail Handler website and dashboard. This file is the **source of truth**; `web/shared/design-tokens.json` and `web/app/globals.css` `@theme` block are derived from it.

## Direction

Apple-inspired: generous whitespace, near-white surfaces, cool neutral grays, a single blue accent used sparingly. No serifs. No gradients on surfaces. Heavy reliance on typography hierarchy instead of color.

- Surfaces: `#FFFFFF` and `#F5F5F7` (Apple marketing gray). Dark mode: `#000000` and `#1D1D1F`.
- Neutrals are cool (blue-tinted), never warm.
- Accent is Apple's system blue `#0071E3`. No orange. No signal-hue brand color.
- Category accents remain for data visualisation only (pills, dots, small surfaces) — never for CTAs.
- Typography is all-sans. Very tight tracking at display sizes. Heavy weights only on headlines.
- Motion is subtle and short (≤160ms) — nothing scroll-linked.

## Color

### Surface

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#FFFFFF` | `#000000` | Page background |
| `--surface` | `#FFFFFF` | `#1D1D1F` | Cards, drawers |
| `--surface-2` | `#F5F5F7` | `#2C2C2E` | Sections, nested cards |
| `--surface-3` | `#FBFBFD` | `#1A1A1C` | Subtle hero/wash band |
| `--border` | `#D2D2D7` | `#424245` | Dividers, input borders |
| `--border-strong` | `#86868B` | `#6E6E73` | Emphasised borders |

### Text

| Token | Light | Dark | Use |
|---|---|---|---|
| `--fg` | `#1D1D1F` | `#F5F5F7` | Primary text |
| `--fg-muted` | `#6E6E73` | `#A1A1A6` | Secondary text |
| `--fg-subtle` | `#86868B` | `#86868B` | Captions, metadata |

### Brand / accent

| Token | Value | Use |
|---|---|---|
| `--primary` | `#0071E3` | CTAs, active states, links |
| `--primary-hover` | `#0077ED` | CTA hover |
| `--primary-active` | `#0066CC` | CTA pressed |
| `--primary-fg` | `#FFFFFF` | Text on `--primary` |
| `--ring` | `#0071E3` at 40% | Focus ring |

### Category accents

Muted to sit alongside Apple neutrals — same hue families, slightly lower saturation so they don't compete with `--primary`.

| Category | Full | Tint-L | Tint-D |
|---|---|---|---|
| Job Alerts | `#5E5CE6` | `rgba(94, 92, 230, .12)` | `rgba(94, 92, 230, .22)` |
| Job Applications | `#30D158` | `rgba(48, 209, 88, .12)` | `rgba(48, 209, 88, .22)` |
| Subscriptions | `#FF9F0A` | `rgba(255, 159, 10, .12)` | `rgba(255, 159, 10, .22)` |
| E-Invoices | `#FF453A` | `rgba(255, 69, 58, .12)` | `rgba(255, 69, 58, .22)` |
| Travel Bookings | `#64D2FF` | `rgba(100, 210, 255, .12)` | `rgba(100, 210, 255, .22)` |
| Others | `#8E8E93` | `rgba(142, 142, 147, .12)` | `rgba(142, 142, 147, .22)` |

Category colors come from Apple's system color palette (iOS / macOS) and sit comfortably next to `#0071E3` without fighting it.

### Status

| Token | Value | Use |
|---|---|---|
| `--success` | `#30D158` | Run completed |
| `--warning` | `#FF9F0A` | Quota warning |
| `--danger` | `#FF453A` | Run failed |
| `--info` | `#0071E3` | Informational — same as primary |

## Typography

All sans. Stack: `Geist Sans` locally (stands in for SF Pro), `Geist Mono` for identifiers and log output. No serif.

| Role | Family | Weight | Size · Leading | Tracking |
|---|---|---|---|---|
| Display (hero) | Geist Sans | 600 | 80/84 desktop · 48/52 mobile | `-0.03em` |
| H1 | Geist Sans | 600 | 40/44 | `-0.025em` |
| H2 | Geist Sans | 600 | 28/32 | `-0.02em` |
| H3 | Geist Sans | 500 | 20/28 | `-0.01em` |
| Body | Geist Sans | 400 | 17/26 | `-0.005em` |
| Small | Geist Sans | 400 | 14/20 | `0` |
| Caption | Geist Sans | 500 | 12/16 uppercase | `0.06em` |
| Mono | Geist Mono | 400 | 13/20 | `0` |

Apple-style touches:
- Large display sizes use **very tight** letter-spacing (`-0.03em`) — this is the single most important typographic cue.
- Body copy is 17px with 26 line-height — Apple marketing default.
- Captions stay uppercase + tracked.

## Spacing scale

`4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96, 120` (px). Apple uses generous vertical rhythm — section padding defaults to `80–120px` on desktop, `48–64px` on mobile.

## Radius

| Token | Value | Use |
|---|---|---|
| `--radius-sm` | 8px | Chips, pills |
| `--radius-md` | 12px | Buttons, inputs |
| `--radius-lg` | 18px | Cards |
| `--radius-xl` | 28px | Hero surfaces, modals |
| `--radius-full` | 9999px | Avatars, dots, Apple-style pill buttons |

Apple's preference is larger radii — 12px buttons, 18px cards, pill-shaped primary CTAs (`--radius-full` on the button when width < 200px).

## Shadow

| Token | Value | Use |
|---|---|---|
| `--shadow-sm` | `0 1px 2px rgba(29, 29, 31, .04)` | Inputs, quiet cards |
| `--shadow-md` | `0 4px 16px rgba(29, 29, 31, .06)` | Hover, popovers |
| `--shadow-lg` | `0 16px 48px rgba(29, 29, 31, .12)` | Dialogs, elevated heroes |

Shadows are **softer and more spread** than the previous palette — Apple's aesthetic favors diffuse ambient shadows over crisp offsets.

## Motion

| Token | Value | Use |
|---|---|---|
| `--ease` | `cubic-bezier(0.25, 0.1, 0.25, 1)` | Default (close to Apple's ease-in-out) |
| `--dur-fast` | `120ms` | Hover, focus |
| `--dur-base` | `160ms` | Panel, drawer |
| `--dur-slow` | `300ms` | Pipeline diagram, hero reveal |

Respect `prefers-reduced-motion`.

## Iconography

Lucide icons, 1.5px stroke. Apple's SF Symbols-ish look is achieved by using `strokeWidth={1.5}` and lighter weights.

## Accessibility

- Contrast: body text ≥ 4.5:1 (`#6E6E73` on `#FFFFFF` = 4.55:1 — just clears AA).
- Focus: 2px ring using `--primary`, 2px offset, radius matches target.
- Hit targets: ≥44×44px on touch (Apple guideline), ≥24×24px on pointer.

## Content voice

Direct, unadorned, lower-case headlines where Apple would use title case. No exclamations. Prefer nouns in UI labels. Error messages name cause and fix in one sentence.

Apple-specific touches:
- Hero headlines use a period. "Turn your inbox into a spreadsheet."
- Sub-headlines are complete sentences, never fragments.
- Numbers are large and bold — following Apple's data-callout style.

## Anti-patterns

- No gradient backgrounds on hero (flat white / near-white only)
- No drop-shadow on text
- No pixel-height strokes in icons (always stroke-width ≥ 1.25px)
- No emoji in UI
- No scroll-linked parallax
- No toast for successful navigations
- No 3-letter abbreviations in category chips (use full name)
- No serifs
- No orange (retired from palette with the Apple pivot)
