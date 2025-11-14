"use client"

import { useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { ViewToggle, type ViewMode } from "@/components/ui/view-toggle"
import { useGapAnalysis } from "@/hooks/use-compliance"
import type { StateGapAnalysis, CategoryGap } from "@/lib/types"
import { format, parseISO } from "date-fns"
import { AlertTriangle, CheckCircle2, Clock } from "lucide-react"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"

/**
 * Special CME categories that should be highlighted.
 */
const SPECIAL_CATEGORIES = [
  "HIV",
  "AIDS",
  "Opioid Prescribing",
  "Opioid",
  "Pain Management",
  "Controlled Substances",
  "DEA",
  "Substance Abuse",
  "Addiction",
  "End-of-Life Care",
  "Human Trafficking",
  "Cultural Competency",
  "Telehealth",
  "Risk Management",
]

/**
 * Checks if a category is a special/state-specific requirement.
 *
 * @param category - Category name
 * @returns True if category is special
 */
function isSpecialCategory(category: string): boolean {
  const categoryLower = category.toLowerCase()
  return SPECIAL_CATEGORIES.some((special) =>
    categoryLower.includes(special.toLowerCase())
  )
}

/**
 * Formats time remaining until deadline.
 *
 * @param days - Days until expiration (can be negative)
 * @returns Formatted string
 */
function formatTimeRemaining(days: number): string {
  if (days < 0) {
    return `Expired ${Math.abs(days)} day${Math.abs(days) !== 1 ? "s" : ""} ago`
  }
  if (days === 0) {
    return "Expires today"
  }
  if (days < 30) {
    return `${days} day${days !== 1 ? "s" : ""} remaining`
  }
  if (days < 365) {
    const months = Math.floor(days / 30)
    const remainingDays = days % 30
    if (remainingDays === 0) {
      return `${months} month${months !== 1 ? "s" : ""} remaining`
    }
    return `${months} month${months !== 1 ? "s" : ""}, ${remainingDays} day${remainingDays !== 1 ? "s" : ""} remaining`
  }
  const years = Math.floor(days / 365)
  const remainingDays = days % 365
  if (remainingDays === 0) {
    return `${years} year${years !== 1 ? "s" : ""} remaining`
  }
  const months = Math.floor(remainingDays / 30)
  return `${years} year${years !== 1 ? "s" : ""}, ${months} month${months !== 1 ? "s" : ""} remaining`
}

/**
 * Gets status badge variant based on compliance status.
 *
 * @param daysRemaining - Days until expiration
 * @param percentage - CME completion percentage
 * @returns Badge variant class
 */
function getStatusBadgeClasses(daysRemaining: number, percentage: number): string {
  if (daysRemaining < 0) {
    return "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200 border-red-300 dark:border-red-700"
  }
  if (daysRemaining < 30) {
    return "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200 border-red-300 dark:border-red-700"
  }
  if (daysRemaining < 90) {
    return "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200 border-yellow-300 dark:border-yellow-700"
  }
  if (percentage >= 100) {
    return "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200 border-green-300 dark:border-green-700"
  }
  return "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200 border-blue-300 dark:border-blue-700"
}

/**
 * Category gap item component.
 *
 * @param category - Category gap data
 */
function CategoryGapItem({ category }: { category: CategoryGap }) {
  const completionPercentage =
    category.required > 0 ? (category.earned / category.required) * 100 : 100
  const isSpecial = isSpecialCategory(category.category)

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <div className="flex items-center gap-1.5">
          <span className={`font-medium ${isSpecial ? "text-orange-600 dark:text-orange-400" : ""}`}>
            {category.category}
          </span>
          {isSpecial && (
            <Badge
              variant="outline"
              className="h-4 px-1 text-xs bg-orange-50 text-orange-700 border-orange-200 dark:bg-orange-900 dark:text-orange-200 dark:border-orange-700"
            >
              Required
            </Badge>
          )}
          {category.is_complete && (
            <CheckCircle2 className="h-3 w-3 text-green-600 dark:text-green-400" />
          )}
        </div>
        <span className="text-muted-foreground">
          {category.earned.toFixed(1)} / {category.required.toFixed(1)}h
        </span>
      </div>
      {category.required > 0 && (
        <Progress
          value={completionPercentage}
          className="h-1"
          aria-label={`${category.category} progress: ${completionPercentage.toFixed(1)}%`}
        />
      )}
    </div>
  )
}

