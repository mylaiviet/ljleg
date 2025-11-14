"use client"

import { useOwnership } from "@/hooks/use-governance"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"

/**
 * Ownership Summary Component
 *
 * Displays agent ownership configuration.
 * Shows what each agent owns, can read, and cannot touch.
 */
export function OwnershipSummary() {
  const { data, isLoading, error } = useOwnership()

  if (isLoading) {
    return <LoadingSpinner />
  }

  if (error) {
    return (
      <ErrorDisplay
        error={
          error instanceof Error ? error.message : "Failed to load ownership"
        }
      />
    )
  }

  if (!data || Object.keys(data).length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Agent Ownership</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground">No ownership data available</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Agent Ownership</CardTitle>
        <p className="text-sm text-muted-foreground">
          What each agent owns, can read, and cannot touch
        </p>
      </CardHeader>
      <CardContent>
        <div className="space-y-6">
          {Object.entries(data).map(([agentName, config]: [string, any]) => (
            <div key={agentName} className="border rounded-lg p-4">
              <h3 className="text-lg font-semibold mb-3">{agentName}</h3>

              {config.owns && (
                <div className="mb-4">
                  <h4 className="text-sm font-medium text-green-700 mb-2 flex items-center gap-2">
                    <Badge variant="default" className="bg-green-100 text-green-800">
                      Owns
                    </Badge>
                  </h4>
                  <ul className="list-disc list-inside text-sm text-muted-foreground space-y-1 ml-4">
                    {Array.isArray(config.owns) ? (
                      config.owns.map((item: string, idx: number) => (
                        <li key={idx}>{item}</li>
                      ))
                    ) : (
                      <li>{String(config.owns)}</li>
                    )}
                  </ul>
                </div>
              )}

              {config.reads && (
                <div className="mb-4">
                  <h4 className="text-sm font-medium text-blue-700 mb-2 flex items-center gap-2">
                    <Badge variant="secondary" className="bg-blue-100 text-blue-800">
                      Can Read
                    </Badge>
                  </h4>
                  <ul className="list-disc list-inside text-sm text-muted-foreground space-y-1 ml-4">
                    {Array.isArray(config.reads) ? (
                      config.reads.map((item: string, idx: number) => (
                        <li key={idx}>{item}</li>
                      ))
                    ) : (
                      <li>{String(config.reads)}</li>
                    )}
                  </ul>
                </div>
              )}

              {config.cannot_touch && (
                <div>
                  <h4 className="text-sm font-medium text-red-700 mb-2 flex items-center gap-2">
                    <Badge variant="destructive" className="bg-red-100 text-red-800">
                      Cannot Touch
                    </Badge>
                  </h4>
                  <ul className="list-disc list-inside text-sm text-muted-foreground space-y-1 ml-4">
                    {Array.isArray(config.cannot_touch) ? (
                      config.cannot_touch.map((item: string, idx: number) => (
                        <li key={idx}>{item}</li>
                      ))
                    ) : (
                      <li>{String(config.cannot_touch)}</li>
                    )}
                  </ul>
                </div>
              )}
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
