import raw from "@/shared/categories.json";

export type CategorySlug =
  | "job-alerts"
  | "job-applications"
  | "subscriptions"
  | "e-invoices"
  | "travel-bookings"
  | "others";

export interface Category {
  name: string;
  slug: CategorySlug;
  tab: string;
  color: string;
  tintLight: string;
  tintDark: string;
  description: string;
  fields: string[];
}

export const categories: readonly Category[] = raw.categories as Category[];

export function categoryBySlug(slug: CategorySlug): Category | undefined {
  return categories.find((c) => c.slug === slug);
}

export function categoryByName(name: string): Category | undefined {
  return categories.find((c) => c.name === name);
}

/** Tailwind class that applies the category tint + text color. */
export function categoryTintClass(slug: CategorySlug): string {
  return `tint-${slug}`;
}
