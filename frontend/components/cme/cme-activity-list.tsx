"use client"

import { memo } from "react"
import { Table, TableHeader, TableBody, TableHead, TableRow, TableCell } from "@/components/ui/table"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { TableSkeleton } from "@/components/ui/skeleton"
import type { CMEActivity } from "@/lib/types"
import { format } from "date-fns"

interface CMEActivityListProps {
  activities: CMEActivity[]
  isLoading?: boolean
  onEdit?: (activity: CMEActivity) => void
  onDelete?: (activity: CMEActivity) => void
}

/**
 * Category badge component for CME categories.
 *
 * Displays CME category with appropriate styling.
 *
 * @param category - CME category string
 */
const CategoryBadge = memo(function CategoryBadge({ category }: { category: string }) {
  return (
    <Badge variant="secondary" aria-label={`CME category: ${category}`}>
      {category}
    </Badge>
  )
})

CategoryBadge.displayName = "CategoryBadge"

/**
 * CME activity list component.
 *
 * Displays CME activities in a responsive table format with edit/delete actions.
 * Supports loading states and empty states. Shows total credits summary.
 *
 * @param activities - Array of CME activities to display
 * @param isLoading - Whether data is currently loading
 * @param onEdit - Callback function when edit button is clicked
 * @param onDelete - Callback function when delete button is clicked
 */
export const CMEActivityList = memo(function CMEActivityList({
  activities,
  isLoading = false,
  onEdit,
  onDelete,
}: CMEActivityListProps) {
  if (isLoading) {
    return (
      <div className="w-full" role="status" aria-label="Loading CME activities">
        <TableSkeleton rows={5} columns={6} />
      </div>
    )
  }

  if (activities.length === 0) {
    return (
      <div
        className="text-center py-8 text-muted-foreground"
        role="status"
        aria-label="No CME activities found"
      >
        <p>No activities found</p>
      </div>
    )
  }

  const totalCredits = activities.reduce((sum, activity) => sum + activity.credits, 0)

  return (
    <div className="w-full">
      <div className="w-full overflow-x-auto">
        <Table aria-label="CME activity table" className="min-w-full">
          <TableHeader>
            <TableRow>
              <TableHead className="whitespace-nowrap">Title</TableHead>
              <TableHead className="whitespace-nowrap hidden sm:table-cell">Provider</TableHead>
              <TableHead className="whitespace-nowrap hidden md:table-cell">Type</TableHead>
              <TableHead className="whitespace-nowrap">Completion Date</TableHead>
              <TableHead className="whitespace-nowrap">Credits</TableHead>
              <TableHead className="whitespace-nowrap hidden md:table-cell">Category</TableHead>
              <TableHead className="whitespace-nowrap">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {activities.map((activity) => (
              <TableRow key={activity.id}>
                <TableCell className="font-medium">{activity.title}</TableCell>
                <TableCell className="hidden sm:table-cell">{activity.provider}</TableCell>
                <TableCell className="hidden md:table-cell">{activity.activity_type}</TableCell>
                <TableCell>
                  <time dateTime={activity.completion_date}>
                    {format(new Date(activity.completion_date), "MMM d, yyyy")}
                  </time>
                </TableCell>
                <TableCell className="font-medium">{activity.credits}</TableCell>
                <TableCell className="hidden md:table-cell">
                  <CategoryBadge category={activity.category} />
                </TableCell>
                <TableCell>
                  <div className="flex flex-col gap-2">
                    {activity.certificate_url && (
                      <a
                        href={activity.certificate_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-sm text-primary hover:underline whitespace-nowrap"
                        aria-label={`View certificate for ${activity.title}`}
                      >
                        <span className="sr-only sm:not-sr-only">View Certificate</span>
                        <span className="sm:hidden">📄</span>
                      </a>
                    )}
                    {(onEdit || onDelete) && (
                      <div className="flex gap-2">
                        {onEdit && (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => onEdit(activity)}
                            aria-label={`Edit activity ${activity.title}`}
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
                            onClick={() => onDelete(activity)}
                            aria-label={`Delete activity ${activity.title}`}
                            className="text-xs sm:text-sm"
                          >
                            <span className="sr-only sm:not-sr-only">Delete</span>
                            <span className="sm:hidden">🗑️</span>
                          </Button>
                        )}
                      </div>
                    )}
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <div className="mt-4 text-sm text-muted-foreground" role="status" aria-label="Total CME credits">
        <p>
          Total: <strong className="font-semibold">{totalCredits.toFixed(1)}</strong> credits
        </p>
      </div>
    </div>
  )
})

CMEActivityList.displayName = "CMEActivityList"

