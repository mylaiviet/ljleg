"use client"

import { Button } from "@/components/ui/button"
import { LayoutGrid, List } from "lucide-react"
import { cn } from "@/lib/utils"

export type ViewMode = "grid" | "table"

interface ViewToggleProps {
  view: ViewMode
  onViewChange: (view: ViewMode) => void
  className?: string
}

/**
 * View toggle component for switching between grid and table views.
 *
 * @param view - Current view mode
 * @param onViewChange - Callback when view changes
 * @param className - Additional CSS classes
 */
export function ViewToggle({ view, onViewChange, className }: ViewToggleProps) {
  return (
    <div className={cn("flex items-center gap-1 border rounded-md p-1 bg-background", className)}>
      <Button
        variant={view === "grid" ? "default" : "ghost"}
        size="sm"
        onClick={() => onViewChange("grid")}
        className={cn(
          "h-8 px-3",
          view === "grid" && "bg-primary text-primary-foreground"
        )}
        aria-label="Grid view"
      >
        <LayoutGrid className="h-4 w-4" />
      </Button>
      <Button
        variant={view === "table" ? "default" : "ghost"}
        size="sm"
        onClick={() => onViewChange("table")}
        className={cn(
          "h-8 px-3",
          view === "table" && "bg-primary text-primary-foreground"
        )}
        aria-label="Table view"
      >
        <List className="h-4 w-4" />
      </Button>
    </div>
  )
}

