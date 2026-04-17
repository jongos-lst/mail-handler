"use client";

import { useEffect, useState } from "react";
import { api, ApiError, type Me } from "@/lib/api";
import { Sidebar } from "@/components/dashboard/sidebar";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const [me, setMe] = useState<Me | null>(null);
  const [state, setState] = useState<"loading" | "ok" | "unauth">("loading");

  useEffect(() => {
    api
      .me()
      .then((m) => {
        setMe(m);
        setState("ok");
      })
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) {
          window.location.href = api.loginUrl();
        } else {
          setState("unauth");
        }
      });
  }, []);

  if (state === "loading") {
    return (
      <div className="flex h-screen items-center justify-center text-sm text-fg-muted">
        Loading…
      </div>
    );
  }
  if (state !== "ok" || !me) {
    return (
      <div className="flex h-screen items-center justify-center text-sm text-fg-muted">
        Could not reach API. Is the backend running?
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-surface-2">
      <Sidebar me={me} />
      <main className="flex-1 overflow-y-auto px-10 py-10">{children}</main>
    </div>
  );
}
