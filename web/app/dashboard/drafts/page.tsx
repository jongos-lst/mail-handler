"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { api, type ClassifiedEmail, type Draft } from "@/lib/api";
import { cn } from "@/lib/cn";
import { EmptyState, ErrorState } from "@/components/dashboard/states";

const TONES = ["friendly", "formal", "terse", "enthusiastic"] as const;

export default function DraftsPage() {
  return (
    <Suspense fallback={<p className="text-sm text-fg-muted">Loading…</p>}>
      <DraftsInner />
    </Suspense>
  );
}

function DraftsInner() {
  const router = useRouter();
  const params = useSearchParams();
  const draftId = params.get("draft");

  const [tone, setTone] = useState<string>("friendly");
  const [prompt, setPrompt] = useState<string>("");
  const [replyTo, setReplyTo] = useState<string>("");
  const [recentEmails, setRecentEmails] = useState<ClassifiedEmail[]>([]);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Load recent emails for the reply picker.
  useEffect(() => {
    api
      .listEmails({ limit: 20 })
      .then((p) => setRecentEmails(p.items))
      .catch(() => {});
  }, []);

  // Load draft + start polling when ?draft=ID is set.
  useEffect(() => {
    if (!draftId) return;
    const id = Number(draftId);
    let cancelled = false;

    async function tick() {
      try {
        const d = await api.getDraft(id);
        if (cancelled) return;
        setDraft(d);
        if (d.status !== "pending" && pollRef.current) {
          clearInterval(pollRef.current);
          pollRef.current = null;
        }
        if (d.tone) setTone(d.tone);
        if (d.prompt) setPrompt(d.prompt);
        if (d.reply_to_email_id != null) setReplyTo(String(d.reply_to_email_id));
      } catch (e: unknown) {
        if (!cancelled)
          setError(e instanceof Error ? e.message : "Could not load draft");
      }
    }

    tick();
    pollRef.current = setInterval(tick, 1500);
    return () => {
      cancelled = true;
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
  }, [draftId]);

  async function generate() {
    setBusy(true);
    setError(null);
    setSavedMsg(null);
    try {
      const d = await api.createDraft({
        tone,
        prompt: prompt.trim(),
        reply_to_email_id: replyTo ? Number(replyTo) : null,
      });
      router.push(`/dashboard/drafts?draft=${d.id}`);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Generate failed");
    } finally {
      setBusy(false);
    }
  }

  async function saveToGmail() {
    if (!draft) return;
    setBusy(true);
    setError(null);
    setSavedMsg(null);
    try {
      const updated = await api.saveDraftToGmail(draft.id);
      setDraft(updated);
      setSavedMsg("Saved to Gmail drafts.");
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setBusy(false);
    }
  }

  function regenerate() {
    if (!draft) return;
    setDraft(null);
    setSavedMsg(null);
    router.push("/dashboard/drafts");
    // Keep tone/prompt/replyTo in state so the user can tweak and resubmit.
  }

  const status = draft?.status;
  const isReply = Boolean(replyTo);

  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <header>
        <h1 className="text-3xl font-semibold tracking-tight text-fg">
          AI Compose
        </h1>
        <p className="mt-1 text-sm text-fg-muted">
          Generate a reply or a brand-new email. Review, then save as a Gmail
          draft.
        </p>
      </header>

      <section className="space-y-5 rounded-lg border border-border bg-surface p-6">
        <div>
          <label className="mb-2 block text-sm font-medium text-fg">Tone</label>
          <div className="flex flex-wrap gap-2">
            {TONES.map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTone(t)}
                className={cn(
                  "rounded-full border px-3 py-1 text-xs font-medium transition-colors",
                  tone === t
                    ? "border-primary bg-primary text-primary-fg"
                    : "border-border text-fg-muted hover:bg-surface-2",
                )}
              >
                {t}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label
            htmlFor="replyTo"
            className="mb-2 block text-sm font-medium text-fg"
          >
            Reply to (optional)
          </label>
          <select
            id="replyTo"
            value={replyTo}
            onChange={(e) => setReplyTo(e.target.value)}
            className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
          >
            <option value="">— Brand-new email —</option>
            {recentEmails.map((e) => (
              <option key={e.id} value={e.id}>
                #{e.id} · {e.subject ?? e.gmail_id}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="prompt"
            className="mb-2 block text-sm font-medium text-fg"
          >
            What do you want to say?
          </label>
          <textarea
            id="prompt"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            rows={4}
            placeholder="Ask for an invoice breakdown by project."
            className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
          />
        </div>

        <div className="flex items-center gap-4">
          <button
            onClick={generate}
            disabled={busy || !prompt.trim() || status === "pending"}
            className="rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover disabled:opacity-40"
          >
            {status === "pending"
              ? "Generating…"
              : draftId
                ? "Regenerate"
                : "Generate draft"}
          </button>
          {status && (
            <span className="text-sm text-fg-muted">
              status:{" "}
              <span
                className={cn(
                  "font-medium",
                  status === "ready" && "text-success",
                  status === "error" && "text-danger",
                  status === "saved" && "text-primary",
                )}
              >
                {status}
              </span>
            </span>
          )}
        </div>

        {error && <p className="text-sm text-danger">{error}</p>}
        {savedMsg && <p className="text-sm text-success">{savedMsg}</p>}
      </section>

      {draft && (status === "ready" || status === "saved") && (
        <section className="space-y-4 rounded-lg border border-border bg-surface p-6">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-fg-muted">
            Preview
          </h2>
          <div className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
            {draft.to_address && (
              <>
                <span className="text-fg-muted">To:</span>
                <span className="text-fg">{draft.to_address}</span>
              </>
            )}
            <span className="text-fg-muted">Subject:</span>
            <span className="text-fg">{draft.subject ?? "—"}</span>
          </div>
          <pre className="whitespace-pre-wrap rounded-md border border-border bg-surface-2 p-4 text-sm text-fg">
            {draft.body}
          </pre>
          <div className="flex flex-wrap gap-3">
            <button
              onClick={saveToGmail}
              disabled={busy || status === "saved"}
              className="rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover disabled:opacity-40"
            >
              {status === "saved" ? "Saved ✓" : "Save to Gmail drafts"}
            </button>
            <button
              onClick={regenerate}
              disabled={busy}
              className="rounded-full border border-border px-5 py-2.5 text-sm font-medium text-fg transition-colors hover:bg-surface-2 disabled:opacity-40"
            >
              Edit prompt{isReply ? " & regenerate" : ""}
            </button>
            {draft.gmail_draft_id && (
              <a
                href="https://mail.google.com/mail/u/0/#drafts"
                target="_blank"
                rel="noreferrer"
                className="rounded-full border border-border px-5 py-2.5 text-sm font-medium text-fg transition-colors hover:bg-surface-2"
              >
                Open Gmail drafts
              </a>
            )}
          </div>
        </section>
      )}

      {draft && status === "error" && (
        <ErrorState
          title="Draft generation failed"
          message={draft.error ?? undefined}
          onRetry={regenerate}
        />
      )}

      {!draft && !draftId && (
        <EmptyState
          title="No draft yet"
          hint="Pick a tone and describe what you want to say, then hit Generate."
        />
      )}
    </div>
  );
}
