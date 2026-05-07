import { redirect } from "next/navigation";

// /dashboard now redirects to /dashboard/emails — the inbox classification view
// is the actual product surface; the old Overview page was a debug/admin
// stand-in that just listed runs. Existing links to /dashboard still work via
// the redirect, so no caller updates are required.
export default function DashboardPage(): never {
  redirect("/dashboard/emails");
}
