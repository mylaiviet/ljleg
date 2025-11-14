"use client"

import { memo, useMemo } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import type { License } from "@/lib/types"
import { format, differenceInDays } from "date-fns"
import { AlertCircle, Clock, CheckCircle2 } from "lucide-react"

interface LicenseTimelineProps {
  licenses: License[]
  monthsAhead?: number
}

/**
 * Get urgency indicator for timeline
 */
function getUrgencyIndicator(daysUntilExpiration: number): {
  icon: string
  color: string
  text: string
} {
  if (daysUntilExpiration < 0) return { icon: "🔴", color: "text-red-600", text: "EXPIRED" }
  if (daysUntilExpiration < 30) return { icon: "🔴", color: "text-red-600", text: "URGENT" }
  if (daysUntilExpiration < 90) return { icon: "🟡", color: "text-yellow-600", text: "SOON" }
  return { icon: "🟢", color: "text-green-600", text: "OK" }
}

/**
 * License Timeline Component
 *
 * Displays licenses in chronological order by expiration date,
 * showing renewal schedule for the next X months.
 *
 * @param licenses - Array of licenses to display
 * @param monthsAhead - How many months ahead to show (default: 12)
 */
export const LicenseTimeline = memo(function LicenseTimeline({
  licenses,
  monthsAhead = 12,
}: LicenseTimelineProps) {
  // Sort licenses by expiration date and filter to relevant ones
  const sortedLicenses = useMemo(() => {
    const now = new Date()
    const futureDate = new Date(now.getTime() + monthsAhead * 30 * 24 * 60 * 60 * 1000)

    return licenses
      .map((license) => {
        const expirationDate = new Date(license.expiration_date)
        const daysUntilExpiration = differenceInDays(expirationDate, now)

        return {
          license,
          expirationDate,
          daysUntilExpiration,
        }
      })
      .filter((item) => {
        // Include any license (expired or not) within the future date range
        return item.expirationDate <= futureDate
      })
      .sort((a, b) => a.expirationDate.getTime() - b.expirationDate.getTime())
  }, [licenses, monthsAhead])

  if (sortedLicenses.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Renewal Timeline</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground text-center py-6">
            No licenses expiring in the next {monthsAhead} months
          </p>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Renewal Timeline (Next {monthsAhead} Months)</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="relative space-y-4">
          {/* Timeline line - only show if multiple licenses */}
          {sortedLicenses.length > 1 && (
            <div className="absolute left-6 top-8 bottom-0 w-0.5 bg-gradient-to-b from-gray-300 to-gray-100 dark:from-gray-600 dark:to-gray-800" />
          )}

          {/* Timeline items */}
          <div className="relative space-y-4">
            {sortedLicenses.map((item, index) => {
              const urgency = getUrgencyIndicator(item.daysUntilExpiration)
              const monthLabel = format(item.expirationDate, "MMM yyyy")
              const isExpired = item.daysUntilExpiration < 0

              return (
                <div key={item.license.id} className="relative flex gap-4">
                  {/* Timeline dot */}
                  <div className="relative pt-1 flex-shrink-0">
                    <div className="flex items-center justify-center w-12 h-12 rounded-full bg-white dark:bg-gray-900 border-2 border-gray-200 dark:border-gray-700 z-10 relative">
                      <span className="text-lg">{urgency.icon}</span>
                    </div>
                  </div>

                  {/* Content */}
                  <div className="flex-1 pt-1 pb-4">
                    <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
                      {/* Header */}
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <h3 className="font-semibold text-gray-900 dark:text-gray-50">
                              {item.license.state} {item.license.license_type}
                            </h3>
                            <Badge className={`${urgency.color} text-xs`} variant="secondary">
                              {urgency.text}
                            </Badge>
                          </div>
                          <p className="text-sm text-muted-foreground">
                            License #: {item.license.license_number}
                          </p>
                        </div>
                        <div className="text-right">
                          <p className="text-xs text-muted-foreground mb-1">Expiration</p>
                          <p className="font-semibold text-gray-900 dark:text-gray-50">
                            {format(item.expirationDate, "MMM d, yyyy")}
                          </p>
                        </div>
                      </div>

                      {/* Time remaining */}
                      <div className="bg-white dark:bg-gray-900 rounded p-2 text-sm">
                        {isExpired ? (
                          <div className="flex items-center gap-2 text-red-600 dark:text-red-400">
                            <AlertCircle className="h-4 w-4" />
                            <span className="font-medium">
                              Expired {Math.abs(item.daysUntilExpiration)} days ago
                            </span>
                          </div>
                        ) : item.daysUntilExpiration === 0 ? (
                          <div className="flex items-center gap-2 text-red-600 dark:text-red-400">
                            <AlertCircle className="h-4 w-4" />
                            <span className="font-medium">Expires today</span>
                          </div>
                        ) : item.daysUntilExpiration <= 30 ? (
                          <div className="flex items-center gap-2 text-red-600 dark:text-red-400">
                            <AlertCircle className="h-4 w-4" />
                            <span className="font-medium">{item.daysUntilExpiration} days remaining</span>
                          </div>
                        ) : item.daysUntilExpiration <= 90 ? (
                          <div className="flex items-center gap-2 text-yellow-600 dark:text-yellow-400">
                            <Clock className="h-4 w-4" />
                            <span className="font-medium">{item.daysUntilExpiration} days remaining</span>
                          </div>
                        ) : (
                          <div className="flex items-center gap-2 text-green-600 dark:text-green-400">
                            <CheckCircle2 className="h-4 w-4" />
                            <span className="font-medium">
                              {Math.ceil(item.daysUntilExpiration / 30)} months remaining
                            </span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>

          {/* Legend */}
          <div className="mt-6 pt-4 border-t border-gray-200 dark:border-gray-700">
            <p className="text-xs font-semibold text-muted-foreground mb-3">Legend:</p>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
              <div className="flex items-center gap-2">
                <span className="text-lg">🔴</span>
                <span>Urgent (&lt; 30d)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-lg">🟡</span>
                <span>Soon (&lt; 90d)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-lg">🟢</span>
                <span>OK (&gt; 90d)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-lg">⚫</span>
                <span>Expired</span>
              </div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  )
})

LicenseTimeline.displayName = "LicenseTimeline"
