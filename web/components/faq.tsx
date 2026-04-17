const ITEMS = [
  {
    q: "Does it store my emails?",
    a: "No. Emails are fetched, classified, and written to your sheet in a single pass. The only things persisted are the extracted rows (in your sheet) and run metadata (counts, timestamps).",
  },
  {
    q: "Which LLM does it use?",
    a: "Your choice: Gemini, OpenRouter, or a local Ollama instance. You provide the API key and it stays encrypted at rest.",
  },
  {
    q: "Can I self-host?",
    a: "Yes. The whole pipeline is open source. Clone the repo, run the Python CLI or bring up the docker-compose stack for the web app.",
  },
  {
    q: "What permissions does it need?",
    a: "gmail.modify (to mark emails as read) and spreadsheets (to append rows). No access to contacts, drive search outside the picker, or anything else.",
  },
  {
    q: "Is it free?",
    a: "The software is free. You pay whatever your chosen LLM provider charges — Ollama is free if you host it yourself.",
  },
] as const;

export function Faq() {
  return (
    <section id="faq" className="border-t border-border bg-surface/50">
      <div className="mx-auto max-w-3xl px-6 py-20 sm:py-28">
        <p className="text-xs font-medium uppercase tracking-[0.08em] text-fg-subtle">
          FAQ
        </p>
        <h2 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">
          Questions, answered.
        </h2>

        <div className="mt-10 divide-y divide-border rounded-xl border border-border bg-surface">
          {ITEMS.map((item) => (
            <details key={item.q} className="group px-5 py-4 open:bg-surface-2">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-6 text-left">
                <span className="font-medium text-fg">{item.q}</span>
                <span
                  aria-hidden
                  className="font-mono text-xs text-fg-subtle transition group-open:rotate-45"
                  style={{ fontFamily: "var(--font-geist-mono)" }}
                >
                  +
                </span>
              </summary>
              <p className="mt-3 text-sm leading-6 text-fg-muted">{item.a}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}
