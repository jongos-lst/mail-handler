"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type Run, type Settings } from "@/lib/api";
import { cn } from "@/lib/cn";

const STATUS_TINT: Record<Run["status"], string> = {
  pending: "bg-surface-2 text-fg-muted",
  running: "bg-[rgba(0,113,227,0.12)] text-primary",
  success: "bg-[rgba(48,209,88,0.12)] text-success",
  error: "bg-[rgba(255,69,58,0.12)] text-danger",
};

export default function DashboardPage() {
  const [runs, setRuns] = useState<Run[] | null>(null);
  const [settings, setSettings] = useState<Settings | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.listRuns(10), api.getSettings().catch(() => null)])
      .then(([r, s]) => {
        setRuns(r);
        setSettings(s);
      })
      .catch((e) => setError(e.message));
  }, []);

  const ready =
    settings !== null && settings.has_api_key && !!settings.sheet_id;

  async function triggerRun() {
    setBusy(true);
    setError(null);
    try {
      const run = await api.createRun({ mode: "unread" });
      window.location.href = `/dashboard/runs/${run.id}`;
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to start run");
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-10">
      <header className="flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight text-fg">
            Overview
          </h1>
          <p className="mt-1 text-sm text-fg-muted">
            Trigger a classification run or jump into the latest one.
          </p>
        </div>
        <button
          onClick={triggerRun}
          disabled={busy || !ready}
          className="rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover disabled:opacity-40"
        >
          {busy ? "Starting…" : "Run unread now"}
        </button>
      </header>

      {!ready && settings !== null && (
        <div className="rounded-lg border border-border bg-surface p-5">
          <p className="text-sm font-medium text-fg">Finish setup first</p>
          <p className="mt-1 text-sm text-fg-muted">
            {!settings.has_api_key
              ? "Add an LLM API key in Settings."
              : "Paste a destination Google Sheet URL in Settings."}
          </p>
          <Link
            href="/dashboard/settings"
            className="mt-3 inline-block text-sm font-medium text-primary hover:underline"
          >
            Go to Settings →
          </Link>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-danger bg-[rgba(255,69,58,0.08)] p-4 text-sm text-danger">
          {error}
        </div>
      )}

      <section>
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-fg-muted">
          Recent runs
        </h2>
        {runs === null ? (
          <p className="text-sm text-fg-muted">Loading…</p>
        ) : runs.length === 0 ? (
          <p className="text-sm text-fg-muted">
            No runs yet — start one above.
          </p>
        ) : (
          <div className="divide-y divide-border rounded-lg border border-border bg-surface">
            {runs.map((r) => (
              <Link
                key={r.id}
                href={`/dashboard/runs/${r.id}`}
                className="flex items-center justify-between px-5 py-4 transition-colors hover:bg-surface-2"
              >
                <div className="flex items-center gap-4">
                  <span
                    className={cn(
                      "rounded-full px-2.5 py-0.5 text-xs font-medium",
                      STATUS_TINT[r.status] ?? STATUS_TINT.pending,
                    )}
                  >
                    {r.status}
                  </span>
                  <span className="text-sm font-medium text-fg">Run #{r.id}</span>
                  <span className="text-xs text-fg-muted">{r.mode}</span>
                </div>
                <div className="flex items-center gap-6 text-xs text-fg-muted">
                  <span>{r.total ?? 0} emails</span>
                  <span>{r.written ?? 0} rows</span>
                  <time>{new Date(r.created_at).toLocaleString()}</time>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
