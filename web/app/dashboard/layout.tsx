"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { api, ApiError, type Me, type Settings } from "@/lib/api";
import { Sidebar } from "@/components/dashboard/sidebar";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const [me, setMe] = useState<Me | null>(null);
  const [, setSettings] = useState<Settings | null>(null);
  const [state, setState] = useState<"loading" | "ok" | "unauth">("loading");

  useEffect(() => {
    Promise.all([api.me(), api.getSettings().catch(() => null)])
      .then(([m, s]) => {
        setMe(m);
        setSettings(s);
        setState("ok");
        const ready = s !== null && s.has_api_key && !!s.sheet_id;
        if (!ready && pathname !== "/dashboard/onboarding") {
          router.replace("/dashboard/onboarding");
        } else if (ready && pathname === "/dashboard/onboarding") {
          router.replace("/dashboard");
        }
      })
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) {
          window.location.href = api.loginUrl();
        } else {
          setState("unauth");
        }
      });
  }, [pathname, router]);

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
