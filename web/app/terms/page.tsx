import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Terms of Service — Mail Handler",
  description: "The terms under which Mail Handler is provided.",
};

export default function TermsPage() {
  return (
    <main className="mx-auto max-w-2xl px-6 py-16 text-fg">
      <Link href="/" className="text-sm text-fg-muted hover:text-fg">
        ← Back
      </Link>

      <h1 className="mt-8 text-3xl font-semibold tracking-tight">
        Terms of Service
      </h1>
      <p className="mt-2 text-sm text-fg-muted">
        Last updated: 2026-05-07
      </p>

      <section className="mt-10 space-y-6 text-sm leading-relaxed text-fg-muted">
        <div>
          <h2 className="text-base font-semibold text-fg">
            1. Acceptance
          </h2>
          <p className="mt-2">
            By signing in with Google and using Mail Handler, you agree to
            these terms. If you do not agree, do not sign in.
          </p>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            2. What the service does
          </h2>
          <p className="mt-2">
            Mail Handler classifies Gmail messages on your behalf and writes
            structured output to a Google Sheet you specify. The full scope
            of data access is described in the{" "}
            <Link href="/privacy" className="underline hover:text-fg">
              Privacy Policy
            </Link>
            .
          </p>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            3. Your responsibilities
          </h2>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            <li>
              Use the service only with Google accounts you own or have
              explicit permission to operate on.
            </li>
            <li>
              Provide your own LLM API keys where required; do not use the
              service to abuse third-party LLM providers.
            </li>
            <li>
              Do not attempt to disrupt the service or to extract data
              belonging to other users.
            </li>
          </ul>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            4. Availability and reliability
          </h2>
          <p className="mt-2">
            The service is provided as-is, on a best-effort basis, with no
            uptime guarantees. The hosted backend currently runs on a free
            tier that may sleep when idle, with cold-start delays of up to
            ~60 seconds. Scheduled classification runs may be skipped if the
            host or any upstream (Gmail, Google Sheets, the chosen LLM
            provider) is unavailable.
          </p>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            5. LLM output is not authoritative
          </h2>
          <p className="mt-2">
            Classifications are produced by a probabilistic language model
            and may contain errors. Treat the spreadsheet as a draft / triage
            aid, not a system of record. The maintainer is not liable for
            decisions you make based on the classifications.
          </p>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            6. Termination
          </h2>
          <p className="mt-2">
            You may stop using the service at any time by revoking access in
            your{" "}
            <a
              href="https://myaccount.google.com/permissions"
              target="_blank"
              rel="noreferrer"
              className="underline hover:text-fg"
            >
              Google Account permissions
            </a>
            . The maintainer may suspend or terminate accounts that violate
            these terms or that pose a security risk to other users.
          </p>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            7. Changes
          </h2>
          <p className="mt-2">
            These terms may change as the service evolves. Material changes
            will be reflected by the &ldquo;Last updated&rdquo; date above.
            Continued use after a change constitutes acceptance.
          </p>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">8. Contact</h2>
          <p className="mt-2">
            <a
              href="mailto:security@mail-handler.app"
              className="underline hover:text-fg"
            >
              security@mail-handler.app
            </a>
          </p>
        </div>
      </section>
    </main>
  );
}
