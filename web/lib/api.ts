/**
 * Typed client for the FastAPI backend.
 *
 * Uses fetch with `credentials: "include"` so the `mh_user_id` cookie set by
 * /auth/callback is sent on every request. Base URL comes from
 * NEXT_PUBLIC_API_URL (set in .env.local).
 */

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly body?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function isUnauth(e: unknown): boolean {
  return e instanceof ApiError && e.status === 401;
}

async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init.headers ?? {}),
    },
  });
  if (!res.ok) {
    let body: unknown = null;
    try {
      body = await res.json();
    } catch {
      /* ignore */
    }
    throw new ApiError(`${res.status} ${res.statusText}`, res.status, body);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

// ---------- Types mirroring api/routers/*.py response models ----------

export type Me = {
  id: number;
  email: string;
  name: string | null;
  picture: string | null;
};

export type Settings = {
  llm_provider: string;
  llm_model: string | null;
  sheet_id: string | null;
  pipeline_throttle_s: number;
  has_api_key: boolean;
};

export type SettingsUpdate = Partial<{
  llm_provider: "gemini" | "ollama" | "groq" | "openrouter";
  llm_model: string | null;
  llm_api_key: string | null;
  sheet_url: string | null;
  pipeline_throttle_s: number;
}>;

export type Run = {
  id: number;
  status: "pending" | "running" | "success" | "error";
  mode: "unread" | "date-range" | string;
  date_from: string | null;
  date_to: string | null;
  total: number | null;
  written: number | null;
  error: string | null;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
};

export type ClassifiedEmail = {
  id: number;
  run_id: number;
  gmail_id: string;
  subject: string | null;
  sender: string | null;
  date_received: string | null;
  category: string | null;
  summary: string | null;
  snippet: string | null;
  rows_written: number | null;
  error: string | null;
  read_at: string | null;
  classified_at: string;
};

export type EmailDetail = ClassifiedEmail & {
  body_excerpt: string | null;
  body_html: string | null;
};

export type EmailsPage = {
  items: ClassifiedEmail[];
  total: number;
  limit: number;
  offset: number;
};

export type DraftStatus = "pending" | "ready" | "saved" | "error";

export type Draft = {
  id: number;
  reply_to_email_id: number | null;
  tone: string;
  prompt: string;
  to_address: string | null;
  subject: string | null;
  body: string;
  status: DraftStatus;
  gmail_draft_id: string | null;
  gmail_thread_id: string | null;
  error: string | null;
  created_at: string;
  updated_at: string;
};

export type DraftCreate = {
  tone: string;
  prompt: string;
  reply_to_email_id?: number | null;
  to_address?: string | null;
};

// ---------- Endpoints ----------

export const api = {
  loginUrl: () => `${API_URL}/auth/login`,
  me: () => request<Me>("/auth/me"),
  logout: () => request<{ ok: boolean }>("/auth/logout", { method: "POST" }),

  getSettings: () => request<Settings>("/settings"),
  updateSettings: (body: SettingsUpdate) =>
    request<Settings>("/settings", {
      method: "PUT",
      body: JSON.stringify(body),
    }),

  listRuns: (limit = 20) => request<Run[]>(`/runs?limit=${limit}`),
  getRun: (id: number) => request<Run>(`/runs/${id}`),
  createRun: (body: { mode: "unread" | "date-range"; date_from?: string; date_to?: string }) =>
    request<Run>("/runs", { method: "POST", body: JSON.stringify(body) }),

  listEmails: (params: {
    category?: string;
    q?: string;
    sender?: string;
    read?: boolean;
    run_id?: number;
    limit?: number;
    offset?: number;
    from?: string;
    to?: string;
  } = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs}` : "";
    return request<EmailsPage>(`/emails${suffix}`);
  },

  markEmailRead: (id: number) =>
    request<void>(`/emails/${id}`, { method: "PATCH" }),

  markAllEmailsRead: (params: {
    category?: string;
    q?: string;
    sender?: string;
    from?: string;
    to?: string;
  } = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs}` : "";
    return request<{ updated: number }>(`/emails/mark-all-read${suffix}`, {
      method: "POST",
    });
  },

  initializeSheet: () =>
    request<{ created: string[]; existing: string[] }>("/sheets/initialize", {
      method: "POST",
    }),

  getEmail: (id: number) => request<EmailDetail>(`/emails/${id}`),

  listDrafts: (limit = 50) => request<Draft[]>(`/drafts?limit=${limit}`),
  getDraft: (id: number) => request<Draft>(`/drafts/${id}`),
  createDraft: (body: DraftCreate) =>
    request<Draft>("/drafts", { method: "POST", body: JSON.stringify(body) }),
  saveDraftToGmail: (id: number) =>
    request<Draft>(`/drafts/${id}/save`, { method: "POST" }),
};

export function runEventsUrl(runId: number) {
  return `${API_URL}/runs/${runId}/events`;
}
