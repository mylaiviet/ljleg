"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { useGapAnalysis } from "@/hooks/use-compliance"
import type { StateGapAnalysis, CategoryGap } from "@/lib/types"
import { format, parseISO } from "date-fns"

/**
 * Gets urgency badge classes based on urgency level.
 *
 * @param urgency - Urgency level (low, medium, high, critical)
 * @returns Badge class names
 */
function getUrgencyBadgeClasses(urgency: string): string {
  switch (urgency) {
    case "low":
      return "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200 border-green-300 dark:border-green-700"
    case "medium":
      return "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200 border-yellow-300 dark:border-yellow-700"
    case "high":
      return "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200 border-orange-300 dark:border-orange-700"
    case "critical":
      return "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200 border-red-300 dark:border-red-700"
    default:
      return "bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200"
  }
}

/**
 * Category gap item component.
 *
 * @param category - Category gap data
 */
function CategoryGapItem({ category }: { category: CategoryGap }) {
  const completionPercentage =
    category.required > 0
      ? (category.earned / category.required) * 100
      : 100

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-sm">
        <div className="flex items-center gap-2">
          <span className="font-medium">{category.category}</span>
          {category.is_complete && (
            <Badge
              variant="outline"
              className="bg-green-50 text-green-700 border-green-200 dark:bg-green-900 dark:text-green-200 dark:border-green-700"
            >
              Complete
            </Badge>
          )}
        </div>
        <span className="text-muted-foreground">
          {category.earned.toFixed(1)} / {category.required.toFixed(1)} hours
        </span>
      </div>
      <Progress
        value={completionPercentage}
        className="h-1.5"
        aria-label={`${category.category} progress: ${completionPercentage.toFixed(1)}%`}
      />
      {!category.is_complete && category.remaining > 0 && (
        <p className="text-xs text-muted-foreground">
          {category.remaining.toFixed(1)} hours remaining
        </p>
      )}
    </div>
  )
}

/**
 * State gap analysis card component.
 *
 * @param state - State gap analysis data
 */
function StateGapCard({ state }: { state: StateGapAnalysis }) {
  const expirationDate = parseISO(state.expiration_date)
  const totalCompletionPercentage =
    state.total_required > 0
      ? (state.total_earned / state.total_required) * 100
      : 100

  return (
    <Card className="w-full">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-lg font-semibold">
              {state.state_name} ({state.state})
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-1">
              Expires: {format(expirationDate, "MMM d, yyyy")}
            </p>
          </div>
          <Badge
            className={getUrgencyBadgeClasses(state.urgency_level)}
            variant="outline"
          >
            {state.urgency_level.charAt(0).toUpperCase() +
              state.urgency_level.slice(1)} Urgency
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Overall Progress */}
        <div className="space-y-2">
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Overall CME Progress</span>
            <span className="font-medium">
              {state.total_earned.toFixed(1)} / {state.total_required.toFixed(1)} hours
              {state.total_remaining > 0 && (
                <span className="text-muted-foreground ml-1">
                  ({state.total_remaining.toFixed(1)} remaining)
                </span>
              )}
            </span>
          </div>
          <Progress
            value={totalCompletionPercentage}
            className="h-2"
            aria-label={`Overall CME progress: ${totalCompletionPercentage.toFixed(1)}%`}
          />
        </div>

        {/* Days Until Expiration */}
        <div className="flex items-center justify-between text-sm border-t pt-3">
          <span className="text-muted-foreground">Days Until Expiration</span>
          <span
            className={`font-medium ${
              state.days_until_expiration < 30
                ? "text-red-600 dark:text-red-400"
                : state.days_until_expiration < 90
                  ? "text-yellow-600 dark:text-yellow-400"
                  : "text-green-600 dark:text-green-400"
            }`}
          >
            {state.days_until_expiration < 0
              ? `Expired ${Math.abs(state.days_until_expiration)} days ago`
              : `${state.days_until_expiration} days`}
          </span>
        </div>

        {/* On Track Status */}
        <div className="flex items-center justify-between text-sm border-t pt-3">
          <span className="text-muted-foreground">Status</span>
          <Badge
            variant="outline"
            className={
              state.is_on_track
                ? "bg-green-50 text-green-700 border-green-200 dark:bg-green-900 dark:text-green-200 dark:border-green-700"
                : "bg-red-50 text-red-700 border-red-200 dark:bg-red-900 dark:text-red-200 dark:border-red-700"
            }
          >
            {state.is_on_track ? "On Track" : "Behind Schedule"}
          </Badge>
        </div>

        {/* Category Gaps */}
        {state.category_gaps && state.category_gaps.length > 0 && (
          <div className="border-t pt-3 space-y-4">
            <h4 className="text-sm font-medium text-muted-foreground">
              Category Breakdown
            </h4>
            <div className="space-y-4">
              {state.category_gaps.map((category, index) => (
                <CategoryGapItem key={index} category={category} />
              ))}
            </div>
          </div>
        )}

        {/* Recommendations */}
        {state.recommendations && state.recommendations.length > 0 && (
          <div className="border-t pt-3 space-y-2">
            <h4 className="text-sm font-medium text-muted-foreground">
              Recommendations
            </h4>
            <ul className="space-y-1.5">
              {state.recommendations.map((rec, index) => (
                <li
                  key={index}
                  className="text-sm flex items-start gap-2"
                  role="listitem"
                >
                  <span className="mt-0.5 flex-shrink-0" aria-hidden="true">
                    {rec.includes("✅") ? "✅" : "•"}
                  </span>
                  <span className="flex-1">{rec.replace(/[✅]/g, "").trim()}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

/**
 * Gap analysis component.
 *
 * Displays detailed CME gap analysis for all licenses,
 * showing category breakdowns, urgency levels, and recommendations.
 */
export function GapAnalysis() {
  const { data, isLoading, error } = useGapAnalysis()

  if (isLoading) {
    return (
      <div className="w-full" role="status" aria-label="Loading gap analysis">
        <LoadingSpinner />
      </div>
    )
  }

  if (error) {
    return (
      <ErrorDisplay
        error={error instanceof Error ? error.message : "Failed to load gap analysis"}
      />
    )
  }

  if (!data || !data.states || data.states.length === 0) {
    return (
      <div
        className="text-center py-8 text-muted-foreground"
        role="status"
        aria-label="No gap analysis data"
      >
        <p>No gap analysis data available</p>
        <p className="text-sm mt-2">
          Add licenses and CME activities to see gap analysis.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Gap Analysis</h2>
          <p className="text-muted-foreground mt-1">
            Analysis Date: {format(parseISO(data.analysis_date), "MMM d, yyyy")}
          </p>
        </div>
        <div className="text-right">
          <p className="text-sm text-muted-foreground">Total Licenses</p>
          <p className="text-2xl font-bold">{data.total_licenses}</p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {data.states.map((state) => (
          <StateGapCard key={`${state.state}-${state.license_id}`} state={state} />
        ))}
      </div>
    </div>
  )
}

