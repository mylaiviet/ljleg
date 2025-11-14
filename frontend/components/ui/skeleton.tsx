import { cn } from "@/lib/utils"

/**
 * Skeleton loading component.
 *
 * Provides animated loading placeholders for content.
 *
 * @param className - Additional CSS classes
 * @param variant - Skeleton variant (default: "default")
 */
export function Skeleton({
  className,
  variant = "default",
}: {
  className?: string
  variant?: "default" | "text" | "circular" | "rectangular"
}) {
  const baseClasses = "animate-pulse bg-muted"
  const variantClasses = {
    default: "rounded-md",
    text: "rounded-md h-4",
    circular: "rounded-full",
    rectangular: "rounded-none",
  }

  return (
    <div
      className={cn(baseClasses, variantClasses[variant], className)}
      role="status"
      aria-label="Loading..."
      aria-live="polite"
    >
      <span className="sr-only">Loading...</span>
    </div>
  )
}

/**
 * Table skeleton component for loading table data.
 *
 * @param rows - Number of skeleton rows to display (default: 5)
 * @param columns - Number of skeleton columns to display (default: 6)
 */
export function TableSkeleton({
  rows = 5,
  columns = 6,
}: {
  rows?: number
  columns?: number
}) {
  return (
    <div className="space-y-3" role="status" aria-label="Loading table data">
      <div className="grid gap-4" style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}>
        {Array.from({ length: columns }).map((_, i) => (
          <Skeleton key={`header-${i}`} variant="text" className="h-4" />
        ))}
      </div>
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <div
          key={`row-${rowIndex}`}
          className="grid gap-4"
          style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}
        >
          {Array.from({ length: columns }).map((_, colIndex) => (
            <Skeleton key={`cell-${rowIndex}-${colIndex}`} variant="text" className="h-4" />
          ))}
        </div>
      ))}
    </div>
  )
}

