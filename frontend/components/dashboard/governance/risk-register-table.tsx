"use client"

import { useRisks } from "@/hooks/use-governance"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { MarkdownRenderer } from "@/components/markdown-renderer"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

/**
 * Risk Register Table Component
 *
 * Displays tracked risks (security, technical, operational).
 * Parses and renders markdown content from the risk register.
 */
export function RiskRegisterTable() {
  const { data, isLoading, error } = useRisks()

  if (isLoading) {
    return <LoadingSpinner />
  }

  if (error) {
    return (
      <ErrorDisplay
        error={error instanceof Error ? error.message : "Failed to load risks"}
      />
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Risk Register</CardTitle>
        <p className="text-sm text-muted-foreground">
          Tracked risks across the project
        </p>
      </CardHeader>
      <CardContent>
        <MarkdownRenderer content={data?.content || "# No risks tracked yet"} />
      </CardContent>
    </Card>
  )
}
