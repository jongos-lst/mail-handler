"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";

export function LoadingBlock({
  rows = 3,
  className,
}: {
  rows?: number;
  className?: string;
}) {
  return (
    <div
      className={cn("space-y-2", className)}
      aria-busy="true"
      aria-live="polite"
    >
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-12 animate-pulse rounded-md border border-border bg-surface"
        />
      ))}
    </div>
  );
}

type EmptyAction =
  | { label: string; href: string; onClick?: never }
  | { label: string; onClick: () => void; href?: never };

export function EmptyState({
  title,
  hint,
  action,
}: {
  title: string;
  hint?: string;
  action?: EmptyAction;
}) {
  return (
    <div className="rounded-lg border border-border bg-surface p-8 text-center">
      <p className="text-sm font-medium text-fg">{title}</p>
      {hint && <p className="mt-1 text-sm text-fg-muted">{hint}</p>}
      {action &&
        (action.href ? (
          <Link
            href={action.href}
            className="mt-4 inline-block rounded-full bg-primary px-5 py-2 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover"
          >
            {action.label}
          </Link>
        ) : (
          <button
            onClick={action.onClick}
            className="mt-4 rounded-full bg-primary px-5 py-2 text-sm font-medium text-primary-fg transition-colors hover:bg-primary-hover"
          >
            {action.label}
          </button>
        ))}
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
  back,
}: {
  title?: string;
  message?: string;
  onRetry?: () => void;
  back?: { label: string; href: string };
}) {
  return (
    <div className="rounded-lg border border-danger bg-[rgba(255,69,58,0.08)] p-5">
      <p className="text-sm font-medium text-danger">{title}</p>
      {message && <p className="mt-1 text-sm text-danger/80">{message}</p>}
      {(onRetry || back) && (
        <div className="mt-3 flex gap-3">
          {onRetry && (
            <button
              onClick={onRetry}
              className="rounded-full border border-danger px-4 py-1.5 text-xs font-medium text-danger transition-colors hover:bg-[rgba(255,69,58,0.12)]"
            >
              Retry
            </button>
          )}
          {back && (
            <Link
              href={back.href}
              className="rounded-full border border-border px-4 py-1.5 text-xs font-medium text-fg transition-colors hover:bg-surface-2"
            >
              {back.label}
            </Link>
          )}
        </div>
      )}
    </div>
  );
}
