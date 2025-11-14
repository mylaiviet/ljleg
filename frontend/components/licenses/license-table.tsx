"use client"

import { memo } from "react"
import { Table, TableHeader, TableBody, TableHead, TableRow, TableCell } from "@/components/ui/table"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { TableSkeleton } from "@/components/ui/skeleton"
import type { License } from "@/lib/types"
import { format, differenceInDays } from "date-fns"

interface LicenseTableProps {
  licenses: License[]
  isLoading?: boolean
  onEdit?: (license: License) => void
  onDelete?: (license: License) => void
}

/**
 * Status badge component for license status.
 *
 * Displays license status with appropriate color coding.
 *
 * @param status - License status string
 */
const StatusBadge = memo(function StatusBadge({ status }: { status: string }) {
  const variants: Record<string, string> = {
    active: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
    expired: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
    inactive: "bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200",
    suspended: "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200",
  }

  const labels: Record<string, string> = {
    active: "Active",
    expired: "Expired",
    inactive: "Inactive",
    suspended: "Suspended",
  }

  return (
    <Badge
      className={variants[status] || "bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200"}
      aria-label={`License status: ${labels[status] || status}`}
    >
      {labels[status] || status.charAt(0).toUpperCase() + status.slice(1)}
    </Badge>
  )
})

StatusBadge.displayName = "StatusBadge"

/**
 * License table component.
 *
 * Displays licenses in a responsive table format with edit/delete actions.
 * Supports loading states and empty states.
 *
 * @param licenses - Array of licenses to display
 * @param isLoading - Whether data is currently loading
 * @param onEdit - Callback function when edit button is clicked
 * @param onDelete - Callback function when delete button is clicked
 */
export const LicenseTable = memo(function LicenseTable({
  licenses,
  isLoading = false,
  onEdit,
  onDelete,
}: LicenseTableProps) {
  if (isLoading) {
    return (
      <div className="w-full" role="status" aria-label="Loading licenses">
        <TableSkeleton rows={5} columns={7} />
      </div>
    )
  }

  if (licenses.length === 0) {
    return (
      <div
        className="text-center py-8 text-muted-foreground"
        role="status"
        aria-label="No licenses found"
      >
        <p>No licenses found</p>
      </div>
    )
  }

  return (
    <div className="w-full overflow-x-auto">
      <Table aria-label="License table" className="min-w-full">
        <TableHeader>
          <TableRow>
            <TableHead className="whitespace-nowrap">State</TableHead>
            <TableHead className="whitespace-nowrap">License #</TableHead>
            <TableHead className="whitespace-nowrap hidden sm:table-cell">Type</TableHead>
            <TableHead className="whitespace-nowrap hidden sm:table-cell">Issue Date</TableHead>
            <TableHead className="whitespace-nowrap">Expiration Date</TableHead>
            <TableHead className="whitespace-nowrap">Status</TableHead>
            <TableHead className="whitespace-nowrap hidden md:table-cell">Specialty</TableHead>
            <TableHead className="whitespace-nowrap">Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {licenses.map((license) => {
            const daysUntilExpiration = differenceInDays(new Date(license.expiration_date), new Date())
            const isExpiringSoon = license.status === "active" && daysUntilExpiration <= 90 && daysUntilExpiration > 0

            return (
              <TableRow
                key={license.id}
                className={isExpiringSoon ? "bg-orange-50 dark:bg-orange-950/20" : undefined}
              >
                <TableCell className="font-medium">{license.state}</TableCell>
                <TableCell>{license.license_number}</TableCell>
                <TableCell className="hidden sm:table-cell">{license.license_type}</TableCell>
                <TableCell className="hidden sm:table-cell">
                  <time dateTime={license.issue_date}>
                    {format(new Date(license.issue_date), "MMM d, yyyy")}
                  </time>
                </TableCell>
                <TableCell>
                  <div className="flex items-center gap-2">
                    <time dateTime={license.expiration_date}>
                      {format(new Date(license.expiration_date), "MMM d, yyyy")}
                    </time>
                    {isExpiringSoon && (
                      <Badge variant="secondary" className="bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200 text-xs">
                        Expires Soon
                      </Badge>
                    )}
                  </div>
                </TableCell>
              <TableCell>
                <StatusBadge status={license.status} />
              </TableCell>
              <TableCell className="hidden md:table-cell">
                {(license.metadata as { specialty?: string } | null)?.specialty || (
                  <span className="text-muted-foreground">N/A</span>
                )}
              </TableCell>
              <TableCell>
                <div className="flex gap-2 flex-wrap">
                  {onEdit && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => onEdit(license)}
                      aria-label={`Edit license ${license.license_number} in ${license.state}`}
                      className="text-xs sm:text-sm"
                    >
                      <span className="sr-only sm:not-sr-only">Edit</span>
                      <span className="sm:hidden">✏️</span>
                    </Button>
                  )}
                  {onDelete && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => onDelete(license)}
                      aria-label={`Delete license ${license.license_number} in ${license.state}`}
                      className="text-xs sm:text-sm"
                    >
                      <span className="sr-only sm:not-sr-only">Delete</span>
                      <span className="sm:hidden">🗑️</span>
                    </Button>
                  )}
                </div>
              </TableCell>
            </TableRow>
            )
          })}
        </TableBody>
      </Table>
    </div>
  )
})

LicenseTable.displayName = "LicenseTable"

