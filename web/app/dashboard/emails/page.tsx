"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api, type ClassifiedEmail } from "@/lib/api";
import { cn } from "@/lib/cn";
import {
  EmptyState,
  ErrorState,
  LoadingBlock,
} from "@/components/dashboard/states";

const CATEGORIES = [
  "Job Alerts",
  "Job Applications",
  "Subscriptions",
  "E-Invoices",
  "Travel Bookings",
  "Others",
] as const;

const CATEGORY_TINT: Record<string, string> = {
  "Job Alerts": "tint-job-alerts",
  "Job Applications": "tint-job-applications",
  Subscriptions: "tint-subscriptions",
  "E-Invoices": "tint-e-invoices",
  "Travel Bookings": "tint-travel-bookings",
  Others: "tint-others",
};

const PAGE_SIZE = 50;

export default function EmailsPage() {
  const [category, setCategory] = useState<string>("");
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<ClassifiedEmail[] | null>(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [refreshing, setRefreshing] = useState(false);
  const [refreshErr, setRefreshErr] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [qDebounced, setQDebounced] = useState("");
  const [sender, setSender] = useState("");
  const [senderDebounced, setSenderDebounced] = useState("");
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [marking, setMarking] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    const t = setTimeout(() => setQDebounced(q), 300);
    return () => clearTimeout(t);
  }, [q]);

  useEffect(() => {
    const t = setTimeout(() => setSenderDebounced(sender), 300);
    return () => clearTimeout(t);
  }, [sender]);

  useEffect(() => {
    let cancelled = false;
    api
      .listEmails({
        category: category || undefined,
        q: qDebounced || undefined,
        sender: senderDebounced || undefined,
        read: unreadOnly ? false : undefined,
        from: from || undefined,
        to: to || undefined,
        limit: PAGE_SIZE,
        offset,
      })
      .then((p) => {
        if (cancelled) return;
        setItems(p.items);
        setTotal(p.total);
        setError(null);
      })
      .catch((e) => {
        if (!cancelled)
          setError(e instanceof Error ? e.message : "Load failed");
      });
    return () => {
      cancelled = true;
    };
  }, [
    category,
    offset,
    refreshKey,
    qDebounced,
    senderDebounced,
    unreadOnly,
    from,
    to,
  ]);

  function retry() {
    setItems(null);
    setError(null);
    setRefreshKey((k) => k + 1);
  }

  async function onMarkAllRead() {
    setMarking(true);
    try {
      await api.markAllEmailsRead({
        category: category || undefined,
        q: qDebounced || undefined,
        sender: senderDebounced || undefined,
        from: from || undefined,
        to: to || undefined,
      });
      setRefreshKey((k) => k + 1);
    } finally {
      setMarking(false);
    }
  }

  function clearFilters() {
    setQ("");
    setSender("");
    setUnreadOnly(false);
    setFrom("");
    setTo("");
    setOffset(0);
  }

  async function onRefresh() {
    abortRef.current?.abort();
    const ac = new AbortController();
    abortRef.current = ac;
    setRefreshing(true);
    setRefreshErr(null);
    try {
      const run = await api.createRun({ mode: "unread" });
      while (!ac.signal.aborted) {
        await new Promise((r) => setTimeout(r, 2000));
        if (ac.signal.aborted) break;
        const r = await api.getRun(run.id);
        if (r.status === "success" || r.status === "error") {
          if (r.status === "error" && !ac.signal.aborted) {
            setRefreshErr(r.error ?? "Run failed");
          }
          break;
        }
      }
      if (!ac.signal.aborted) setRefreshKey((k) => k + 1);
    } catch (e: unknown) {
      if (!ac.signal.aborted) {
        setRefreshErr(e instanceof Error ? e.message : "Refresh failed");
      }
    } finally {
      if (!ac.signal.aborted) setRefreshing(false);
    }
  }

  const loading = items === null && error === null;

  const pageFrom = total === 0 ? 0 : offset + 1;
  const pageTo = Math.min(offset + PAGE_SIZE, total);

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header className="flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight text-fg">Emails</h1>
          <p className="mt-1 text-sm text-fg-muted">
            Every email that has been classified, across all runs.
          </p>
          {refreshErr && (
            <p className="mt-2 text-sm text-danger">{refreshErr}</p>
          )}
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={onRefresh}
            disabled={refreshing}
            className="rounded-full border border-border px-4 py-2 text-sm font-medium text-fg transition-colors hover:bg-surface-2 disabled:opacity-40"
          >
            {refreshing ? "Refreshing…" : "↻ Refresh"}
          </button>
          <Link
            href="/dashboard/drafts"
            className="rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover"
          >
            + Compose with AI
          </Link>
        </div>
      </header>

      <div className="space-y-3 rounded-lg border border-border bg-surface p-4">
        <input
          type="search"
          placeholder="Search subject, sender, summary…"
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setOffset(0);
          }}
          className="w-full rounded-md border border-border bg-surface-2 px-3 py-2 text-sm text-fg placeholder:text-fg-muted focus:outline-none focus:ring-1 focus:ring-primary"
        />
        <div className="flex flex-wrap items-center gap-3">
          <input
            type="text"
            placeholder="Sender filter"
            value={sender}
            onChange={(e) => {
              setSender(e.target.value);
              setOffset(0);
            }}
            className="min-w-[180px] flex-1 rounded-md border border-border bg-surface-2 px-3 py-2 text-sm text-fg placeholder:text-fg-muted"
          />
          <input
            type="date"
            value={from}
            onChange={(e) => {
              setFrom(e.target.value);
              setOffset(0);
            }}
            className="rounded-md border border-border bg-surface-2 px-3 py-2 text-sm text-fg"
          />
          <span className="text-xs text-fg-muted">to</span>
          <input
            type="date"
            value={to}
            onChange={(e) => {
              setTo(e.target.value);
              setOffset(0);
            }}
            className="rounded-md border border-border bg-surface-2 px-3 py-2 text-sm text-fg"
          />
          <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-fg">
            <input
              type="checkbox"
              checked={unreadOnly}
              onChange={(e) => {
                setUnreadOnly(e.target.checked);
                setOffset(0);
              }}
              className="h-4 w-4 accent-primary"
            />
            Unread only
          </label>
          {(q || sender || unreadOnly || from || to) && (
            <button
              onClick={clearFilters}
              className="text-xs text-fg-muted underline hover:text-fg"
            >
              Clear
            </button>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <FilterChip
          active={category === ""}
          onClick={() => {
            setCategory("");
            setOffset(0);
          }}
        >
          All
        </FilterChip>
        {CATEGORIES.map((c) => (
          <FilterChip
            key={c}
            active={category === c}
            onClick={() => {
              setCategory(c);
              setOffset(0);
            }}
          >
            {c}
          </FilterChip>
        ))}
        {items && items.some((e) => e.read_at === null) && (
          <button
            onClick={onMarkAllRead}
            disabled={marking}
            className="ml-auto rounded-full border border-border px-3 py-1 text-xs font-medium text-fg-muted transition-colors hover:bg-surface-2 hover:text-fg disabled:opacity-40"
          >
            {marking ? "Marking…" : "Mark all read"}
          </button>
        )}
      </div>

      {error && <ErrorState message={error} onRetry={retry} />}

      {loading && <LoadingBlock rows={6} />}

      {!loading && !error && items && items.length === 0 && (
        <EmptyState
          title="No emails yet"
          hint="Trigger a run from the overview to populate this list."
          action={{ label: "Go to overview", href: "/dashboard" }}
        />
      )}

      {!loading && !error && items && items.length > 0 && (
        <div className="divide-y divide-border overflow-hidden rounded-lg border border-border bg-surface">
          {items.map((e) => (
            <Link
              key={e.id}
              href={`/dashboard/emails/${e.id}`}
              className="block px-5 py-4 transition-colors hover:bg-surface-2"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <p
                    className={cn(
                      "truncate text-sm text-fg",
                      e.read_at === null ? "font-semibold" : "font-normal",
                    )}
                  >
                    {e.read_at === null && (
                      <span className="mr-1.5 text-primary">●</span>
                    )}
                    {e.subject ?? e.gmail_id}
                  </p>
                  <p className="mt-1 line-clamp-2 text-sm text-fg-muted">
                    {e.snippet ??
                      (e.summary ? e.summary.slice(0, 180) : e.sender ?? "—")}
                  </p>
                  {e.error && (
                    <p className="mt-1 truncate text-xs text-danger">
                      {e.error}
                    </p>
                  )}
                </div>
                <div className="flex shrink-0 flex-col items-end gap-1 text-xs text-fg-muted">
                  {e.category && (
                    <span
                      className={cn(
                        "rounded-full px-2 py-0.5 font-medium",
                        CATEGORY_TINT[e.category] ?? "tint-others",
                      )}
                    >
                      {e.category}
                    </span>
                  )}
                  <span className="truncate max-w-[200px]">
                    {e.sender ?? "—"}
                  </span>
                  <time>{new Date(e.classified_at).toLocaleDateString()}</time>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}

      <div className="flex items-center justify-between text-sm text-fg-muted">
        <span>
          {pageFrom}–{pageTo} of {total}
        </span>
        <div className="flex gap-2">
          <button
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
            className="rounded-md border border-border px-3 py-1.5 text-sm transition-colors hover:bg-surface-2 disabled:opacity-40"
          >
            Previous
          </button>
          <button
            disabled={offset + PAGE_SIZE >= total}
            onClick={() => setOffset(offset + PAGE_SIZE)}
            className="rounded-md border border-border px-3 py-1.5 text-sm transition-colors hover:bg-surface-2 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}

function FilterChip({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "rounded-full border px-3 py-1 text-xs font-medium transition-colors",
        active
          ? "border-primary bg-primary text-primary-fg"
          : "border-border text-fg-muted hover:bg-surface-2",
      )}
    >
      {children}
    </button>
  );
}
