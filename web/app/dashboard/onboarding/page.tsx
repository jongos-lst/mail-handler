"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api, type Settings, type SettingsUpdate } from "@/lib/api";
import { ErrorState } from "@/components/dashboard/states";
import { cn } from "@/lib/cn";

const PROVIDERS = [
  { id: "groq", label: "Groq (recommended)" },
  { id: "ollama", label: "Ollama Cloud" },
  { id: "gemini", label: "Google Gemini" },
  { id: "openrouter", label: "OpenRouter" },
] as const;

const PROVIDER_LINKS: Record<string, string> = {
  groq: "https://console.groq.com/keys",
  ollama: "https://ollama.com/settings/keys",
  gemini: "https://aistudio.google.com/app/apikey",
  openrouter: "https://openrouter.ai/keys",
};

type Step = 1 | 2 | 3;

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState<Step>(1);
  const [settings, setSettings] = useState<Settings | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .getSettings()
      .then((s) => {
        if (cancelled) return;
        setSettings(s);
        if (s.has_api_key && s.sheet_id) {
          router.replace("/dashboard");
          return;
        }
        if (s.has_api_key && !s.sheet_id) setStep(2);
        setLoading(false);
      })
      .catch((e: unknown) => {
        if (cancelled) return;
        setErr(e instanceof Error ? e.message : "Could not load settings");
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [router]);

  async function onStep1(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setErr(null);
    const form = new FormData(e.currentTarget);
    const body: SettingsUpdate = {
      llm_provider: form.get("llm_provider") as SettingsUpdate["llm_provider"],
      llm_model: (form.get("llm_model") as string) || null,
    };
    const key = (form.get("llm_api_key") as string) || "";
    if (key.trim()) body.llm_api_key = key.trim();

    try {
      const next = await api.updateSettings(body);
      setSettings(next);
      setStep(2);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "Save failed");
    } finally {
      setBusy(false);
    }
  }

  async function onStep2(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setErr(null);
    const form = new FormData(e.currentTarget);
    const sheet_url = (form.get("sheet_url") as string).trim();

    try {
      const next = await api.updateSettings({ sheet_url });
      setSettings(next);
      await api.initializeSheet();
      setStep(3);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "Sheet setup failed");
    } finally {
      setBusy(false);
    }
  }

  async function onStep3Run() {
    setBusy(true);
    setErr(null);
    try {
      const run = await api.createRun({ mode: "unread" });
      router.push(`/dashboard/runs/${run.id}`);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "Could not start run");
      setBusy(false);
    }
  }

  if (loading) {
    return <p className="mx-auto max-w-2xl text-sm text-fg-muted">Loading…</p>;
  }

  return (
    <div className="mx-auto max-w-2xl space-y-8">
      <header>
        <h1 className="text-3xl font-semibold tracking-tight text-fg">
          Welcome to Mail Handler
        </h1>
        <p className="mt-1 text-sm text-fg-muted">
          3 steps to your first classified inbox.
        </p>
      </header>

      <Stepper step={step} />

      {err && <ErrorState message={err} onRetry={() => setErr(null)} />}

      {step === 1 && (
        <form
          onSubmit={onStep1}
          className="space-y-6 rounded-lg border border-border bg-surface p-6"
        >
          <div>
            <h2 className="text-sm font-semibold text-fg">
              Choose your LLM and paste a key
            </h2>
            <p className="mt-1 text-sm text-fg-muted">
              Pick any of four providers. Your key is encrypted at rest.
            </p>
          </div>

          <Field label="Provider">
            <select
              name="llm_provider"
              defaultValue={settings?.llm_provider ?? "groq"}
              className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
            >
              {PROVIDERS.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.label}
                </option>
              ))}
            </select>
          </Field>

          <Field
            label="Model"
            hint="e.g. llama-3.3-70b-versatile, gemini-2.5-flash"
          >
            <input
              name="llm_model"
              defaultValue={settings?.llm_model ?? ""}
              className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
            />
          </Field>

          <Field
            label="API key"
            hint={
              settings?.has_api_key
                ? "A key is already saved — paste a new one to replace it."
                : "Required to run the pipeline."
            }
          >
            <input
              name="llm_api_key"
              type="password"
              placeholder={
                settings?.has_api_key ? "•••••••• (unchanged)" : "gsk_..."
              }
              autoComplete="off"
              className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
            />
            <span className="mt-1 block text-xs text-fg-muted">
              Where to get one:{" "}
              {Object.entries(PROVIDER_LINKS).map(([id, href], i) => (
                <span key={id}>
                  {i > 0 && " · "}
                  <a
                    href={href}
                    target="_blank"
                    rel="noreferrer"
                    className="text-primary hover:underline"
                  >
                    {id}
                  </a>
                </span>
              ))}
            </span>
          </Field>

          <div className="flex items-center justify-between pt-2">
            <Link
              href="/dashboard/settings"
              className="text-sm text-fg-muted hover:text-fg"
            >
              Skip setup
            </Link>
            <button
              type="submit"
              disabled={busy}
              className="rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover disabled:opacity-40"
            >
              {busy ? "Saving…" : "Next →"}
            </button>
          </div>
        </form>
      )}

      {step === 2 && (
        <form
          onSubmit={onStep2}
          className="space-y-6 rounded-lg border border-border bg-surface p-6"
        >
          <div>
            <h2 className="text-sm font-semibold text-fg">
              Paste your destination Google Sheet
            </h2>
            <p className="mt-1 text-sm text-fg-muted">
              We&apos;ll add the six category tabs (Job Alerts, Subscriptions,
              …) automatically.
            </p>
          </div>

          <Field label="Sheet URL">
            <input
              name="sheet_url"
              type="url"
              required
              defaultValue={
                settings?.sheet_id
                  ? `https://docs.google.com/spreadsheets/d/${settings.sheet_id}/edit`
                  : ""
              }
              placeholder="https://docs.google.com/spreadsheets/d/…/edit"
              className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm"
            />
          </Field>

          <div className="flex items-center justify-between pt-2">
            <button
              type="button"
              onClick={() => setStep(1)}
              className="text-sm text-fg-muted hover:text-fg"
            >
              ← Back
            </button>
            <button
              type="submit"
              disabled={busy}
              className="rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover disabled:opacity-40"
            >
              {busy ? "Creating tabs…" : "Next →"}
            </button>
          </div>
        </form>
      )}

      {step === 3 && (
        <div className="space-y-6 rounded-lg border border-border bg-surface p-6">
          <div>
            <h2 className="text-sm font-semibold text-fg">
              You&apos;re ready to run
            </h2>
            <p className="mt-1 text-sm text-fg-muted">
              We&apos;ll classify your unread emails and drop rows into your
              sheet. Takes a minute.
            </p>
          </div>
          <div className="flex items-center justify-between pt-2">
            <button
              type="button"
              onClick={() => setStep(2)}
              className="text-sm text-fg-muted hover:text-fg"
            >
              ← Back
            </button>
            <button
              onClick={onStep3Run}
              disabled={busy}
              className="rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover disabled:opacity-40"
            >
              {busy ? "Starting…" : "Run unread now"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function Stepper({ step }: { step: Step }) {
  return (
    <div className="flex items-center gap-3 text-xs font-medium text-fg-muted">
      {[1, 2, 3].map((i) => (
        <div key={i} className="flex items-center gap-3">
          <span
            className={cn(
              "flex h-7 w-7 items-center justify-center rounded-full border",
              i < step && "border-primary bg-primary text-primary-fg",
              i === step && "border-primary text-primary",
              i > step && "border-border text-fg-muted",
            )}
          >
            {i}
          </span>
          {i < 3 && (
            <span
              className={cn(
                "h-px w-12",
                i < step ? "bg-primary" : "bg-border",
              )}
            />
          )}
        </div>
      ))}
      <span className="ml-2">Step {step} of 3</span>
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
