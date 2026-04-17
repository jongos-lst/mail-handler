import Link from "next/link";
import { Mail } from "lucide-react";

function GithubMark(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden {...props}>
      <path d="M12 .5C5.73.5.5 5.73.5 12a11.5 11.5 0 0 0 7.86 10.93c.58.11.79-.25.79-.56v-2.1c-3.2.7-3.88-1.37-3.88-1.37-.52-1.33-1.27-1.68-1.27-1.68-1.04-.71.08-.7.08-.7 1.15.08 1.76 1.18 1.76 1.18 1.03 1.76 2.7 1.25 3.36.95.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.27-5.24-5.66 0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .96-.31 3.15 1.18a10.9 10.9 0 0 1 5.73 0c2.18-1.49 3.14-1.18 3.14-1.18.63 1.58.23 2.75.11 3.04.73.8 1.18 1.83 1.18 3.08 0 4.4-2.69 5.36-5.26 5.65.41.36.78 1.07.78 2.15v3.19c0 .31.21.68.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.73 18.27.5 12 .5Z" />
    </svg>
  );
}

export function Nav() {
  return (
    <header className="sticky top-0 z-20 border-b border-border bg-bg/80 backdrop-blur">
      <nav className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-6 px-6">
        <Link href="/" className="flex items-center gap-2 font-medium tracking-tight">
          <span
            aria-hidden
            className="flex h-7 w-7 items-center justify-center rounded-md bg-fg text-bg"
          >
            <Mail className="h-4 w-4" strokeWidth={2.25} />
          </span>
          <span>mail-handler</span>
        </Link>

        <div className="flex items-center gap-5 text-sm">
          <Link
            href="#how-it-works"
            className="hidden text-fg-muted transition hover:text-fg sm:inline"
          >
            How it works
          </Link>
          <Link
            href="#faq"
            className="hidden text-fg-muted transition hover:text-fg sm:inline"
          >
            FAQ
          </Link>
          <Link
            href="https://github.com"
            target="_blank"
            rel="noreferrer"
            className="hidden items-center gap-1.5 text-fg-muted transition hover:text-fg sm:inline-flex"
          >
            <GithubMark className="h-4 w-4" />
            GitHub
          </Link>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-primary-fg shadow-sm transition hover:bg-primary-hover"
          >
            Sign in
            <span aria-hidden>→</span>
          </Link>
        </div>
      </nav>
    </header>
  );
}
