import { categoryByName, categoryTintClass, type Category } from "@/lib/categories";
import { cn } from "@/lib/cn";

interface Props {
  /** Category name exactly as it appears in shared/categories.json. */
  category: string;
  className?: string;
  size?: "sm" | "md";
}

export function CategoryPill({ category, className, size = "md" }: Props) {
  const meta: Category | undefined = categoryByName(category);
  if (!meta) {
    return (
      <span
        className={cn(
          "inline-flex items-center gap-1.5 rounded-md bg-surface-2 px-2 py-0.5 text-xs font-medium text-fg-subtle",
          className,
        )}
      >
        {category}
      </span>
    );
  }

  const sizeClasses = size === "sm" ? "text-[11px] px-1.5 py-0.5" : "text-xs px-2 py-0.5";

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-md font-medium",
        categoryTintClass(meta.slug),
        sizeClasses,
        className,
      )}
    >
      <span
        aria-hidden
        className="h-1.5 w-1.5 rounded-full"
        style={{ backgroundColor: meta.color }}
      />
      {meta.name}
    </span>
  );
}
