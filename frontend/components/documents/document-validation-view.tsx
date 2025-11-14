"use client"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { useToast } from "@/components/ui/toast"
import {
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  Save,
  CheckCircle2,
  AlertCircle,
  FileText,
  Eye,
} from "lucide-react"
import { cn } from "@/lib/utils"
import { PDFPreview } from "./pdf-preview"
import {
  getOrderedFields,
  getFieldLabel,
  getFieldType,
} from "@/lib/document-field-config"
import type {
  ProcessedDocument,
  DocumentType,
  BoardCertificationData,
  StateLicenseData,
  ControlSubstanceData,
  DEAData,
  CMEData,
  OtherDocumentData,
} from "@/lib/types"

interface DocumentValidationViewProps {
  document: ProcessedDocument
  documentIndex: number
  totalDocuments: number
  completedCount: number
  onNext: () => void
  onPrevious: () => void
  onUpdateData: (data: Record<string, any>) => void
  onToggleVerification: (field: string) => void
  onBack: () => void
  onSave: () => void
  onSaveAll?: () => void
}

/**
 * Document Validation View Component
 *
 * Displays document preview and extracted data side-by-side for user validation.
 * Allows editing of extracted fields and verification checkbox for each field.
 */
export function DocumentValidationView({
  document,
  documentIndex,
  totalDocuments,
  completedCount,
  onNext,
  onPrevious,
  onUpdateData,
  onToggleVerification,
  onBack,
  onSave,
  onSaveAll,
}: DocumentValidationViewProps) {
  const { addToast } = useToast()
  const [isEditing, setIsEditing] = useState<Record<string, boolean>>({})
  const [isEditMode, setIsEditMode] = useState(false)
  const [isReviewed, setIsReviewed] = useState(false)

  const editableData = document.editable_data || {}
  const verifiedFields = document.verified_fields || new Set()
  const fieldConfidence = document.field_confidence || {}

  const getConfidenceColor = (confidence?: number) => {
    if (!confidence) return "text-gray-500"
    if (confidence >= 0.9) return "text-green-600"
    if (confidence >= 0.7) return "text-yellow-600"
    return "text-red-600"
  }

  const getConfidenceBadgeColor = (confidence?: number) => {
    if (!confidence) return "bg-gray-100 text-gray-800"
    if (confidence >= 0.9) return "bg-green-100 text-green-800"
    if (confidence >= 0.7) return "bg-yellow-100 text-yellow-800"
    return "bg-red-100 text-red-800"
  }

  const handleFieldChange = (field: string, value: any) => {
    onUpdateData({ [field]: value })
  }

  const handleFieldEdit = (field: string) => {
    setIsEditing((prev) => ({ ...prev, [field]: true }))
  }

  const handleFieldBlur = (field: string) => {
    setIsEditing((prev) => ({ ...prev, [field]: false }))
  }

  const renderField = (
    label: string,
    field: string,
    value: any,
    type: "text" | "date" | "number" = "text"
  ) => {
    const confidence = fieldConfidence[field]
    const isVerified = verifiedFields.has(field)
    const isLowConfidence = confidence !== undefined && confidence < 0.7

    return (
      <div
        key={field}
        className={cn(
          "border rounded-md p-3",
          isLowConfidence && "border-red-300 bg-red-50/50"
        )}
      >
        <div className="flex items-center justify-between mb-2">
          <Label className="text-sm font-medium flex items-center gap-2">
            {label}
            {isVerified && (
              <CheckCircle2 className="h-4 w-4 text-green-600" />
            )}
          </Label>
          <div className="flex items-center gap-2">
            {confidence !== undefined && (
              <Badge
                variant="outline"
                className={cn("text-xs", getConfidenceBadgeColor(confidence))}
              >
                {Math.round(confidence * 100)}%
              </Badge>
            )}
            {isEditMode && (
              <input
                type="checkbox"
                checked={isVerified}
                onChange={() => onToggleVerification(field)}
                className="h-4 w-4"
                title="Mark as verified"
              />
            )}
          </div>
        </div>
        <Input
          value={value || ""}
          onChange={(e) =>
            handleFieldChange(
              field,
              type === "number" ? parseFloat(e.target.value) || 0 : e.target.value
            )
          }
          onFocus={() => handleFieldEdit(field)}
          onBlur={() => handleFieldBlur(field)}
          type={type}
          step={type === "number" ? "0.1" : undefined}
          disabled={!isEditMode}
          className={cn(
            "font-mono text-sm",
            isLowConfidence && "border-red-300",
            !isEditMode && "bg-gray-50 cursor-not-allowed"
          )}
        />
        {isLowConfidence && (
          <div className="flex items-center gap-2 mt-2 text-xs text-red-600">
            <AlertCircle className="h-3 w-3" />
            Low confidence - please verify carefully
          </div>
        )}
      </div>
    )
  }

  const renderDocumentTypeFields = () => {
    const docType = document.document_type
    const data = editableData

    // Debug logging to help diagnose issues
    console.log('🔍 Document Validation Debug:', {
      documentType: docType,
      allData: data,
      hasCategory: 'category' in data,
      categoryValue: data.category,
    })

    if (!docType || !data) {
      return (
        <div className="text-center py-8 text-muted-foreground">
          <AlertCircle className="mx-auto h-12 w-12 mb-4" />
          <p>No extracted data available</p>
        </div>
      )
    }

    // Get ordered fields for this document type from configuration
    const orderedFields = getOrderedFields(docType, data)

    console.log('📋 Ordered fields to display:', orderedFields)

    // If no fields to display, show message
    if (orderedFields.length === 0) {
      return (
        <div className="text-center py-8 text-muted-foreground">
          <AlertCircle className="mx-auto h-12 w-12 mb-4" />
          <p>No fields to display for this document</p>
        </div>
      )
    }

    // Render fields using configuration
    return (
      <div className="space-y-2">
        {orderedFields.map((field) => {
          const label = getFieldLabel(field)
          const fieldType = getFieldType(field)
          let value = data[field]

          // Special handling for array fields (like schedules)
          if (fieldType === "array" && Array.isArray(value)) {
            value = value.join(", ")
          }

          // Render the field
          return renderField(label, field, value, fieldType as "text" | "date" | "number")
        })}
      </div>
    )
  }

  const getDocumentTypeLabel = (type: DocumentType | null): string => {
    if (!type) return "Unknown"
    const labels: Record<DocumentType, string> = {
      board_certification: "Board Certification",
      state_license: "State License",
      controlled_substance: "Controlled Substance Registration",
      dea: "DEA Registration",
      cme: "CME Certificate",
      drivers_license: "Driver's License",
      diploma: "Diploma",
      other: "Other Document",
    }
    return labels[type]
  }

  const hasNextDocument = documentIndex < totalDocuments - 1
  const hasPreviousDocument = documentIndex > 0

  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-6">
        <Button variant="ghost" onClick={onBack} className="mb-4">
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Upload
        </Button>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Validate Document</h1>
            <p className="text-muted-foreground mt-2">
              Review and verify the extracted information
            </p>
          </div>
          <div className="flex items-center gap-4">
            <Badge variant="outline" className="text-sm">
              {documentIndex + 1} of {completedCount} completed
            </Badge>
            <Badge variant="secondary" className="text-sm">
              {getDocumentTypeLabel(document.document_type)}
            </Badge>
          </div>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="mb-6">
        <div className="flex items-center justify-between text-sm text-muted-foreground mb-2">
          <span>Document {documentIndex + 1} of {totalDocuments}</span>
          <span>
            {Math.round(((documentIndex + 1) / completedCount) * 100)}% complete
          </span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-2">
          <div
            className="bg-primary h-2 rounded-full transition-all"
            style={{ width: `${((documentIndex + 1) / completedCount) * 100}%` }}
          />
        </div>
      </div>

      {/* Side-by-side Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Left: Document Preview */}
        <Card>
          <CardHeader>
            <CardTitle>Document Preview</CardTitle>
            <CardDescription>{document.file.name}</CardDescription>
          </CardHeader>
          <CardContent className="p-4">
            {document.file.type === "application/pdf" ? (
              // PDF Preview using native browser viewer
              <PDFPreview file={document.file} />
            ) : document.filePreview ? (
              // Image preview (JPG, PNG)
              <div className="border rounded-lg bg-gray-50 w-full overflow-hidden" style={{ height: '75vh' }}>
                <img
                  src={document.filePreview}
                  alt="Document preview"
                  className="w-full h-full object-contain"
                />
              </div>
            ) : (
              // Fallback for unsupported types
              <div className="border-2 border-dashed rounded-lg p-8 text-center">
                <FileText className="mx-auto h-16 w-16 text-muted-foreground mb-4" />
                <p className="text-sm font-medium">{document.file.name}</p>
                <p className="text-xs text-muted-foreground mt-2">
                  Preview not available for this file type
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Right: Extracted Data */}
        <Card>
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Extracted Data</CardTitle>
                <CardDescription className="mt-1">
                  {isEditMode
                    ? "Edit fields and check boxes to verify each field."
                    : "Click 'Edit' to modify fields or 'Reviewed & Accurate' to approve."}
                </CardDescription>
              </div>
              <div className="flex items-center gap-2">
                {!isReviewed && (
                  <Button
                    variant={isEditMode ? "secondary" : "outline"}
                    size="sm"
                    onClick={() => setIsEditMode(!isEditMode)}
                  >
                    {isEditMode ? "Cancel Edit" : "Edit"}
                  </Button>
                )}
                <Button
                  variant={isReviewed ? "secondary" : "default"}
                  size="sm"
                  onClick={() => {
                    setIsReviewed(!isReviewed)
                    if (!isReviewed) {
                      setIsEditMode(false)
                      addToast({
                        title: "Document Reviewed",
                        description: "Marked as reviewed and accurate",
                        variant: "success",
                      })
                    }
                  }}
                  className={cn(
                    isReviewed && "bg-green-600 hover:bg-green-700"
                  )}
                >
                  {isReviewed ? (
                    <>
                      <CheckCircle2 className="mr-2 h-4 w-4" />
                      Reviewed
                    </>
                  ) : (
                    "Mark as Reviewed"
                  )}
                </Button>
              </div>
            </div>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            {/* AI Accuracy Disclaimer */}
            <div className="flex items-center gap-2 p-3 bg-blue-50 dark:bg-blue-950/20 rounded-md text-sm mb-2 border border-blue-200 dark:border-blue-800">
              <AlertCircle className="h-4 w-4 text-blue-600 dark:text-blue-400 flex-shrink-0" />
              <span className="text-blue-800 dark:text-blue-200">
                Please review for accuracy. AI can make mistakes.
              </span>
            </div>

            {/* Extracted Fields */}
            <div className="space-y-2 max-h-[calc(100vh-400px)] overflow-y-auto pr-2">
              {renderDocumentTypeFields()}
            </div>

            {/* Overall Confidence */}
            {document.confidence_score && (
              <div className="mt-3 p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">Overall Confidence</span>
                  <Badge
                    variant="outline"
                    className={cn(getConfidenceBadgeColor(document.confidence_score))}
                  >
                    {Math.round(document.confidence_score * 100)}%
                  </Badge>
                </div>
              </div>
            )}

            {/* Warnings */}
            {document.warnings && document.warnings.length > 0 && (
              <div className="mt-3 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                <div className="flex items-start gap-2">
                  <AlertCircle className="h-4 w-4 text-yellow-600 mt-0.5" />
                  <div className="flex-1">
                    <p className="text-sm font-medium text-yellow-800">Warnings</p>
                    <ul className="mt-1 text-xs text-yellow-700 list-disc list-inside">
                      {document.warnings.map((warning, idx) => (
                        <li key={idx}>{warning}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Navigation and Actions */}
      <div className="space-y-4">
        {/* Primary Actions */}
        <div className="flex items-center justify-between">
          <Button variant="outline" onClick={onBack}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Upload
          </Button>

          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              onClick={onPrevious}
              disabled={!hasPreviousDocument}
            >
              <ChevronLeft className="mr-2 h-4 w-4" />
              Previous
            </Button>
            <Button onClick={onSave} className="min-w-[120px]">
              <Save className="mr-2 h-4 w-4" />
              Save This Document
            </Button>
            <Button
              variant="outline"
              onClick={onNext}
              disabled={!hasNextDocument}
            >
              Next
              <ChevronRight className="ml-2 h-4 w-4" />
            </Button>
          </div>
        </div>

        {/* Save All Option */}
        {onSaveAll && totalDocuments > 1 && (
          <div className="border-t pt-4">
            <div className="flex items-center justify-center gap-4">
              <p className="text-sm text-muted-foreground">
                Done reviewing? Save all {completedCount} document{completedCount !== 1 ? 's' : ''} at once:
              </p>
              <Button
                onClick={onSaveAll}
                className="bg-green-600 hover:bg-green-700"
                size="lg"
              >
                <CheckCircle2 className="mr-2 h-5 w-5" />
                Save All Documents ({completedCount})
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

