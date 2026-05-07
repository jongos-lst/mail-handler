import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Privacy Policy — Mail Handler",
  description:
    "How Mail Handler collects, processes, and protects your Gmail and Google Sheets data.",
};

export default function PrivacyPage() {
  return (
    <main className="mx-auto max-w-2xl px-6 py-16 text-fg">
      <Link href="/" className="text-sm text-fg-muted hover:text-fg">
        ← Back
      </Link>

      <h1 className="mt-8 text-3xl font-semibold tracking-tight">
        Privacy Policy
      </h1>
      <p className="mt-2 text-sm text-fg-muted">
        Last updated: 2026-05-07
      </p>

      <section className="mt-10 space-y-6 text-sm leading-relaxed text-fg-muted">
        <div>
          <h2 className="text-base font-semibold text-fg">What this app does</h2>
          <p className="mt-2">
            Mail Handler reads recent unread messages from the Gmail account
            you sign in with, classifies each one with a large language model,
            and writes the structured output into a Google Sheet you control.
            The sheet is the deliverable; we do not retain message bodies or
            classification output beyond what is needed to keep the dashboard
            responsive between runs.
          </p>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            What data we access
          </h2>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            <li>
              Your Google profile (email, display name, avatar) to identify
              you in our database.
            </li>
            <li>
              Gmail messages, requested under the <code>gmail.modify</code>{" "}
              scope. We read recent messages to classify them and may mark
              them as read after processing.
            </li>
            <li>
              Google Sheets, requested under the <code>spreadsheets</code>{" "}
              scope. We append rows to the spreadsheet you configure.
            </li>
          </ul>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">What we store</h2>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            <li>
              Encrypted Google OAuth refresh + access tokens, so the app can
              run scheduled classifications on your behalf.
            </li>
            <li>
              Per-message metadata after each run (subject, sender, category,
              short summary) — the same content already written to your
              sheet — so the dashboard can show recent activity without
              re-fetching from Gmail every page load.
            </li>
            <li>
              Your settings: chosen LLM provider, model, sheet ID, and an
              optional encrypted user-supplied LLM API key.
            </li>
          </ul>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            What we do NOT store
          </h2>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            <li>
              Full message bodies — they are read in memory during a run and
              discarded after the LLM call.
            </li>
            <li>
              Attachments — the app does not request or read attachment
              content.
            </li>
            <li>
              Anything from any Google account other than the one you sign in
              with.
            </li>
          </ul>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            Where data is sent
          </h2>
          <p className="mt-2">
            Email content is sent to the LLM provider you select (Google
            Gemini, OpenAI, OpenRouter, Groq, or your local Ollama instance)
            for classification. Their respective privacy policies apply for
            that processing. No third-party analytics or trackers run on this
            app.
          </p>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">
            Deleting your data
          </h2>
          <p className="mt-2">
            You can revoke access at any time:
          </p>
          <ol className="mt-2 list-decimal space-y-1 pl-5">
            <li>
              Visit{" "}
              <a
                href="https://myaccount.google.com/permissions"
                target="_blank"
                rel="noreferrer"
                className="underline hover:text-fg"
              >
                Google Account &gt; Third-party access
              </a>{" "}
              and remove Mail Handler.
            </li>
            <li>
              Email the maintainer (see contact below) to request full
              deletion of your stored profile, tokens, and metadata. We will
              confirm deletion within 30 days.
            </li>
          </ol>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">Security</h2>
          <p className="mt-2">
            OAuth tokens and any user-supplied LLM API keys are encrypted at
            rest using authenticated symmetric encryption (Fernet / AES-128-
            CBC + HMAC-SHA256). The dashboard talks to the API over HTTPS
            only. The full source code is open and reviewable.
          </p>
        </div>

        <div>
          <h2 className="text-base font-semibold text-fg">Contact</h2>
          <p className="mt-2">
            Questions or requests:{" "}
            <a
              href="mailto:security@mail-handler.app"
              className="underline hover:text-fg"
            >
              security@mail-handler.app
            </a>
            .
          </p>
        </div>
      </section>
    </main>
  );
}
