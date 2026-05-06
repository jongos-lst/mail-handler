"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api, type ClassifiedEmail } from "@/lib/api";
import { cn } from "@/lib/cn";

type CommandItem =
  | { kind: "nav"; label: string; hint?: string; href: string; group: string }
  | { kind: "action"; label: string; hint?: string; onSelect: () => void; group: string }
  | { kind: "email"; label: string; hint?: string; href: string; group: string };

type StaticNav = Extract<CommandItem, { kind: "nav" }>;

const STATIC_COMMANDS: StaticNav[] = [
  { kind: "nav", label: "Emails", hint: "Inbox classification", href: "/dashboard/emails", group: "Go to" },
  { kind: "nav", label: "Drafts", hint: "AI compose", href: "/dashboard/drafts", group: "Go to" },
  { kind: "nav", label: "Settings", hint: "LLM, sheet, throttle", href: "/dashboard/settings", group: "Go to" },
];

const CATEGORY_FILTERS = [
  "Job Alerts",
  "Job Applications",
  "Subscriptions",
  "E-Invoices",
  "Travel Bookings",
  "Others",
];

export function CommandPalette() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [emails, setEmails] = useState<ClassifiedEmail[]>([]);
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);

  function openPalette() {
    setActive(0);
    setQuery("");
    setOpen(true);
  }

  function closePalette() {
    setQuery("");
    setOpen(false);
  }

  // Open with ⌘K / Ctrl+K, `?` opens, Esc closes (Esc handler also lives on
  // the input below for when focus is inside the dialog).
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const t = e.target as HTMLElement | null;
      const inField =
        t &&
        (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable);
      if ((e.metaKey || e.ctrlKey) && (e.key === "k" || e.key === "K")) {
        e.preventDefault();
        if (open) closePalette();
        else openPalette();
        return;
      }
      if (!open && !inField && e.key === "?") {
        e.preventDefault();
        openPalette();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  // Focus the input when the dialog mounts. DOM side effect only.
  useEffect(() => {
    if (open) requestAnimationFrame(() => inputRef.current?.focus());
  }, [open]);

  // Search emails as the user types (debounced).
  useEffect(() => {
    if (!open) return;
    const t = setTimeout(() => {
      const q = query.trim();
      if (!q) {
        api
          .listEmails({ limit: 8 })
          .then((p) => setEmails(p.items))
          .catch(() => setEmails([]));
        return;
      }
      api
        .listEmails({ q, limit: 8 })
        .then((p) => setEmails(p.items))
        .catch(() => setEmails([]));
    }, 200);
    return () => clearTimeout(t);
  }, [query, open]);

  const items = useMemo<CommandItem[]>(() => {
    const q = query.trim().toLowerCase();
    const navItems: CommandItem[] = STATIC_COMMANDS.filter(
      (c) => !q || c.label.toLowerCase().includes(q) || c.hint?.toLowerCase().includes(q),
    ).map((c) => ({ ...c }));

    const filterItems: CommandItem[] = CATEGORY_FILTERS.filter(
      (c) => !q || c.toLowerCase().includes(q),
    ).map((c) => ({
      kind: "nav",
      label: `Filter: ${c}`,
      hint: "Open Emails with category filter",
      href: `/dashboard/emails?category=${encodeURIComponent(c)}`,
      group: "Filters",
    }));

    const emailItems: CommandItem[] = emails.map((e) => ({
      kind: "email",
      label: e.subject ?? e.gmail_id,
      hint:
        (e.sender ? `${e.sender} · ` : "") +
        (e.category ?? "—") +
        (e.read_at == null ? " · unread" : ""),
      href: `/dashboard/emails/${e.id}`,
      group: "Emails",
    }));

    return [...navItems, ...filterItems, ...emailItems];
  }, [query, emails]);

  // Derive a clamped index instead of syncing it via effect — avoids the
  // setState-in-effect lint and stays in sync the moment items shrinks.
  const activeIdx = items.length === 0 ? 0 : Math.min(active, items.length - 1);

  function execute(idx: number) {
    const it = items[idx];
    if (!it) return;
    closePalette();
    if (it.kind === "action") {
      it.onSelect();
    } else {
      router.push(it.href);
    }
  }

  function onInputKey(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive((a) => Math.min(items.length - 1, a + 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((a) => Math.max(0, a - 1));
    } else if (e.key === "Enter") {
      e.preventDefault();
      execute(activeIdx);
    } else if (e.key === "Escape") {
      e.preventDefault();
      closePalette();
    }
  }

  if (!open) return null;

  // Group items by group label for visual grouping.
  const grouped: { group: string; items: { item: CommandItem; absoluteIdx: number }[] }[] = [];
  items.forEach((it, i) => {
    const last = grouped[grouped.length - 1];
    if (last && last.group === it.group) {
      last.items.push({ item: it, absoluteIdx: i });
    } else {
      grouped.push({ group: it.group, items: [{ item: it, absoluteIdx: i }] });
    }
  });

  return (
    <div
      role="dialog"
      aria-modal="true"
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/40 px-4 pt-[10vh] backdrop-blur-sm"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) closePalette();
      }}
    >
      <div className="w-full max-w-xl overflow-hidden rounded-xl border border-border bg-surface shadow-lg">
        <div className="flex items-center gap-2 border-b border-border px-4 py-3">
          <span className="text-fg-muted">⌘K</span>
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={onInputKey}
            placeholder="Search emails or jump to a page…"
            className="flex-1 bg-transparent text-sm text-fg outline-none placeholder:text-fg-muted"
          />
          <kbd className="hidden rounded border border-border bg-surface-2 px-1.5 py-0.5 text-[10px] text-fg-muted sm:inline">
            Esc
          </kbd>
        </div>

        <div className="max-h-[50vh] overflow-y-auto py-2">
          {items.length === 0 && (
            <p className="px-4 py-6 text-center text-sm text-fg-muted">
              No matches.
            </p>
          )}
          {grouped.map((g) => (
            <div key={g.group} className="mb-1">
              <p className="px-4 py-1 text-[10px] font-semibold uppercase tracking-wide text-fg-muted">
                {g.group}
              </p>
              {g.items.map(({ item, absoluteIdx }) => (
                <button
                  key={`${item.group}-${absoluteIdx}`}
                  onMouseEnter={() => setActive(absoluteIdx)}
                  onClick={() => execute(absoluteIdx)}
                  className={cn(
                    "flex w-full items-center justify-between gap-3 px-4 py-2 text-left text-sm transition-colors",
                    absoluteIdx === activeIdx ? "bg-surface-2" : "hover:bg-surface-2",
                  )}
                >
                  <span className="min-w-0 flex-1 truncate text-fg">
                    {item.label}
                  </span>
                  {item.hint && (
                    <span className="ml-3 truncate text-xs text-fg-muted">
                      {item.hint}
                    </span>
                  )}
                </button>
              ))}
            </div>
          ))}
        </div>

        <div className="border-t border-border bg-surface-2 px-4 py-2 text-[10px] text-fg-muted">
          <kbd className="rounded border border-border bg-surface px-1 py-0.5">↑</kbd>
          <kbd className="ml-1 rounded border border-border bg-surface px-1 py-0.5">↓</kbd>{" "}
          navigate ·{" "}
          <kbd className="rounded border border-border bg-surface px-1 py-0.5">↵</kbd>{" "}
          open ·{" "}
          <kbd className="rounded border border-border bg-surface px-1 py-0.5">Esc</kbd>{" "}
          close
        </div>
      </div>
    </div>
  );
}
