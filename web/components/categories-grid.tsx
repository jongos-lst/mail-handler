import { categories } from "@/lib/categories";

export function CategoriesGrid() {
  return (
    <section id="categories" className="border-t border-border bg-surface/50">
      <div className="mx-auto max-w-6xl px-6 py-20 sm:py-28">
        <div className="mb-10 flex items-end justify-between gap-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-[0.08em] text-fg-subtle">
              Categories
            </p>
            <h2 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">
              Six inboxes, one sheet.
            </h2>
          </div>
          <p className="hidden max-w-sm text-sm text-fg-muted sm:block">
            Each category lands in its own tab with the fields below. Add
            sender, summary, and date received on every row automatically.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {categories.map((c) => (
            <article
              key={c.slug}
              className="group rounded-xl border border-border bg-surface p-5 transition hover:border-border-strong"
            >
              <div className="flex items-center gap-2">
                <span
                  aria-hidden
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: c.color }}
                />
                <h3 className="text-base font-semibold tracking-tight">{c.name}</h3>
              </div>
              <p className="mt-2 text-sm text-fg-muted">{c.description}</p>
              <ul className="mt-4 flex flex-wrap gap-1.5">
                {c.fields.slice(0, 6).map((f) => (
                  <li
                    key={f}
                    className="rounded-md bg-surface-2 px-1.5 py-0.5 font-mono text-[11px] text-fg-muted"
                    style={{ fontFamily: "var(--font-geist-mono)" }}
                  >
                    {f}
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
