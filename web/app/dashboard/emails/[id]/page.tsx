"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useEffect, useState } from "react";
import { api, API_URL, type EmailDetail } from "@/lib/api";
import { cn } from "@/lib/cn";
import { ErrorState, LoadingBlock } from "@/components/dashboard/states";

// The API rewrites remote <img src> to a relative `/img-proxy?...` URL. The
// rendered iframe lives on the web origin, so relative URLs would resolve
// there and 404. Point them at the API origin instead.
function absolutizeProxyUrls(html: string): string {
  return html.replace(/(["'])\/img-proxy\?/g, `$1${API_URL}/img-proxy?`);
}

const CATEGORY_TINT: Record<string, string> = {
  "Job Alerts": "tint-job-alerts",
  "Job Applications": "tint-job-applications",
  Subscriptions: "tint-subscriptions",
  "E-Invoices": "tint-e-invoices",
  "Travel Bookings": "tint-travel-bookings",
  Others: "tint-others",
};

export default function EmailDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const emailId = Number(id);
  const [email, setEmail] = useState<EmailDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [replying, setReplying] = useState(false);
  const [showSource, setShowSource] = useState(false);
  const router = useRouter();

  useEffect(() => {
    let cancelled = false;
    api
      .getEmail(emailId)
      .then((e) => {
        if (cancelled) return;
        setEmail(e);
        if (e.read_at === null) {
          api.markEmailRead(emailId).catch(() => {});
        }
      })
      .catch((e) => {
        if (!cancelled) setError(e.message);
      });
    return () => {
      cancelled = true;
    };
  }, [emailId]);

  async function replyWithAi() {
    setReplying(true);
    try {
      const draft = await api.createDraft({
        tone: "friendly",
        prompt: "Draft a thoughtful reply.",
        reply_to_email_id: emailId,
      });
      router.push(`/dashboard/drafts?draft=${draft.id}`);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not start reply");
      setReplying(false);
    }
  }

  if (error) {
    return (
      <div className="mx-auto max-w-3xl">
        <ErrorState
          title="Could not load email"
          message={error}
          back={{ label: "← Back to emails", href: "/dashboard/emails" }}
        />
      </div>
    );
  }

  if (!email) {
    return (
      <div className="mx-auto max-w-3xl">
        <LoadingBlock rows={4} />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Link
        href="/dashboard/emails"
        className="text-sm text-fg-muted hover:text-fg"
      >
        ← Back to emails
      </Link>

      <header>
        <h1 className="text-2xl font-semibold text-fg">
          {email.subject ?? email.gmail_id}
        </h1>
        <p className="mt-1 text-sm text-fg-muted">
          from {email.sender ?? "—"} · {email.date_received ?? "—"}
        </p>
        {email.category && (
          <span
            className={cn(
              "mt-3 inline-block rounded-full px-2 py-0.5 text-xs font-medium",
              CATEGORY_TINT[email.category] ?? "tint-others",
            )}
          >
            {email.category}
          </span>
        )}
      </header>

      {email.summary && (
        <section>
          <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-fg-muted">
            Summary
          </h2>
          <p className="rounded-lg border border-border bg-surface p-4 text-sm text-fg">
            {email.summary}
          </p>
        </section>
      )}

      {(email.body_html || email.body_excerpt) && (
        <section>
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wide text-fg-muted">
              Body
            </h2>
            {email.body_html && (
              <button
                onClick={() => setShowSource((v) => !v)}
                className="text-xs text-fg-muted hover:text-fg"
              >
                {showSource ? "Rendered" : "Source"}
              </button>
            )}
          </div>
          {email.body_html && !showSource ? (
            <iframe
              title="Email body"
              srcDoc={absolutizeProxyUrls(email.body_html)}
              sandbox=""
              referrerPolicy="no-referrer"
              className="block h-[70vh] w-full rounded-lg border border-border bg-white"
            />
          ) : (
            email.body_excerpt && (
              <pre className="max-h-[60vh] overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-surface p-4 text-sm text-fg">
                {email.body_excerpt}
              </pre>
            )
          )}
        </section>
      )}

      <div className="flex flex-wrap gap-3">
        <button
          onClick={replyWithAi}
          disabled={replying}
          className="rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover disabled:opacity-40"
        >
          {replying ? "Preparing…" : "Reply with AI"}
        </button>
        <a
          href={`https://mail.google.com/mail/u/0/#inbox/${email.gmail_id}`}
          target="_blank"
          rel="noreferrer"
          className="rounded-full border border-border px-5 py-2.5 text-sm font-medium text-fg transition-colors hover:bg-surface-2"
        >
          Open in Gmail
        </a>
      </div>
    </div>
  );
}
