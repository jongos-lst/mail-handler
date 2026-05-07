"use client";

import { Suspense, useEffect, useRef } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { auth } from "@/lib/api";

// Next.js 16 requires `useSearchParams` to live inside a Suspense boundary
// or the static prerender bails. The boundary also lets the loading state
// render while the search params hydrate.
export default function AuthCompletePage() {
  return (
    <Suspense fallback={<Pending />}>
      <Capture />
    </Suspense>
  );
}

function Pending() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-bg text-fg-muted">
      <p className="text-sm">Signing you in…</p>
    </main>
  );
}

function Capture() {
  const router = useRouter();
  const params = useSearchParams();
  const ran = useRef(false);

  useEffect(() => {
    // React strict mode runs effects twice in dev; guard so we don't
    // double-store or double-redirect.
    if (ran.current) return;
    ran.current = true;

    const token = params.get("token");
    if (!token) {
      router.replace("/?err=missing_token");
      return;
    }
    auth.set(token);

    // Replace so the token doesn't linger in browser history.
    router.replace("/dashboard");
  }, [params, router]);

  return <Pending />;
}
