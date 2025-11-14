"use client"

import { useMemo, useState, useEffect } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { useComplianceStatus, useGapAnalysis } from "@/hooks/use-compliance"
import { format, parseISO, differenceInDays, addMonths, subMonths, startOfMonth, endOfMonth } from "date-fns"
import type { StateComplianceStatus, StateGapAnalysis, CategoryGap } from "@/lib/types"

/**
 * Timeline item for license renewal.
 */
interface TimelineLicenseItem {
  state: string
  state_name: string
  expiration_date: Date
  days_until_expiration: number
  license_type: string
  compliance_status: string
  compliance_color: string
}

/**
 * Timeline item for CME requirement by category.
 */
interface TimelineCMEItem {
  state: string
  state_name: string
  category: string
  required: number
  earned: number
  remaining: number
  is_complete: boolean
  expiration_date: Date
}

/**
 * Gets badge classes based on compliance color.
 *
 * @param color - Compliance color (green, yellow, red)
 * @returns Badge class names
 */
function getComplianceBadgeClasses(color: string): string {
  switch (color) {
    case "green":
      return "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200 border-green-300 dark:border-green-700"
    case "yellow":
      return "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200 border-yellow-300 dark:border-yellow-700"
    case "red":
      return "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200 border-red-300 dark:border-red-700"
    default:
      return "bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200"
  }
}

/**
 * Gets position percentage for a date on the timeline.
 *
 * @param date - Date to position
 * @param startDate - Timeline start date
 * @param endDate - Timeline end date
 * @returns Position percentage (0-100)
 */
function getPositionPercentage(date: Date, startDate: Date, endDate: Date): number {
  const totalDays = differenceInDays(endDate, startDate)
  const daysFromStart = differenceInDays(date, startDate)
  if (totalDays === 0) return 0
  return Math.max(0, Math.min(100, (daysFromStart / totalDays) * 100))
}

/**
 * License marker component for timeline.
 *
 * @param item - License timeline item
 * @param position - Position percentage (0-100)
 */
function LicenseMarker({ item, position }: { item: TimelineLicenseItem; position: number }) {
  return (
    <div
      className="absolute top-0 flex flex-col items-center"
      style={{ left: `${position}%`, transform: "translateX(-50%)" }}
    >
      <div
        className={`w-3 h-3 rounded-full border-2 border-white dark:border-gray-900 ${
          item.compliance_color === "green"
            ? "bg-green-500"
            : item.compliance_color === "yellow"
              ? "bg-yellow-500"
              : "bg-red-500"
        }`}
        aria-label={`${item.state_name} license expires ${format(item.expiration_date, "MMM d, yyyy")}`}
      />
      <div className="mt-1 text-xs text-center whitespace-nowrap">
        <div className="font-medium">{item.state}</div>
        <div className="text-muted-foreground text-[10px]">
          {format(item.expiration_date, "MMM d")}
        </div>
      </div>
    </div>
  )
}

/**
 * CME requirement progress bar component.
 *
 * @param item - CME timeline item
 * @param position - Position percentage (0-100)
 */
function CMEProgressBar({ item, position }: { item: TimelineCMEItem; position: number }) {
  const completionPercentage = item.required > 0 ? (item.earned / item.required) * 100 : 100

  return (
    <div
      className="absolute top-8 w-32 flex flex-col items-center"
      style={{ left: `${position}%`, transform: "translateX(-50%)" }}
    >
      <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2 mb-1">
        <div
          className={`h-2 rounded-full transition-all ${
            item.is_complete
              ? "bg-green-500"
              : completionPercentage >= 75
                ? "bg-yellow-500"
                : "bg-red-500"
          }`}
          style={{ width: `${Math.min(completionPercentage, 100)}%` }}
          aria-label={`${item.category} progress: ${completionPercentage.toFixed(1)}%`}
        />
      </div>
      <div className="text-[10px] text-center max-w-[120px]">
        <div className="font-medium truncate">{item.category}</div>
        <div className="text-muted-foreground">
          {item.earned.toFixed(1)}/{item.required.toFixed(1)}h
        </div>
      </div>
    </div>
  )
}

/**
 * Timeline view component.
 *
 * Displays license renewal dates and CME progress on a horizontal timeline,
 * organized by state and requirement type.
 */
