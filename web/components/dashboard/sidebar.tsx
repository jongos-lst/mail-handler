"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/cn";
import { api, type Me } from "@/lib/api";

const NAV = [
  { href: "/dashboard", label: "Overview" },
  { href: "/dashboard/emails", label: "Emails" },
  { href: "/dashboard/drafts", label: "Drafts" },
  { href: "/dashboard/settings", label: "Settings" },
];

export function Sidebar({ me }: { me: Me }) {
  const pathname = usePathname();

  async function onLogout() {
    try {
      await api.logout();
    } finally {
      window.location.href = "/";
    }
  }

  return (
    <aside className="flex h-screen w-60 flex-col border-r border-border bg-surface px-4 py-6">
      <Link href="/" className="mb-10 text-base font-semibold tracking-tight text-fg">
        Mail Handler
      </Link>

      <nav className="flex flex-col gap-1">
        {NAV.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "rounded-lg px-3 py-2 text-sm transition-colors",
                active
                  ? "bg-primary/10 text-primary"
                  : "text-fg-muted hover:bg-surface-2 hover:text-fg",
              )}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto flex items-center gap-3 border-t border-border pt-4">
        {me.picture ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={me.picture}
            alt=""
            className="h-9 w-9 rounded-full"
          />
        ) : (
          <div className="h-9 w-9 rounded-full bg-surface-2" />
        )}
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium text-fg">{me.name ?? me.email}</p>
          <button
            onClick={onLogout}
            className="text-xs text-fg-muted hover:text-fg"
          >
            Sign out
          </button>
        </div>
      </div>
    </aside>
  );
}
