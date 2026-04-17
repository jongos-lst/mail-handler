import { CategoryPill } from "@/components/category-pill";
import { categories } from "@/lib/categories";
import {
  EmptyState,
  ErrorState,
  LoadingBlock,
} from "@/components/dashboard/states";

export const metadata = {
  title: "Styleguide — mail-handler",
  robots: { index: false, follow: false },
};

export default function Styleguide() {
  return (
    <main className="mx-auto max-w-4xl px-6 py-16">
      <h1 className="text-5xl font-semibold tracking-[-0.03em]">Styleguide</h1>
      <p className="mt-3 text-fg-muted">
        Visual regression reference. Every token + primitive used in the app should render here.
      </p>

      <section className="mt-12">
        <h2 className="text-xl font-semibold tracking-tight">Typography</h2>
        <div className="mt-4 space-y-3 rounded-xl border border-border bg-surface p-6">
          <p className="text-[80px] font-semibold leading-[84px] tracking-[-0.03em]">
            Display — Geist Sans 600
          </p>
          <p className="text-[40px] font-semibold leading-[44px] tracking-[-0.025em]">H1 — Geist Sans 600</p>
          <p className="text-2xl font-semibold tracking-[-0.02em]">H2 — Geist Sans 600</p>
          <p className="text-xl font-medium">H3 — Geist Sans 500</p>
          <p className="text-base">Body — the quick brown fox jumps over the lazy dog.</p>
          <p className="text-sm text-fg-muted">Small muted — 14px</p>
          <p className="text-xs font-medium uppercase tracking-[0.08em] text-fg-subtle">Caption uppercase</p>
          <p className="font-mono text-[13px] text-fg-muted" style={{ fontFamily: "var(--font-geist-mono)" }}>
            Mono — run_id=5f2c · 09:42:11
          </p>
        </div>
      </section>

      <section className="mt-12">
        <h2 className="text-xl font-semibold tracking-tight">Surfaces</h2>
        <div className="mt-4 grid grid-cols-3 gap-3">
          {["bg", "surface", "surface-2"].map((n) => (
            <div key={n} className={`rounded-lg border border-border bg-${n} p-6 text-sm font-mono`} style={{ fontFamily: "var(--font-geist-mono)" }}>
              {n}
            </div>
          ))}
        </div>
      </section>

      <section className="mt-12">
        <h2 className="text-xl font-semibold tracking-tight">Buttons</h2>
        <div className="mt-4 flex flex-wrap gap-3">
          <button className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-fg shadow-sm hover:bg-primary-hover">
            Primary
          </button>
          <button className="rounded-md border border-border bg-surface px-4 py-2 text-sm font-medium text-fg hover:border-border-strong">
            Secondary
          </button>
          <button className="rounded-md px-4 py-2 text-sm font-medium text-fg-muted hover:text-fg">
            Ghost
          </button>
          <button
            className="rounded-md bg-surface-2 px-4 py-2 text-sm font-medium text-fg-muted"
            disabled
          >
            Disabled
          </button>
        </div>
      </section>

      <section className="mt-12">
        <h2 className="text-xl font-semibold tracking-tight">Category pills</h2>
        <div className="mt-4 flex flex-wrap gap-2">
          {categories.map((c) => (
            <CategoryPill key={c.slug} category={c.name} />
          ))}
        </div>
      </section>

      <section className="mt-12">
        <h2 className="text-xl font-semibold tracking-tight">Status</h2>
        <div className="mt-4 flex flex-wrap gap-3">
          <span className="inline-flex items-center gap-2 rounded-md border border-border bg-surface px-2.5 py-1 text-sm">
            <span className="h-1.5 w-1.5 rounded-full bg-success" /> completed
          </span>
          <span className="inline-flex items-center gap-2 rounded-md border border-border bg-surface px-2.5 py-1 text-sm">
            <span className="h-1.5 w-1.5 rounded-full bg-warning" /> quota hit
          </span>
          <span className="inline-flex items-center gap-2 rounded-md border border-border bg-surface px-2.5 py-1 text-sm">
            <span className="h-1.5 w-1.5 rounded-full bg-danger" /> failed
          </span>
          <span className="inline-flex items-center gap-2 rounded-md border border-border bg-surface px-2.5 py-1 text-sm">
            <span className="h-1.5 w-1.5 rounded-full bg-info" /> info
          </span>
        </div>
      </section>

      <section className="mt-12">
        <h2 className="text-xl font-semibold tracking-tight">States</h2>
        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-3">
          <LoadingBlock rows={3} />
          <EmptyState
            title="No runs yet"
            hint="Trigger one from the overview."
            action={{ label: "Start a run", href: "/dashboard" }}
          />
          <ErrorState
            title="Request failed"
            message="500 Server Error — could not reach API"
            back={{ label: "Go home", href: "/" }}
          />
        </div>
      </section>

      <section className="mt-12">
        <h2 className="text-xl font-semibold tracking-tight">Shadows</h2>
        <div className="mt-4 grid grid-cols-3 gap-3">
          <div className="rounded-lg bg-surface p-6 shadow-sm">shadow-sm</div>
          <div className="rounded-lg bg-surface p-6 shadow-md">shadow-md</div>
          <div className="rounded-lg bg-surface p-6 shadow-lg">shadow-lg</div>
        </div>
      </section>
    </main>
  );
}