export function ComplianceTimeline() {
  const { data: statusData, isLoading: statusLoading, error: statusError } = useComplianceStatus()
  const { data: gapData, isLoading: gapLoading, error: gapError } = useGapAnalysis()
  const [today, setToday] = useState<Date | null>(null)

  const isLoading = statusLoading || gapLoading
  const error = statusError || gapError

  // Set today's date on client side only to avoid hydration issues
  useEffect(() => {
    setToday(new Date())
  }, [])

  // Calculate timeline range
  const timelineData = useMemo(() => {
    if (!statusData?.states || statusData.states.length === 0 || !today) {
      return null
    }

    const expirationDates = statusData.states.map((state) => parseISO(state.expiration_date))
    const minDate = Math.min(...expirationDates.map((d) => d.getTime()))
    const maxDate = Math.max(...expirationDates.map((d) => d.getTime()))

    // Extend timeline to show 6 months before earliest and 12 months after latest
    const startDate = subMonths(startOfMonth(new Date(minDate)), 6)
    const endDate = addMonths(endOfMonth(new Date(maxDate)), 12)

    // Build license items
    const licenseItems: TimelineLicenseItem[] = statusData.states.map((state) => ({
      state: state.state,
      state_name: state.state_name,
      expiration_date: parseISO(state.expiration_date),
      days_until_expiration: state.days_until_expiration,
      license_type: state.license_type,
      compliance_status: state.compliance_status,
      compliance_color: state.compliance_color,
    }))

    // Build CME items from gap analysis
    const cmeItems: TimelineCMEItem[] = []
    if (gapData?.states) {
      gapData.states.forEach((state) => {
        if (state.category_gaps && state.category_gaps.length > 0) {
          state.category_gaps.forEach((category: CategoryGap) => {
            cmeItems.push({
              state: state.state,
              state_name: state.state_name,
              category: category.category,
              required: category.required,
              earned: category.earned,
              remaining: category.remaining,
              is_complete: category.is_complete,
              expiration_date: parseISO(state.expiration_date),
            })
          })
        }
      })
    }

    return {
      startDate,
      endDate,
      today,
      licenseItems,
      cmeItems,
    }
  }, [statusData, gapData, today])

  // Group CME items by state (moved before early returns to fix React hooks rule)
  const cmeByState = useMemo(() => {
    if (!timelineData?.cmeItems) return {}
    const grouped: Record<string, TimelineCMEItem[]> = {}
    timelineData.cmeItems.forEach((item) => {
      if (!grouped[item.state]) {
        grouped[item.state] = []
      }
      grouped[item.state].push(item)
    })
    return grouped
  }, [timelineData?.cmeItems])

  // Group CME items by category (moved before early returns to fix React hooks rule)
  const cmeByCategory = useMemo(() => {
    if (!timelineData?.cmeItems) return {}
    const grouped: Record<string, TimelineCMEItem[]> = {}
    timelineData.cmeItems.forEach((item) => {
      if (!grouped[item.category]) {
        grouped[item.category] = []
      }
      grouped[item.category].push(item)
    })
    return grouped
  }, [timelineData?.cmeItems])

  if (isLoading) {
    return (
      <div className="w-full" role="status" aria-label="Loading timeline">
        <LoadingSpinner />
      </div>
    )
  }

  if (error) {
    return (
      <ErrorDisplay
        error={error instanceof Error ? error.message : "Failed to load timeline data"}
      />
    )
  }

  if (!statusData || !statusData.states || statusData.states.length === 0) {
    return (
      <div
        className="text-center py-8 text-muted-foreground"
        role="status"
        aria-label="No timeline data"
      >
        <p>No timeline data available</p>
        <p className="text-sm mt-2">
          Add licenses and CME activities to see timeline view.
        </p>
      </div>
    )
  }

  if (!timelineData || !today) {
    return (
      <div className="w-full" role="status" aria-label="Loading timeline">
        <LoadingSpinner />
      </div>
    )
  }

  const { startDate, endDate, today: todayDate, licenseItems, cmeItems } = timelineData
  const todayPosition = getPositionPercentage(todayDate, startDate, endDate)

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight mb-2">License Renewal Timeline</h2>
        <p className="text-muted-foreground text-sm">
          View license renewal dates and CME progress by state and requirement type
        </p>
      </div>

      {/* Timeline View by State */}
      <Card>
        <CardHeader>
          <CardTitle>Timeline by State</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-8">
            {licenseItems.length > 0 ? (
              licenseItems.map((licenseItem) => {
                const items = cmeByState[licenseItem.state] || []
                const licensePosition = getPositionPercentage(
                  licenseItem.expiration_date,
                  startDate,
                  endDate
                )

                return (
                  <div key={licenseItem.state} className="space-y-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="font-semibold text-lg">
                          {licenseItem.state_name} ({licenseItem.state})
                        </h3>
                        <p className="text-sm text-muted-foreground">
                          {licenseItem.license_type} License
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge
                          className={getComplianceBadgeClasses(licenseItem.compliance_color)}
                          variant="outline"
                        >
                          {licenseItem.compliance_status
                            .split("-")
                            .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
                            .join(" ")}
                        </Badge>
                        <span className="text-sm text-muted-foreground">
                          {licenseItem.days_until_expiration >= 0
                            ? `${licenseItem.days_until_expiration} days until renewal`
                            : `Expired ${Math.abs(licenseItem.days_until_expiration)} days ago`}
                        </span>
                      </div>
                    </div>

                    {/* Timeline bar */}
                    <div className="relative h-24 border-t-2 border-gray-300 dark:border-gray-700">
                      {/* Today marker */}
                      <div
                        className="absolute top-0 h-full w-0.5 bg-blue-500 z-10"
                        style={{ left: `${todayPosition}%` }}
                      >
                        <div className="absolute -top-4 left-1/2 transform -translate-x-1/2 text-xs font-medium text-blue-600 dark:text-blue-400">
                          Today
                        </div>
                      </div>

                      {/* License renewal marker */}
                      <LicenseMarker item={licenseItem} position={licensePosition} />

                      {/* CME progress bars */}
                      {items.map((item, index) => {
                        const itemPosition = getPositionPercentage(
                          item.expiration_date,
                          startDate,
                          endDate
                        )
                        return (
                          <CMEProgressBar
                            key={`${item.category}-${index}`}
                            item={item}
                            position={itemPosition}
                          />
                        )
                      })}
                    </div>

                    {/* CME Requirements List */}
                    {items.length > 0 ? (
                      <div className="space-y-2">
                        {items.map((item) => (
                          <div key={item.category} className="flex items-center justify-between text-sm">
                            <div className="flex items-center gap-2">
                              <span className="font-medium">{item.category}</span>
                              {item.is_complete && (
                                <Badge
                                  variant="outline"
                                  className="bg-green-50 text-green-700 border-green-200 dark:bg-green-900 dark:text-green-200 dark:border-green-700 text-xs"
                                >
                                  Complete
                                </Badge>
                              )}
                            </div>
                            <div className="flex items-center gap-4">
                              <span className="text-muted-foreground">
                                {item.earned.toFixed(1)} / {item.required.toFixed(1)} hours
                              </span>
                              <Progress
                                value={(item.earned / item.required) * 100}
                                className="w-24 h-1.5"
                                aria-label={`${item.category} progress`}
                              />
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="text-sm text-muted-foreground italic">
                        No CME requirements data available for this state
                      </div>
                    )}
                  </div>
                )
              })
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                <p>No licenses available</p>
                <p className="text-sm mt-2">Add licenses to see timeline view.</p>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Timeline View by Requirement Type */}
      {Object.keys(cmeByCategory).length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Timeline by Requirement Type</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-8">
              {Object.entries(cmeByCategory).map(([category, items]) => (
                <div key={category} className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold text-lg">{category}</h3>
                    <div className="text-sm text-muted-foreground">
                      {items.length} state{items.length !== 1 ? "s" : ""} requiring this
                    </div>
                  </div>

                  {/* Timeline bar */}
                  <div className="relative h-24 border-t-2 border-gray-300 dark:border-gray-700">
                    {/* Today marker */}
                    <div
                      className="absolute top-0 h-full w-0.5 bg-blue-500 z-10"
                      style={{ left: `${todayPosition}%` }}
                    >
                      <div className="absolute -top-4 left-1/2 transform -translate-x-1/2 text-xs font-medium text-blue-600 dark:text-blue-400">
                        Today
                      </div>
                    </div>

                    {/* License renewal markers for this category */}
                    {items.map((item, index) => {
                      const licenseItem = licenseItems.find((l) => l.state === item.state)
                      if (!licenseItem) return null

                      const licensePosition = getPositionPercentage(
                        licenseItem.expiration_date,
                        startDate,
                        endDate
                      )

                      return (
                        <div key={`${item.state}-${index}`}>
                          <LicenseMarker item={licenseItem} position={licensePosition} />
                          <CMEProgressBar item={item} position={licensePosition} />
                        </div>
                      )
                    })}
                  </div>

                  {/* States requiring this category */}
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {items.map((item) => {
                      const licenseItem = licenseItems.find((l) => l.state === item.state)
                      if (!licenseItem) return null

                      return (
                        <div
                          key={item.state}
                          className="border rounded-lg p-3 space-y-2"
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-medium text-sm">
                              {item.state_name} ({item.state})
                            </span>
                            {item.is_complete && (
                              <Badge
                                variant="outline"
                                className="bg-green-50 text-green-700 border-green-200 dark:bg-green-900 dark:text-green-200 dark:border-green-700 text-xs"
                              >
                                Complete
                              </Badge>
                            )}
                          </div>
                          <div className="flex items-center justify-between text-xs">
                            <span className="text-muted-foreground">Progress</span>
                            <span>
                              {item.earned.toFixed(1)} / {item.required.toFixed(1)} hours
                            </span>
                          </div>
                          <Progress
                            value={(item.earned / item.required) * 100}
                            className="h-1.5"
                            aria-label={`${item.state} ${item.category} progress`}
                          />
                          <div className="text-xs text-muted-foreground">
                            Due: {format(item.expiration_date, "MMM d, yyyy")}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

