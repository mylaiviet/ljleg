"use client"

import { useState, useEffect } from "react"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { ConfidenceBadge } from "@/components/documents/confidence-badge"
import { Tooltip } from "@/components/ui/tooltip"
import { AlertTriangle, CheckCircle2, Edit2, AlertCircle } from "lucide-react"
import { cn } from "@/lib/utils"

/**
 * Field completeness indicator props.
 */
interface CompletenessIndicatorProps {
  present: number
  total: number
  missing?: string[]
}

/**
 * Document field props.
 */
interface DocumentFieldProps {
  label: string
  field: string
  value: any
  type?: "text" | "date" | "number"
  confidence?: number
  isPresent?: boolean
  isVerified?: boolean
  isLowConfidence?: boolean
  onValueChange?: (field: string, value: any) => void
  onVerify?: (field: string) => void
  className?: string
}

/**
 * Document fields component props.
 */
export interface DocumentFieldsProps {
  fields: DocumentFieldProps[]
  completeness?: CompletenessIndicatorProps
  onFieldChange?: (field: string, value: any) => void
  onFieldVerify?: (field: string) => void
  className?: string
}

/**
 * Field completeness indicator component.
 *
 * Displays "8/12 fields captured" with visual progress.
 */
export function CompletenessIndicator({
  present,
  total,
  missing = [],
}: CompletenessIndicatorProps) {
  const percentage = Math.round((present / total) * 100)
  const isComplete = present === total

  return (
    <div className="flex items-center gap-3 p-3 bg-blue-50 dark:bg-blue-950/20 rounded-lg border border-blue-200 dark:border-blue-800">
      <div className="flex-1">
        <div className="flex items-center justify-between mb-1">
          <span className="text-sm font-medium text-blue-900 dark:text-blue-100">
            Field Completeness
          </span>
          <span className="text-sm font-semibold text-blue-900 dark:text-blue-100">
            {present}/{total} fields captured
          </span>
        </div>
        <div className="w-full bg-blue-200 dark:bg-blue-900 rounded-full h-2">
          <div
            className={cn(
              "h-2 rounded-full transition-all",
              isComplete
                ? "bg-green-500"
                : percentage >= 75
                  ? "bg-blue-500"
                  : percentage >= 50
                    ? "bg-yellow-500"
                    : "bg-red-500"
            )}
            style={{ width: `${percentage}%` }}
          />
        </div>
        {missing.length > 0 && (
          <p className="text-xs text-blue-700 dark:text-blue-300 mt-1">
            Missing: {missing.join(", ")}
          </p>
        )}
      </div>
    </div>
  )
}

/**
 * Individual document field component.
 *
 * Displays field with confidence badge, edit capability, and verification checkbox.
 * Low-confidence fields are prominently highlighted and editable.
 */
export function DocumentField({
  label,
  field,
  value,
  type = "text",
  confidence,
  isPresent = true,
  isVerified = false,
  isLowConfidence = false,
  onValueChange,
  onVerify,
  className,
}: DocumentFieldProps) {
  const [isEditing, setIsEditing] = useState(false)
  const [editValue, setEditValue] = useState(value || "")

  const handleSave = () => {
    if (onValueChange) {
      const finalValue = type === "number" ? parseFloat(editValue) || 0 : editValue
      onValueChange(field, finalValue)
    }
    setIsEditing(false)
  }

  // Update editValue when value prop changes
  useEffect(() => {
    if (!isEditing) {
      setEditValue(value || "")
    }
  }, [value, isEditing])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      handleSave()
    } else if (e.key === "Escape") {
      setEditValue(value || "")
      setIsEditing(false)
    }
  }

  return (
    <div
      className={cn(
        "border rounded-lg p-4 transition-all",
        isLowConfidence && "border-red-300 dark:border-red-700 bg-red-50/50 dark:bg-red-950/20",
        !isPresent && "border-dashed border-gray-300 dark:border-gray-700 bg-gray-50/50 dark:bg-gray-900/20",
        isVerified && !isLowConfidence && "border-green-200 dark:border-green-800",
        className
      )}
    >
      <div className="flex items-center justify-between mb-2">
        <Label className="text-sm font-medium flex items-center gap-2">
          {label}
          {!isPresent && (
            <Badge variant="outline" className="text-xs bg-gray-100 dark:bg-gray-800">
              Missing
            </Badge>
          )}
          {isVerified && (
            <Tooltip content="Field verified">
              <CheckCircle2 className="h-4 w-4 text-green-600 dark:text-green-400" />
            </Tooltip>
          )}
        </Label>
        <div className="flex items-center gap-2">
          {confidence !== undefined && (
            <ConfidenceBadge confidence={confidence} showIcon={isLowConfidence} size="sm" />
          )}
          {isLowConfidence && (
            <Tooltip content="Low confidence - please verify carefully">
              <AlertTriangle className="h-4 w-4 text-red-600 dark:text-red-400" />
            </Tooltip>
          )}
          {onVerify && (
            <input
              type="checkbox"
              checked={isVerified}
              onChange={() => onVerify(field)}
              className="h-4 w-4 cursor-pointer"
              title="Mark as verified"
            />
          )}
        </div>
      </div>

      {isEditing ? (
        <div className="space-y-2">
          <Input
            value={editValue}
            onChange={(e) => setEditValue(e.target.value)}
            onBlur={handleSave}
            onKeyDown={handleKeyDown}
            type={type}
            step={type === "number" ? "0.1" : undefined}
            className={cn(
              "font-mono text-sm",
              isLowConfidence && "border-red-300 dark:border-red-700"
            )}
            autoFocus
          />
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <span>Press Enter to save, Esc to cancel</span>
          </div>
        </div>
      ) : (
        <div className="flex items-center justify-between">
          <div
            className={cn(
              "flex-1 font-mono text-sm",
              !isPresent && "text-muted-foreground italic",
              isLowConfidence && "text-red-700 dark:text-red-300 font-semibold"
            )}
          >
            {isPresent ? (value || <span className="text-muted-foreground">—</span>) : (
              <span className="text-muted-foreground italic">Not captured</span>
            )}
          </div>
          {onValueChange && (
            <Tooltip content="Click to edit">
              <button
                onClick={() => setIsEditing(true)}
                className={cn(
                  "ml-2 p-1 rounded hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors",
                  isLowConfidence && "text-red-600 dark:text-red-400"
                )}
                aria-label={`Edit ${label}`}
              >
                <Edit2 className="h-4 w-4" />
              </button>
            </Tooltip>
          )}
        </div>
      )}

      {isLowConfidence && (
        <div className="flex items-center gap-2 mt-2 text-xs text-red-600 dark:text-red-400">
          <AlertCircle className="h-3 w-3" />
          <span>Low confidence - please verify carefully</span>
        </div>
      )}
    </div>
  )
}

/**
 * Document fields component.
 *
 * Displays all document fields with completeness indicator, confidence badges,
 * and editable low-confidence fields.
 */
export function DocumentFields({
  fields,
  completeness,
  onFieldChange,
  onFieldVerify,
  className,
}: DocumentFieldsProps) {
  return (
    <div className={cn("space-y-4", className)}>
      {completeness && (
        <CompletenessIndicator
          present={completeness.present}
          total={completeness.total}
          missing={completeness.missing}
        />
      )}

      <div className="space-y-3">
        {fields.map((field) => (
          <DocumentField
            key={field.field}
            {...field}
            onValueChange={onFieldChange}
            onVerify={onFieldVerify}
          />
        ))}
      </div>
    </div>
  )
}

