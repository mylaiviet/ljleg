"use client"

import { memo } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import type { License } from "@/lib/types"
import { format, differenceInDays } from "date-fns"
import { AlertCircle, CheckCircle2, Clock } from "lucide-react"

interface LicensePortfolioCardProps {
  license: License
  onRenew?: (license: License) => void
  onEdit?: (license: License) => void
  onDelete?: (license: License) => void
}

/**
 * Get urgency level based on days until expiration
 */
function getUrgency(daysUntilExpiration: number): "critical" | "warning" | "good" {
  if (daysUntilExpiration < 0) return "critical" // Expired
  if (daysUntilExpiration < 30) return "critical"
  if (daysUntilExpiration < 90) return "warning"
  return "good"
}

/**
 * Get colors based on urgency
 */
function getUrgencyColors(urgency: "critical" | "warning" | "good") {
  switch (urgency) {
    case "critical":
      return {
        border: "border-l-4 border-red-500",
        bg: "bg-red-50 dark:bg-red-950/20",
        badge: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
        badgeText: "URGENT",
        icon: "text-red-600",
        button: "bg-red-600 hover:bg-red-700 text-white",
      }
    case "warning":
      return {
        border: "border-l-4 border-yellow-500",
        bg: "bg-yellow-50 dark:bg-yellow-950/20",
        badge: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200",
        badgeText: "EXPIRING SOON",
        icon: "text-yellow-600",
        button: "bg-yellow-600 hover:bg-yellow-700 text-white",
      }
    case "good":
      return {
        border: "border-l-4 border-green-500",
        bg: "bg-green-50 dark:bg-green-950/20",
        badge: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
        badgeText: "ACTIVE",
        icon: "text-green-600",
        button: "bg-green-600 hover:bg-green-700 text-white",
      }
  }
}

/**
 * License Portfolio Card Component
 *
 * Displays a single license with urgency-based visual hierarchy.
 * Shows expiration status prominently with action buttons.
 *
 * @param license - License object to display
 * @param onRenew - Callback when renew button is clicked
 * @param onEdit - Callback when edit button is clicked
 * @param onDelete - Callback when delete button is clicked
 */
export const LicensePortfolioCard = memo(function LicensePortfolioCard({
  license,
  onRenew,
  onEdit,
  onDelete,
}: LicensePortfolioCardProps) {
  const daysUntilExpiration = differenceInDays(new Date(license.expiration_date), new Date())
  const urgency = getUrgency(daysUntilExpiration)
  const colors = getUrgencyColors(urgency)
  const isExpired = daysUntilExpiration < 0
  const expirationDate = new Date(license.expiration_date)

  return (
    <Card className={`${colors.border} ${colors.bg}`}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1">
              <CardTitle className="text-xl font-bold text-gray-900 dark:text-gray-50">
                {license.state}
              </CardTitle>
              <Badge className={colors.badge} variant="outline">
                {colors.badgeText}
              </Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              {license.license_type} License • {license.license_number}
            </p>
          </div>
          <div className={`flex-shrink-0 ${colors.icon}`}>
            {urgency === "critical" && <AlertCircle className="h-6 w-6" />}
            {urgency === "warning" && <Clock className="h-6 w-6" />}
            {urgency === "good" && <CheckCircle2 className="h-6 w-6" />}
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Expiration Status */}
        <div className="bg-white dark:bg-gray-900 rounded-lg p-3 border border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
              Expiration Date
            </span>
            <time dateTime={license.expiration_date} className="text-sm font-semibold text-gray-900 dark:text-gray-50">
              {format(expirationDate, "MMM d, yyyy")}
            </time>
          </div>
          <div className="text-sm">
            {isExpired ? (
              <span className="text-red-600 dark:text-red-400 font-semibold">
                🔴 Expired {Math.abs(daysUntilExpiration)} days ago
              </span>
            ) : daysUntilExpiration === 0 ? (
              <span className="text-red-600 dark:text-red-400 font-semibold">
                ⚠️ Expires today
              </span>
            ) : daysUntilExpiration === 1 ? (
              <span className="text-red-600 dark:text-red-400 font-semibold">
                ⚠️ Expires tomorrow
              </span>
            ) : daysUntilExpiration <= 30 ? (
              <span className="text-red-600 dark:text-red-400 font-semibold">
                🔴 {daysUntilExpiration} days remaining
              </span>
            ) : daysUntilExpiration <= 90 ? (
              <span className="text-yellow-600 dark:text-yellow-400 font-semibold">
                ⏰ {daysUntilExpiration} days remaining
              </span>
            ) : (
              <span className="text-green-600 dark:text-green-400 font-semibold">
                ✅ {Math.ceil(daysUntilExpiration / 30)} months remaining
              </span>
            )}
          </div>
        </div>

        {/* Issue and Renewal Cycle Info */}
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div>
            <p className="text-xs text-muted-foreground mb-1">Issue Date</p>
            <time dateTime={license.issue_date} className="font-medium text-gray-900 dark:text-gray-50">
              {format(new Date(license.issue_date), "MMM d, yyyy")}
            </time>
          </div>
          <div>
            <p className="text-xs text-muted-foreground mb-1">Renewal Cycle</p>
            <p className="font-medium text-gray-900 dark:text-gray-50">
              {license.renewal_cycle_months} months
            </p>
          </div>
        </div>

        {/* License Status */}
        <div className="text-sm">
          <p className="text-xs text-muted-foreground mb-1">License Status</p>
          <Badge
            variant="outline"
            className={
              license.status === "active"
                ? "bg-green-50 text-green-700 border-green-200 dark:bg-green-900 dark:text-green-200 dark:border-green-700"
                : license.status === "expired"
                  ? "bg-red-50 text-red-700 border-red-200 dark:bg-red-900 dark:text-red-200 dark:border-red-700"
                  : "bg-gray-50 text-gray-700 border-gray-200 dark:bg-gray-800 dark:text-gray-200 dark:border-gray-700"
            }
          >
            {license.status.charAt(0).toUpperCase() + license.status.slice(1)}
          </Badge>
        </div>

        {/* Action Buttons */}
        <div className="flex gap-2 pt-2">
          {(urgency === "critical" || isExpired) && onRenew && (
            <Button
              onClick={() => onRenew(license)}
              className={`flex-1 ${colors.button}`}
              aria-label={`Renew ${license.state} license`}
            >
              {isExpired ? "Renew Expired License" : "Renew Now"}
            </Button>
          )}
          {onEdit && (
            <Button
              onClick={() => onEdit(license)}
              variant="outline"
              className="flex-1"
              aria-label={`Edit ${license.state} license`}
            >
              Edit
            </Button>
          )}
          {onDelete && (
            <Button
              onClick={() => onDelete(license)}
              variant="ghost"
              className="flex-1 text-red-600 hover:text-red-700 hover:bg-red-50 dark:hover:bg-red-950"
              aria-label={`Delete ${license.state} license`}
            >
              Delete
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  )
})

LicensePortfolioCard.displayName = "LicensePortfolioCard"
