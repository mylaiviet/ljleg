"use client"

import { useChanges } from "@/hooks/use-governance"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { MarkdownRenderer } from "@/components/markdown-renderer"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

/**
 * Change Dashboard Table Component
 *
 * Displays recent changes from all AI agents.
 * Parses and renders markdown content from the change dashboard.
 */
export function ChangeDashboardTable() {
  const { data, isLoading, error } = useChanges()

  if (isLoading) {
    return <LoadingSpinner />
  }

  if (error) {
    return (
      <ErrorDisplay
        error={error instanceof Error ? error.message : "Failed to load changes"}
      />
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Change Dashboard</CardTitle>
        <p className="text-sm text-muted-foreground">
          Recent changes from all AI agents
        </p>
      </CardHeader>
      <CardContent>
        <MarkdownRenderer content={data?.content || "# No changes yet"} />
      </CardContent>
    </Card>
  )
}
