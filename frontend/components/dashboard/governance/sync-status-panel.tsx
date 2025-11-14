"use client"

import { useState } from "react"
import { useSyncStatus } from "@/hooks/use-governance"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { RefreshCw } from "lucide-react"
import { useQueryClient } from "@tanstack/react-query"

/**
 * Sync Status Panel Component
 *
 * Displays sync check results.
 * Shows passed/failed status, output, and errors.
 * Includes refresh button to re-run sync check.
 */
export function SyncStatusPanel() {
  const [enabled, setEnabled] = useState(false)
  const queryClient = useQueryClient()
  const { data, isLoading, error, refetch } = useSyncStatus(enabled)

  const handleRefresh = () => {
    setEnabled(true)
    queryClient.invalidateQueries({ queryKey: ["governance", "sync-status"] })
    refetch()
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Sync Status</CardTitle>
            <p className="text-sm text-muted-foreground mt-1">
              Run sync checker to validate agent ownership and API contracts
            </p>
          </div>
          <Button
            onClick={handleRefresh}
            disabled={isLoading}
            variant="outline"
            size="sm"
          >
            <RefreshCw
              className={`h-4 w-4 mr-2 ${isLoading ? "animate-spin" : ""}`}
            />
            Refresh
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        {!enabled && !data && (
          <div className="text-center py-8">
            <p className="text-muted-foreground mb-4">
              Click "Refresh" to run the sync check
            </p>
          </div>
        )}

        {isLoading && <LoadingSpinner />}

        {error && (
          <ErrorDisplay
            error={error instanceof Error ? error.message : "Failed to run sync check"}
          />
        )}

        {data && (
          <div className="space-y-4">
            <div>
              <h3 className="text-sm font-medium mb-2">Status</h3>
              {data.passed ? (
                <Badge className="bg-green-100 text-green-800">Passed</Badge>
              ) : (
                <Badge variant="destructive" className="bg-red-100 text-red-800">
                  Failed
                </Badge>
              )}
            </div>

            {data.output && (
              <div>
                <h3 className="text-sm font-medium mb-2">Output</h3>
                <pre className="bg-muted p-4 rounded-md text-sm overflow-x-auto">
                  {data.output}
                </pre>
              </div>
            )}

            {data.errors && (
              <div>
                <h3 className="text-sm font-medium mb-2 text-red-700">Errors</h3>
                <pre className="bg-red-50 border border-red-200 p-4 rounded-md text-sm overflow-x-auto text-red-800">
                  {data.errors}
                </pre>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
