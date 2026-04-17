"use client";

import { FormEvent, useEffect, useState } from "react";
import { api, type Settings, type SettingsUpdate } from "@/lib/api";
import { ErrorState, LoadingBlock } from "@/components/dashboard/states";

const PROVIDERS = [
  { id: "groq", label: "Groq (recommended)" },
  { id: "ollama", label: "Ollama Cloud" },
  { id: "gemini", label: "Google Gemini" },
  { id: "openrouter", label: "OpenRouter" },
] as const;

export default function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [loadState, setLoadState] = useState<"loading" | "ok" | "error">(
    "loading",
  );
  const [loadErr, setLoadErr] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [initializing, setInitializing] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    api
      .getSettings()
      .then((s) => {
        if (cancelled) return;
        setSettings(s);
        setLoadState("ok");
      })
      .catch((e: unknown) => {
        if (cancelled) return;
        setLoadErr(e instanceof Error ? e.message : "Load failed");
        setLoadState("error");
      });
    return () => {
      cancelled = true;
    };
  }, [refreshKey]);

  function retry() {
    setLoadState("loading");
    setLoadErr(null);
    setRefreshKey((k) => k + 1);
  }

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    setErr(null);
    const form = new FormData(e.currentTarget);
    const body: SettingsUpdate = {
      llm_provider: form.get("llm_provider") as SettingsUpdate["llm_provider"],
      llm_model: (form.get("llm_model") as string) || null,
      sheet_url: (form.get("sheet_url") as string) || null,
      schedule_cron: (form.get("schedule_cron") as string) || null,
      pipeline_throttle_s: Number(form.get("pipeline_throttle_s") || 10),
    };
    const key = (form.get("llm_api_key") as string) || "";
    if (key.trim()) body.llm_api_key = key.trim();

    try {
      const next = await api.updateSettings(body);
      setSettings(next);
      setMsg("Saved.");
      (e.currentTarget.elements.namedItem("llm_api_key") as HTMLInputElement).value = "";
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  async function onInitializeSheet() {
    setInitializing(true);
    setMsg(null);
    setErr(null);
    try {
      const r = await api.initializeSheet();
      setMsg(
        r.created.length > 0
          ? `Added tabs: ${r.created.join(", ")}`
          : "Sheet already has all required tabs.",
      );
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "Initialization failed");
    } finally {
      setInitializing(false);
    }
  }

  if (loadState === "loading") {
    return (
      <div className="mx-auto max-w-2xl">
        <LoadingBlock rows={6} />
      </div>
    );
  }
  if (loadState === "error" || !settings) {
    return (
      <div className="mx-auto max-w-2xl">
        <ErrorState
          title="Could not load settings"
          message={loadErr ?? undefined}
          onRetry={retry}
        />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-8">
      <header>
        <h1 className="text-3xl font-semibold tracking-tight text-fg">Settings</h1>
        <p className="mt-1 text-sm text-fg-muted">
          Pick your LLM, paste your destination sheet, and set the run schedule.
        </p>
      </header>

      <form onSubmit={onSubmit} className="space-y-6 rounded-lg border border-border bg-surface p-6">
        <Field label="LLM provider">
          <select
            name="llm_provider"
            defaultValue={settings.llm_provider}
            className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
          >
            {PROVIDERS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
        </Field>

        <Field label="Model" hint="e.g. llama-3.3-70b-versatile, gemini-2.5-flash, minimax-m2.7:cloud">
          <input
            name="llm_model"
            defaultValue={settings.llm_model ?? ""}
            className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
          />
        </Field>

        <Field
          label="API key"
          hint={
            settings.has_api_key
              ? "A key is saved (not shown). Paste a new one to replace it."
              : "Required before running the pipeline."
          }
        >
          <input
            name="llm_api_key"
            type="password"
            placeholder={settings.has_api_key ? "•••••••• (unchanged)" : "gsk_..."}
            autoComplete="off"
            className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
          />
        </Field>

        <Field label="Destination Google Sheet URL">
          <input
            name="sheet_url"
            defaultValue={
              settings.sheet_id
                ? `https://docs.google.com/spreadsheets/d/${settings.sheet_id}/edit`
                : ""
            }
            placeholder="https://docs.google.com/spreadsheets/d/…/edit"
            className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
          />
        </Field>

        <div className="grid grid-cols-2 gap-4">
          <Field label="Schedule (cron, UTC)" hint="e.g. 0 * * * * → hourly">
            <input
              name="schedule_cron"
              defaultValue={settings.schedule_cron ?? ""}
              placeholder="leave empty to disable"
              className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
            />
          </Field>
          <Field label="Throttle between calls (sec)">
            <input
              name="pipeline_throttle_s"
              type="number"
              step="0.5"
              min="0"
              defaultValue={settings.pipeline_throttle_s}
              className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
            />
          </Field>
        </div>

        <div className="flex items-center gap-4 pt-2">
          <button
            type="submit"
            disabled={saving}
            className="rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover disabled:opacity-40"
          >
            {saving ? "Saving…" : "Save"}
          </button>
          {msg && <span className="text-sm text-success">{msg}</span>}
          {err && <span className="text-sm text-danger">{err}</span>}
        </div>
      </form>

      <div className="rounded-lg border border-border bg-surface p-6">
        <h2 className="text-sm font-semibold text-fg">Initialize sheet tabs</h2>
        <p className="mt-1 text-sm text-fg-muted">
          Adds the six required tabs (Job Alerts, Subscriptions, E-Invoices, …) to
          your sheet if they are missing.
        </p>
        <button
          onClick={onInitializeSheet}
          disabled={initializing || !settings.sheet_id}
          className="mt-4 rounded-full border border-border px-5 py-2 text-sm font-medium text-fg transition-colors hover:bg-surface-2 disabled:opacity-40"
        >
          {initializing ? "Creating…" : "Create missing tabs"}
        </button>
      </div>
    </div>
  );
}

function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-medium text-fg">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-fg-muted">{hint}</span>}
    </label>
  );
}
