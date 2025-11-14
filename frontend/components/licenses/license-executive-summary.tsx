"use client"

import { memo, useMemo } from "react"
import { Card, CardContent } from "@/components/ui/card"
import type { License } from "@/lib/types"
import { differenceInDays } from "date-fns"
import { AlertCircle, CheckCircle2, Clock, FileText } from "lucide-react"

interface LicenseExecutiveSummaryProps {
  licenses: License[]
}

/**
 * License Executive Summary Component
 *
 * Displays high-level metrics for license portfolio:
 * - Total licenses
 * - Active licenses
 * - Licenses expiring soon (30-90 days)
 * - Expired licenses
 *
 * @param licenses - Array of licenses to analyze
 */
export const LicenseExecutiveSummary = memo(function LicenseExecutiveSummary({
  licenses,
}: LicenseExecutiveSummaryProps) {
  const stats = useMemo(() => {
    const now = new Date()

    let total = 0
    let active = 0
    let expiringSoon = 0
    let expired = 0
    let states = new Set<string>()

    licenses.forEach((license) => {
      total++
      states.add(license.state)

      if (license.status === "active") {
        active++
      }

      const daysUntilExpiration = differenceInDays(new Date(license.expiration_date), now)

      if (daysUntilExpiration < 0) {
        expired++
      } else if (daysUntilExpiration < 90 && daysUntilExpiration >= 0) {
        expiringSoon++
      }
    })

    // Calculate overall health score
    let healthScore = 100
    healthScore -= expired * 30 // Deduct 30 points per expired license
    healthScore -= expiringSoon * 10 // Deduct 10 points per license expiring soon
    healthScore = Math.max(0, Math.round(healthScore))

    return {
      total,
      active,
      expiringSoon,
      expired,
      states: states.size,
      healthScore,
      healthStatus:
        healthScore >= 85
          ? { label: "EXCELLENT", color: "text-green-600 dark:text-green-400", bg: "bg-green-50 dark:bg-green-950/20" }
          : healthScore >= 70
            ? { label: "GOOD", color: "text-yellow-600 dark:text-yellow-400", bg: "bg-yellow-50 dark:bg-yellow-950/20" }
            : { label: "NEEDS ATTENTION", color: "text-red-600 dark:text-red-400", bg: "bg-red-50 dark:bg-red-950/20" },
    }
  }, [licenses])

  return (
    <div className="space-y-4">
      {/* Health Score Card */}
      <Card className={`border-2 ${stats.healthStatus.bg}`}>
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-muted-foreground mb-1">License Portfolio Health</p>
              <div className="flex items-baseline gap-2">
                <span className={`text-4xl font-bold ${stats.healthStatus.color}`}>
                  {stats.healthScore}%
                </span>
                <span className={`text-lg font-semibold ${stats.healthStatus.color}`}>
                  {stats.healthStatus.label}
                </span>
              </div>
            </div>
            <div className={`text-6xl ${stats.healthStatus.color} opacity-20`}>
              <CheckCircle2 className="h-16 w-16" />
            </div>
          </div>

          {/* Health bar */}
          <div className="mt-4">
            <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
              <div
                className={`h-full transition-all duration-300 ${
                  stats.healthScore >= 85
                    ? "bg-green-500"
                    : stats.healthScore >= 70
                      ? "bg-yellow-500"
                      : "bg-red-500"
                }`}
                style={{ width: `${stats.healthScore}%` }}
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {/* Total Licenses */}
        <Card>
          <CardContent className="pt-6 pb-4">
            <div className="text-center">
              <div className="flex justify-center mb-2">
                <FileText className="h-5 w-5 text-blue-600 dark:text-blue-400" />
              </div>
              <p className="text-2xl font-bold text-gray-900 dark:text-gray-50">
                {stats.total}
              </p>
              <p className="text-xs text-muted-foreground mt-1">Total Licenses</p>
            </div>
          </CardContent>
        </Card>

        {/* Active Licenses */}
        <Card>
          <CardContent className="pt-6 pb-4">
            <div className="text-center">
              <div className="flex justify-center mb-2">
                <CheckCircle2 className="h-5 w-5 text-green-600 dark:text-green-400" />
              </div>
              <p className="text-2xl font-bold text-green-600 dark:text-green-400">
                {stats.active}
              </p>
              <p className="text-xs text-muted-foreground mt-1">Active</p>
            </div>
          </CardContent>
        </Card>

        {/* Expiring Soon */}
        <Card>
          <CardContent className="pt-6 pb-4">
            <div className="text-center">
              <div className="flex justify-center mb-2">
                <Clock className="h-5 w-5 text-yellow-600 dark:text-yellow-400" />
              </div>
              <p className="text-2xl font-bold text-yellow-600 dark:text-yellow-400">
                {stats.expiringSoon}
              </p>
              <p className="text-xs text-muted-foreground mt-1">Expiring Soon</p>
              <p className="text-xs text-muted-foreground">within 90 days</p>
            </div>
          </CardContent>
        </Card>

        {/* Expired */}
        <Card>
          <CardContent className="pt-6 pb-4">
            <div className="text-center">
              <div className="flex justify-center mb-2">
                <AlertCircle className="h-5 w-5 text-red-600 dark:text-red-400" />
              </div>
              <p className="text-2xl font-bold text-red-600 dark:text-red-400">
                {stats.expired}
              </p>
              <p className="text-xs text-muted-foreground mt-1">Expired</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* States Licensed */}
      <Card>
        <CardContent className="pt-4 pb-4">
          <p className="text-xs text-muted-foreground mb-1">States Licensed In</p>
          <p className="text-lg font-semibold text-gray-900 dark:text-gray-50">
            {stats.states} {stats.states === 1 ? "state" : "states"}
          </p>
        </CardContent>
      </Card>
    </div>
  )
})

LicenseExecutiveSummary.displayName = "LicenseExecutiveSummary"
