"use client"

import { useSecurityChecklist } from "@/hooks/use-governance"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { MarkdownRenderer } from "@/components/markdown-renderer"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

/**
 * Security Checklist Table Component
 *
 * Displays HIPAA compliance & security status.
 * Parses and renders markdown content from the security checklist.
 */
export function SecurityChecklistTable() {
  const { data, isLoading, error } = useSecurityChecklist()

  if (isLoading) {
    return <LoadingSpinner />
  }

  if (error) {
    return (
      <ErrorDisplay
        error={
          error instanceof Error
            ? error.message
            : "Failed to load security checklist"
        }
      />
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Security Checklist</CardTitle>
        <p className="text-sm text-muted-foreground">
          HIPAA compliance & security status
        </p>
      </CardHeader>
      <CardContent>
        <MarkdownRenderer
          content={data?.content || "# No security checklist yet"}
        />
      </CardContent>
    </Card>
  )
}
