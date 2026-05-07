"use client";

import { use, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api, runEventsUrl, type Run } from "@/lib/api";
import { cn } from "@/lib/cn";
import { EmptyState, ErrorState } from "@/components/dashboard/states";

type EventLine =
  | { type: "status"; status: string; total?: number; written?: number }
  | {
      type: "email";
      gmail_id: string;
      subject?: string;
      category?: string;
      rows_written?: number;
      error?: string;
    }
  | { type: "finished"; total?: number; written?: number; error?: string }
  | { type: "end" };

const STATUS_TINT: Record<string, string> = {
  pending: "bg-surface-2 text-fg-muted",
  running: "bg-[rgba(0,113,227,0.12)] text-primary",
  success: "bg-[rgba(48,209,88,0.12)] text-success",
  error: "bg-[rgba(255,69,58,0.12)] text-danger",
};

export default function RunPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const runId = Number(id);

  const [run, setRun] = useState<Run | null>(null);
  const [events, setEvents] = useState<EventLine[]>([]);
  const [streamState, setStreamState] = useState<"connecting" | "open" | "closed">("connecting");
  const listEnd = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    api.getRun(runId).then(setRun).catch(() => {});
    const es = new EventSource(runEventsUrl(runId), { withCredentials: true });
    es.onopen = () => setStreamState("open");
    es.onmessage = (e) => {
      try {
        const evt = JSON.parse(e.data) as EventLine;
        setEvents((prev) => [...prev, evt]);
        if (evt.type === "finished" || evt.type === "end") {
          api.getRun(runId).then(setRun).catch(() => {});
        }
        if (evt.type === "end") {
          es.close();
          setStreamState("closed");
        }
      } catch {
        /* keepalive comments can't be parsed — ignore */
      }
    };
    es.onerror = () => {
      setStreamState("closed");
      es.close();
    };
    return () => es.close();
  }, [runId]);

  useEffect(() => {
    listEnd.current?.scrollIntoView({ behavior: "smooth" });
  }, [events.length]);

  const emailEvents = events.filter((e): e is Extract<EventLine, { type: "email" }> => e.type === "email");

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      <header className="flex items-start justify-between">
        <div>
          <Link href="/dashboard/emails" className="text-sm text-fg-muted hover:text-fg">
            ← Back to emails
          </Link>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">
            Run #{runId}
          </h1>
          <p className="mt-1 text-sm text-fg-muted">
            {run?.mode ?? "—"} · started{" "}
            {run?.started_at
              ? new Date(run.started_at).toLocaleString()
              : "—"}
          </p>
        </div>
        {run && (
          <span
            className={cn(
              "rounded-full px-3 py-1 text-xs font-medium",
              STATUS_TINT[run.status] ?? STATUS_TINT.pending,
            )}
          >
            {run.status}
          </span>
        )}
      </header>

      <section className="grid grid-cols-3 gap-4">
        <Stat label="Total" value={run?.total ?? 0} />
        <Stat label="Rows written" value={run?.written ?? 0} />
        <Stat
          label="Stream"
          value={
            streamState === "open"
              ? "live"
              : streamState === "connecting"
                ? "connecting"
                : "closed"
          }
        />
      </section>

      {run?.error && (
        <ErrorState
          title="Run failed"
          message={run.error}
          back={{ label: "← Back to emails", href: "/dashboard/emails" }}
        />
      )}

      <section>
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-fg-muted">
          Email timeline
        </h2>
        <div className="space-y-2">
          {emailEvents.length === 0 && streamState !== "closed" && (
            <EmptyState
              title="Waiting for events…"
              hint="The pipeline starts in a moment."
            />
          )}
          {emailEvents.length === 0 &&
            streamState === "closed" &&
            !run?.error && (
              <EmptyState
                title="No emails matched"
                hint="Try a different date range or mode."
              />
            )}
          {emailEvents.map((e, i) => (
            <div
              key={`${e.gmail_id}-${i}`}
              className="flex items-center justify-between rounded-md border border-border bg-surface px-4 py-3"
            >
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-fg">
                  {e.subject ?? e.gmail_id}
                </p>
                {e.error && (
                  <p className="mt-0.5 text-xs text-danger">{e.error}</p>
                )}
              </div>
              <div className="ml-4 flex items-center gap-3 text-xs text-fg-muted">
                {e.category && (
                  <span className="rounded-full bg-surface-2 px-2 py-0.5">
                    {e.category}
                  </span>
                )}
                <span>+{e.rows_written ?? 0}</span>
              </div>
            </div>
          ))}
          <div ref={listEnd} />
        </div>
      </section>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-lg border border-border bg-surface p-5">
      <p className="text-xs uppercase tracking-wide text-fg-muted">{label}</p>
      <p className="mt-2 text-2xl font-semibold text-fg">{value}</p>
    </div>
  );
}
