"use client"

import { useContracts } from "@/hooks/use-governance"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"

/**
 * Version Summary Component
 *
 * Displays API contract versions.
 * Shows module, backend version, frontend expected version, and status.
 * Alerts if versions don't match (drift detection).
 */
export function VersionSummary() {
  const { data, isLoading, error } = useContracts()

  if (isLoading) {
    return <LoadingSpinner />
  }

  if (error) {
    return (
      <ErrorDisplay
        error={
          error instanceof Error ? error.message : "Failed to load versions"
        }
      />
    )
  }

  if (!data || Object.keys(data).length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>API Contract Versions</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground">No version data available</p>
        </CardContent>
      </Card>
    )
  }

  // Parse contract versions - handle both object and array formats
  const contracts = Array.isArray(data) ? data : Object.entries(data)

  return (
    <Card>
      <CardHeader>
        <CardTitle>API Contract Versions</CardTitle>
        <p className="text-sm text-muted-foreground">
          Backend and frontend contract version synchronization status
        </p>
      </CardHeader>
      <CardContent>
        <div className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Module</TableHead>
                <TableHead>Backend Version</TableHead>
                <TableHead>Frontend Expected</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {contracts.map((contract: any, idx: number) => {
                const module = contract.module || contract[0] || `Contract ${idx + 1}`
                const backendVersion =
                  contract.backend_version || contract[1]?.backend_version || "N/A"
                const frontendVersion =
                  contract.frontend_version ||
                  contract[1]?.frontend_version ||
                  "N/A"
                const status =
                  backendVersion === frontendVersion &&
                  backendVersion !== "N/A"
                    ? "synced"
                    : "drift"

                return (
                  <TableRow key={idx}>
                    <TableCell className="font-medium">{module}</TableCell>
                    <TableCell>{backendVersion}</TableCell>
                    <TableCell>{frontendVersion}</TableCell>
                    <TableCell>
                      {status === "synced" ? (
                        <Badge className="bg-green-100 text-green-800">
                          Synced
                        </Badge>
                      ) : (
                        <Badge variant="destructive" className="bg-red-100 text-red-800">
                          Drift Detected
                        </Badge>
                      )}
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        </div>
      </CardContent>
    </Card>
  )
}
