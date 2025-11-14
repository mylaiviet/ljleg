"use client"

import { Badge } from "@/components/ui/badge"
import { Tooltip } from "@/components/ui/tooltip"
import { AlertTriangle, CheckCircle2, AlertCircle } from "lucide-react"
import { cn } from "@/lib/utils"

/**
 * Confidence badge component with visual warnings.
 *
 * Displays confidence score with color-coded badge and warning icon for low confidence.
 *
 * @param {number} confidence - Confidence score (0-1)
 * @param {boolean} showIcon - Whether to show warning icon for low confidence
 * @param {string} className - Additional CSS classes
 */
interface ConfidenceBadgeProps {
  confidence: number
  showIcon?: boolean
  className?: string
  size?: "sm" | "md" | "lg"
}

export function ConfidenceBadge({
  confidence,
  showIcon = true,
  className,
  size = "md",
}: ConfidenceBadgeProps) {
  const percentage = Math.round(confidence * 100)

  const getConfidenceLevel = (conf: number): {
    level: "high" | "medium" | "low"
    color: string
    bgColor: string
    icon?: React.ReactNode
  } => {
    if (conf >= 0.9) {
      return {
        level: "high",
        color: "text-green-800 dark:text-green-200",
        bgColor: "bg-green-100 dark:bg-green-900/30 border-green-300 dark:border-green-700",
        icon: <CheckCircle2 className="h-3 w-3" />,
      }
    }
    if (conf >= 0.7) {
      return {
        level: "medium",
        color: "text-yellow-800 dark:text-yellow-200",
        bgColor: "bg-yellow-100 dark:bg-yellow-900/30 border-yellow-300 dark:border-yellow-700",
        icon: <AlertCircle className="h-3 w-3" />,
      }
    }
    return {
      level: "low",
      color: "text-red-800 dark:text-red-200",
      bgColor: "bg-red-100 dark:bg-red-900/30 border-red-300 dark:border-red-700",
      icon: <AlertTriangle className="h-3 w-3" />,
    }
  }

  const { level, color, bgColor, icon } = getConfidenceLevel(confidence)

  const sizeClasses = {
    sm: "text-xs px-1.5 py-0.5",
    md: "text-xs px-2 py-1",
    lg: "text-sm px-2.5 py-1.5",
  }

  const badgeContent = (
    <Badge
      variant="outline"
      className={cn(
        "inline-flex items-center gap-1.5 border font-semibold",
        color,
        bgColor,
        sizeClasses[size],
        className
      )}
    >
      {showIcon && level === "low" && icon}
      <span>{percentage}%</span>
      {level === "low" && <span className="ml-0.5">⚠️</span>}
    </Badge>
  )

  const tooltipContent = `Confidence: ${percentage}% - ${
    level === "high"
      ? "High confidence - likely accurate"
      : level === "medium"
        ? "Medium confidence - please review"
        : "Low confidence - requires verification"
  }`

  return (
    <Tooltip content={tooltipContent} side="top">
      {badgeContent}
    </Tooltip>
  )
}