/**
 * Individual state card component.
 *
 * @param state - State gap analysis data
 */
function StateCard({ state }: { state: StateGapAnalysis }) {
  const expirationDate = parseISO(state.expiration_date)
  const totalCompletionPercentage =
    state.total_required > 0
      ? (state.total_earned / state.total_required) * 100
      : 100

  const hasSpecialCategories = state.category_gaps.some((cat) =>
    isSpecialCategory(cat.category)
  )

  return (
    <Card className="h-full hover:shadow-md transition-shadow">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-base font-semibold mb-1">
              {state.state_name} ({state.state})
            </CardTitle>
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Clock className="h-3 w-3" />
              <span>{formatTimeRemaining(state.days_until_expiration)}</span>
            </div>
          </div>
          <Badge
            className={`text-xs ${getStatusBadgeClasses(
              state.days_until_expiration,
              totalCompletionPercentage
            )}`}
          >
            {state.days_until_expiration < 0
              ? "Expired"
              : totalCompletionPercentage >= 100
              ? "Complete"
              : state.days_until_expiration < 30
              ? "Urgent"
              : state.days_until_expiration < 90
              ? "Due Soon"
              : "On Track"}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {/* Deadline */}
        <div className="text-xs">
          <div className="text-muted-foreground mb-0.5">Deadline</div>
          <div className="font-medium">
            {format(expirationDate, "MMM d, yyyy")}
          </div>
        </div>

        {/* Requirements vs Completion */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between text-xs">
            <span className="text-muted-foreground">Requirements</span>
            <span className="font-medium">
              {state.total_earned.toFixed(1)} / {state.total_required.toFixed(1)} hours
            </span>
          </div>
          <Progress
            value={Math.min(totalCompletionPercentage, 100)}
            className="h-2"
            aria-label={`CME progress: ${totalCompletionPercentage.toFixed(1)}%`}
          />
          {state.total_remaining > 0 && (
            <div className="text-xs text-muted-foreground">
              {state.total_remaining.toFixed(1)} hours remaining
            </div>
          )}
        </div>

        {/* CME Categories */}
        {state.category_gaps.length > 0 && (
          <div className="space-y-2 pt-2 border-t">
            <div className="text-xs font-medium text-muted-foreground mb-1.5">
              CME Categories
            </div>
            <div className="space-y-2">
              {state.category_gaps.map((category) => (
                <CategoryGapItem key={category.category} category={category} />
              ))}
            </div>
            {hasSpecialCategories && (
              <div className="flex items-start gap-1.5 pt-1 text-xs text-orange-600 dark:text-orange-400">
                <AlertTriangle className="h-3 w-3 mt-0.5 flex-shrink-0" />
                <span>State-specific requirements highlighted</span>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

/**
 * Table view for state CME data.
 *
 * @param states - Array of state gap analysis data
 */
function StateCMETable({ states }: { states: StateGapAnalysis[] }) {
  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>State</TableHead>
            <TableHead>Deadline</TableHead>
            <TableHead>Time Remaining</TableHead>
            <TableHead>Requirements</TableHead>
            <TableHead>Progress</TableHead>
            <TableHead>Categories</TableHead>
            <TableHead>Status</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {states.map((state) => {
            const expirationDate = parseISO(state.expiration_date)
            const totalCompletionPercentage =
              state.total_required > 0
                ? (state.total_earned / state.total_required) * 100
                : 100
            const hasSpecialCategories = state.category_gaps.some((cat) =>
              isSpecialCategory(cat.category)
            )

            return (
              <TableRow key={state.state}>
                <TableCell className="font-medium">
                  <div>
                    <div>{state.state_name} ({state.state})</div>
                    {hasSpecialCategories && (
                      <div className="text-xs text-orange-600 dark:text-orange-400 mt-0.5">
                        Has special requirements
                      </div>
                    )}
                  </div>
                </TableCell>
                <TableCell>{format(expirationDate, "MMM d, yyyy")}</TableCell>
                <TableCell>
                  <div className="flex items-center gap-1 text-sm">
                    <Clock className="h-3 w-3 text-muted-foreground" />
                    {formatTimeRemaining(state.days_until_expiration)}
                  </div>
                </TableCell>
                <TableCell>
                  <div className="text-sm">
                    <div className="font-medium">
                      {state.total_earned.toFixed(1)} / {state.total_required.toFixed(1)}h
                    </div>
                    {state.total_remaining > 0 && (
                      <div className="text-xs text-muted-foreground">
                        {state.total_remaining.toFixed(1)}h remaining
                      </div>
                    )}
                  </div>
                </TableCell>
                <TableCell>
                  <div className="w-24">
                    <Progress
                      value={Math.min(totalCompletionPercentage, 100)}
                      className="h-2"
                    />
                  </div>
                </TableCell>
                <TableCell>
                  <div className="space-y-1 max-w-xs">
                    {state.category_gaps.slice(0, 3).map((category) => (
                      <div key={category.category} className="text-xs">
                        <div className="flex items-center gap-1">
                          <span
                            className={
                              isSpecialCategory(category.category)
                                ? "text-orange-600 dark:text-orange-400 font-medium"
                                : ""
                            }
                          >
                            {category.category}
                          </span>
                          {category.is_complete && (
                            <CheckCircle2 className="h-3 w-3 text-green-600" />
                          )}
                        </div>
                        <div className="text-muted-foreground">
                          {category.earned.toFixed(1)}/{category.required.toFixed(1)}h
                        </div>
                      </div>
                    ))}
                    {state.category_gaps.length > 3 && (
                      <div className="text-xs text-muted-foreground">
                        +{state.category_gaps.length - 3} more
                      </div>
                    )}
                  </div>
                </TableCell>
                <TableCell>
                  <Badge
                    className={`text-xs ${getStatusBadgeClasses(
                      state.days_until_expiration,
                      totalCompletionPercentage
                    )}`}
                  >
                    {state.days_until_expiration < 0
                      ? "Expired"
                      : totalCompletionPercentage >= 100
                      ? "Complete"
                      : state.days_until_expiration < 30
                      ? "Urgent"
                      : state.days_until_expiration < 90
                      ? "Due Soon"
                      : "On Track"}
                  </Badge>
                </TableCell>
              </TableRow>
            )
          })}
        </TableBody>
      </Table>
    </div>
  )
}

/**
 * Enhanced state CME grid component.
 *
 * Displays CME requirements by state in a grid or table layout with:
 * - Requirements vs completion
 * - Deadline and time remaining
 * - Types of CME due
 * - Special state requirements (HIV, Opioid, DEA, Substance Abuse, etc.)
 */
export function StateCMEGrid() {
  const { data, isLoading, error } = useGapAnalysis()
  const [view, setView] = useState<ViewMode>("grid")

  if (isLoading) {
    return (
      <div className="py-8">
        <LoadingSpinner />
      </div>
    )
  }

  if (error) {
    return (
      <ErrorDisplay
        error={error instanceof Error ? error.message : "Failed to load state CME data"}
      />
    )
  }

  if (!data || data.states.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        <p>No state licenses found.</p>
        <p className="text-sm mt-2">Add a license to track CME requirements by state.</p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold">CME Requirements by State</h3>
          <p className="text-sm text-muted-foreground mt-1">
            {data.states.length} state{data.states.length !== 1 ? "s" : ""} tracked
          </p>
        </div>
        <ViewToggle view={view} onViewChange={setView} />
      </div>

      {view === "grid" ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {data.states.map((state) => (
            <StateCard key={state.state} state={state} />
          ))}
        </div>
      ) : (
        <StateCMETable states={data.states} />
      )}
    </div>
  )
}

