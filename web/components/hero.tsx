import Link from "next/link";
import { PipelineDiagram } from "./pipeline-diagram";

export function Hero() {
  return (
    <section className="relative overflow-hidden">
      <div className="mx-auto max-w-6xl px-6 pt-24 pb-20 sm:pt-32 sm:pb-28">
        <p className="mb-6 inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-xs font-medium uppercase tracking-[0.08em] text-fg-subtle">
          <span className="h-1.5 w-1.5 rounded-full bg-primary" aria-hidden />
          Gmail → LLM → Sheet
        </p>

        <h1 className="max-w-4xl font-semibold text-[48px] leading-[52px] tracking-[-0.03em] text-fg sm:text-[64px] sm:leading-[68px] md:text-[80px] md:leading-[84px]">
          Turn your inbox into a spreadsheet.
        </h1>

        <p className="mt-6 max-w-xl text-[17px] leading-[26px] tracking-[-0.005em] text-fg-muted sm:text-xl">
          Automatic. Private. Yours. Classify every email, extract the fields
          that matter, and append them to a Google Sheet you control.
        </p>

        <div className="mt-10 flex flex-wrap items-center gap-3">
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 rounded-full bg-primary px-6 py-3 text-sm font-medium text-primary-fg shadow-sm transition hover:bg-primary-hover active:bg-primary-active"
          >
            Try with Google
          </Link>
          <Link
            href="#how-it-works"
            className="inline-flex items-center gap-2 rounded-full border border-border bg-surface px-6 py-3 text-sm font-medium text-fg transition hover:border-border-strong"
          >
            See how it works
            <span aria-hidden>↓</span>
          </Link>
        </div>
      </div>

      <div className="mx-auto -mt-6 max-w-4xl px-6 pb-24">
        <PipelineDiagram />
      </div>
    </section>
  );
}
