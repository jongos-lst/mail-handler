import Link from "next/link";
import { Mail } from "lucide-react";

export function Footer() {
  return (
    <footer className="mt-auto border-t border-border bg-bg">
      <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-6 px-6 py-10 sm:flex-row sm:items-center">
        <div className="flex items-center gap-2 text-sm font-medium text-fg">
          <span
            aria-hidden
            className="flex h-6 w-6 items-center justify-center rounded bg-fg text-bg"
          >
            <Mail className="h-3.5 w-3.5" strokeWidth={2.25} />
          </span>
          mail-handler
        </div>
        <nav className="flex flex-wrap items-center gap-5 text-sm text-fg-muted">
          <Link href="#how-it-works" className="transition hover:text-fg">
            How it works
          </Link>
          <Link href="#categories" className="transition hover:text-fg">
            Categories
          </Link>
          <Link href="#faq" className="transition hover:text-fg">
            FAQ
          </Link>
          <Link
            href="https://github.com"
            target="_blank"
            rel="noreferrer"
            className="transition hover:text-fg"
          >
            GitHub
          </Link>
        </nav>
        <p className="text-xs text-fg-subtle">Built by jongos · MIT licensed</p>
      </div>
    </footer>
  );
}
