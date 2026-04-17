const STEPS = [
  {
    n: "01",
    title: "Connect",
    body: "Sign in with Google once. We request access to Gmail and Sheets — nothing else.",
  },
  {
    n: "02",
    title: "Pick a sheet",
    body: "Choose any Google Sheet. We create the six category tabs if they're not there yet.",
  },
  {
    n: "03",
    title: "Run",
    body: "Hit the button, or schedule a cron. Each unread email becomes a row and is marked as read.",
  },
] as const;

export function HowItWorks() {
  return (
    <section id="how-it-works" className="border-t border-border">
      <div className="mx-auto max-w-6xl px-6 py-20 sm:py-28">
        <div className="mb-12">
          <p className="text-xs font-medium uppercase tracking-[0.08em] text-fg-subtle">
            How it works
          </p>
          <h2 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">
            Three steps. No glue code.
          </h2>
        </div>

        <ol className="grid gap-6 sm:grid-cols-3">
          {STEPS.map((s) => (
            <li key={s.n} className="rounded-xl border border-border bg-surface p-6">
              <div
                className="font-mono text-xs text-fg-subtle"
                style={{ fontFamily: "var(--font-geist-mono)" }}
              >
                {s.n}
              </div>
              <h3 className="mt-3 text-lg font-semibold tracking-tight">{s.title}</h3>
              <p className="mt-2 text-sm leading-6 text-fg-muted">{s.body}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
