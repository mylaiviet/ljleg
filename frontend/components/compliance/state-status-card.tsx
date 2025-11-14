"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import type { StateComplianceStatus } from "@/lib/types"
import { format, differenceInDays, parseISO } from "date-fns"

interface StateStatusCardProps {
  state: StateComplianceStatus
}

/**
 * Gets badge variant based on compliance color.
 *
 * @param color - Compliance color (green, yellow, red)
 * @returns Badge variant class names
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
 * Gets progress bar color based on compliance status.
 *
 * @param status - Compliance status
 * @returns Progress bar color class
 */
function getProgressColor(status: string): string {
  switch (status) {
    case "compliant":
      return "bg-green-500"
    case "at-risk":
      return "bg-yellow-500"
    case "non-compliant":
    case "expired":
      return "bg-red-500"
    default:
      return "bg-gray-500"
  }
}

/**
 * Formats days until expiration with appropriate message.
 *
 * @param days - Days until expiration (can be negative if expired)
 * @returns Formatted string
 */
function formatDaysUntilExpiration(days: number): string {
  if (days < 0) {
    return `Expired ${Math.abs(days)} day${Math.abs(days) === 1 ? "" : "s"} ago`
  }
  if (days === 0) {
    return "Expires today"
  }
  if (days === 1) {
    return "Expires tomorrow"
  }
  if (days <= 30) {
    return `Expires in ${days} days`
  }
  if (days <= 90) {
    return `Expires in ${days} days`
  }
  return `Expires in ${Math.floor(days / 30)} month${Math.floor(days / 30) === 1 ? "" : "s"}`
}

/**
 * State compliance status card component.
 *
 * Displays per-state compliance status with CME progress, expiration info,
 * and action items.
 *
 * @param state - State compliance status data
 */
export function StateStatusCard({ state }: StateStatusCardProps) {
  const expirationDate = parseISO(state.expiration_date)
  const daysUntilExpiration = state.days_until_expiration

  return (
    <Card className="w-full">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-lg font-semibold">
              {state.state_name} ({state.state})
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-1">
              {state.license_type} License
            </p>
          </div>
          <Badge
            className={getComplianceBadgeClasses(state.compliance_color)}
            variant="outline"
          >
            {state.compliance_status
              .split("-")
              .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
              .join(" ")}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* CME Progress */}
        <div className="space-y-2">
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">CME Progress</span>
            <span className="font-medium">
              {state.total_cme_earned.toFixed(1)} / {state.total_cme_required.toFixed(1)} hours
              <span className="text-muted-foreground ml-1">
                ({state.cme_percentage.toFixed(1)}%)
              </span>
            </span>
          </div>
          <Progress
            value={Math.min(state.cme_percentage, 100)}
            className="h-2"
            aria-label={`CME progress: ${state.cme_percentage.toFixed(1)}%`}
          />
        </div>

        {/* License Expiration */}
        <div className="flex items-center justify-between text-sm border-t pt-3">
          <span className="text-muted-foreground">License Expiration</span>
          <div className="text-right">
            <div className="font-medium">
              {format(expirationDate, "MMM d, yyyy")}
            </div>
            <div
              className={`text-xs mt-1 ${
                daysUntilExpiration < 90
                  ? "text-red-600 dark:text-red-400"
                  : daysUntilExpiration < 180
                    ? "text-yellow-600 dark:text-yellow-400"
                    : "text-muted-foreground"
              }`}
            >
              {formatDaysUntilExpiration(daysUntilExpiration)}
            </div>
          </div>
        </div>

        {/* License Status */}
        <div className="flex items-center justify-between text-sm border-t pt-3">
          <span className="text-muted-foreground">License Status</span>
          <Badge
            variant="outline"
            className={
              state.license_status === "active"
                ? "bg-green-50 text-green-700 border-green-200 dark:bg-green-900 dark:text-green-200 dark:border-green-700"
                : "bg-gray-50 text-gray-700 border-gray-200 dark:bg-gray-800 dark:text-gray-200 dark:border-gray-700"
            }
          >
            {state.license_status.charAt(0).toUpperCase() +
              state.license_status.slice(1)}
          </Badge>
        </div>

        {/* Action Items */}
        {state.action_items && state.action_items.length > 0 && (
          <div className="border-t pt-3 space-y-2">
            <h4 className="text-sm font-medium text-muted-foreground">
              Action Items
            </h4>
            <ul className="space-y-1.5">
              {state.action_items.map((item, index) => (
                <li
                  key={index}
                  className="text-sm flex items-start gap-2"
                  role="listitem"
                >
                  <span className="mt-0.5 flex-shrink-0" aria-hidden="true">
                    {item.includes("✅") ? "✅" : item.includes("🟡") ? "🟡" : item.includes("🔴") ? "🔴" : "•"}
                  </span>
                  <span className="flex-1">{item.replace(/[✅🟡🔴]/g, "").trim()}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

