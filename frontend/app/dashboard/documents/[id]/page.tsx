"use client"

import { useState, useEffect } from "react"
import { useRouter, useParams } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { DocumentFields } from "@/components/documents/document-fields"
import { ConfidenceBadge } from "@/components/documents/confidence-badge"
import { useToast } from "@/components/ui/toast"
import { useDocument, getDocumentDownloadUrl } from "@/hooks/use-documents"
import {
  ArrowLeft,
  Save,
  CheckCircle2,
  AlertCircle,
  FileText,
  AlertTriangle,
  Edit2,
  Download,
  Eye,
} from "lucide-react"
import { cn } from "@/lib/utils"
import type { ExtractedDocumentData } from "@/hooks/use-document-upload"

/**
 * Document Review Page for flagged documents.
 *
 * Features:
 * - Confidence badge with visual warnings
 * - Field completeness indicator
 * - Editable low-confidence fields
 * - Tooltips showing confidence scores
 * - Visual distinction for present vs. missing fields
 * - Review workflow UI
 *
 * Note: Auth and layout handled by parent dashboard/layout.tsx
 */
function DocumentReviewPageContent() {
  const router = useRouter()
  const params = useParams()
  const documentId = params.id as string
  const { addToast } = useToast()
  const { document, isLoading: isLoadingDocument, updateDocumentAsync, isUpdating } = useDocument(documentId)

  // State for managing editable fields
  const [editableData, setEditableData] = useState<Record<string, any>>({})
  const [verifiedFields, setVerifiedFields] = useState<Set<string>>(new Set())

  // Initialize editable data when document loads
  useEffect(() => {
    if (document?.extracted_data) {
      setEditableData(document.extracted_data as Record<string, any>)
    }
  }, [document])

  const handleFieldChange = (field: string, value: any) => {
    setEditableData((prev) => ({ ...prev, [field]: value }))
    // Remove from verified fields if changed
    setVerifiedFields((prev) => {
      const newSet = new Set(prev)
      newSet.delete(field)
      return newSet
    })
  }

  const handleFieldVerify = (field: string) => {
    setVerifiedFields((prev) => {
      const newSet = new Set(prev)
      if (newSet.has(field)) {
        newSet.delete(field)
      } else {
        newSet.add(field)
      }
      return newSet
    })
  }

  const handleSave = async () => {
    try {
      await updateDocumentAsync({
        extracted_data: editableData,
        document_status: "review",
        reviewed_at: new Date().toISOString(),
        document_metadata: {
          verified_fields: Array.from(verifiedFields),
        },
      })
      addToast({
        title: "Document saved",
        description: "Your changes have been saved successfully.",
        variant: "success",
      })
      router.push("/dashboard/documents")
    } catch (error) {
      addToast({
        title: "Error saving document",
        description: error instanceof Error ? error.message : "Failed to save changes. Please try again.",
        variant: "error",
      })
    }
  }

  if (isLoadingDocument || !document) {
    return (
      <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-center h-64">
          <div className="text-center">
            <FileText className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
            <p className="text-muted-foreground">Loading document...</p>
          </div>
        </div>
      </div>
    )
  }

  // Extract confidence scores from document metadata or extracted data
  const confidenceScores = (document.extracted_data as any)?.confidence_scores || {}

  // Determine document type based on available fields
  const isCME = editableData.title !== undefined
  const documentType = isCME ? "CME Certificate" : "License"

  // Get all fields for display
  const allFields = isCME
    ? [
        {
          label: "Title",
          field: "title",
          value: editableData.title,
          confidence: confidenceScores.title,
          isPresent: !!editableData.title,
          isVerified: verifiedFields.has("title"),
          isLowConfidence:
            confidenceScores.title !== undefined &&
            confidenceScores.title < 0.7,
        },
        {
          label: "Provider",
          field: "provider",
          value: editableData.provider,
          confidence: confidenceScores.provider,
          isPresent: !!editableData.provider,
          isVerified: verifiedFields.has("provider"),
          isLowConfidence:
            confidenceScores.provider !== undefined &&
            confidenceScores.provider < 0.7,
        },
        {
          label: "Category",
          field: "category",
          value: editableData.category,
          confidence: confidenceScores.category,
          isPresent: !!editableData.category,
          isVerified: verifiedFields.has("category"),
          isLowConfidence:
            confidenceScores.category !== undefined &&
            confidenceScores.category < 0.7,
        },
        {
          label: "Activity Type",
          field: "activity_type",
          value: editableData.activity_type,
          confidence: confidenceScores.activity_type,
          isPresent: !!editableData.activity_type,
          isVerified: verifiedFields.has("activity_type"),
          isLowConfidence:
            confidenceScores.activity_type !== undefined &&
            confidenceScores.activity_type < 0.7,
        },
        {
          label: "Credits",
          field: "credits",
          value: editableData.credits,
          type: "number" as const,
          confidence: confidenceScores.credits,
          isPresent: editableData.credits !== undefined,
          isVerified: verifiedFields.has("credits"),
          isLowConfidence:
            confidenceScores.credits !== undefined &&
            confidenceScores.credits < 0.7,
        },
        {
          label: "Completion Date",
          field: "completion_date",
          value: editableData.completion_date,
          type: "date" as const,
          confidence: confidenceScores.completion_date,
          isPresent: !!editableData.completion_date,
          isVerified: verifiedFields.has("completion_date"),
          isLowConfidence:
            confidenceScores.completion_date !== undefined &&
            confidenceScores.completion_date < 0.7,
        },
        {
          label: "State",
          field: "state",
          value: editableData.state,
          isPresent: !!editableData.state,
          isVerified: verifiedFields.has("state"),
        },
        {
          label: "Certificate Number",
          field: "certificate_number",
          value: editableData.certificate_number,
          isPresent: !!editableData.certificate_number,
          isVerified: verifiedFields.has("certificate_number"),
        },
        {
          label: "Notes",
          field: "notes",
          value: editableData.notes,
          isPresent: !!editableData.notes,
          isVerified: verifiedFields.has("notes"),
        },
      ]
    : []

  const lowConfidenceFields = allFields.filter((f) => f.isLowConfidence)
  const needsReviewCount = lowConfidenceFields.length

  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8">
        <Button variant="ghost" onClick={() => router.push('/dashboard/documents')} className="mb-4">
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to My Documents
        </Button>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">
              <span className="text-navy-blue">Document</span>{" "}
              <span className="text-deep-teal">Review</span>
            </h1>
            <p className="text-muted-foreground mt-2">
              Review and verify extracted document information
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Badge variant="outline" className="text-sm">
              {documentType}
            </Badge>
            <ConfidenceBadge confidence={document.confidence_score || 0} size="lg" />
          </div>
        </div>
      </div>

      {/* Warnings for Low Confidence Fields */}
      {lowConfidenceFields.length > 0 && (
        <Card className="mb-6 border-yellow-300 dark:border-yellow-700 bg-yellow-50/50 dark:bg-yellow-950/20">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-yellow-800 dark:text-yellow-200">
              <AlertTriangle className="h-5 w-5" />
              Low Confidence Fields Require Review
            </CardTitle>
            <CardDescription className="text-yellow-700 dark:text-yellow-300">
              {needsReviewCount} field{needsReviewCount !== 1 ? "s" : ""} flagged for manual
              verification
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              {lowConfidenceFields.map((field) => (
                <Badge
                  key={field.field}
                  variant="outline"
                  className="bg-yellow-100 dark:bg-yellow-900/30 text-yellow-800 dark:text-yellow-200 border-yellow-300 dark:border-yellow-700"
                >
                  {field.label}
                </Badge>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Document Preview & Fields */}
        <div className="lg:col-span-2 space-y-6">
          {/* Document Preview */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Eye className="h-5 w-5" />
                    Document Preview
                  </CardTitle>
                  <CardDescription className="mt-1">
                    {document.original_filename}
                  </CardDescription>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    const url = getDocumentDownloadUrl(documentId)
                    window.open(url, '_blank')
                  }}
                >
                  <Download className="mr-2 h-4 w-4" />
                  Download
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {document.mime_type === "application/pdf" ? (
                <div className="border rounded-lg bg-gray-50 w-full overflow-hidden" style={{ height: '600px' }}>
                  <iframe
                    src={getDocumentDownloadUrl(documentId)}
                    className="w-full h-full"
                    title="Document preview"
                  />
                </div>
              ) : document.mime_type?.startsWith("image/") ? (
                <div className="border rounded-lg bg-gray-50 w-full overflow-hidden" style={{ maxHeight: '600px' }}>
                  <img
                    src={getDocumentDownloadUrl(documentId)}
                    alt="Document preview"
                    className="w-full h-full object-contain"
                  />
                </div>
              ) : (
                <div className="border-2 border-dashed rounded-lg p-12 text-center">
                  <FileText className="mx-auto h-16 w-16 text-muted-foreground mb-4" />
                  <p className="text-sm font-medium mb-2">{document.original_filename}</p>
                  <p className="text-xs text-muted-foreground mb-4">
                    Preview not available for this file type
                  </p>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      const url = getDocumentDownloadUrl(documentId)
                      window.open(url, '_blank')
                    }}
                  >
                    <Download className="mr-2 h-4 w-4" />
                    Download to view
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Extracted Fields */}
          <Card>
            <CardHeader>
              <CardTitle>Extracted Fields</CardTitle>
              <CardDescription>
                Review and edit the extracted information. Low-confidence fields are highlighted in
                red.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <DocumentFields
                fields={allFields}
                completeness={{
                  present: allFields.filter(f => f.isPresent).length,
                  total: allFields.length,
                  missing: allFields.filter(f => !f.isPresent).map(f => f.field)
                }}
                onFieldChange={handleFieldChange}
                onFieldVerify={handleFieldVerify}
              />
            </CardContent>
          </Card>
        </div>

        {/* Right: Review Summary */}
        <div className="space-y-6">
          {/* Review Summary Card */}
          <Card>
            <CardHeader>
              <CardTitle>Review Summary</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium">Overall Confidence</span>
                  <ConfidenceBadge confidence={document.confidence_score || 0} size="md" />
                </div>
                <div className="w-full bg-gray-200 dark:bg-gray-800 rounded-full h-2">
                  <div
                    className={cn(
                      "h-2 rounded-full transition-all",
                      (document.confidence_score || 0) >= 0.9
                        ? "bg-green-500"
                        : (document.confidence_score || 0) >= 0.7
                          ? "bg-yellow-500"
                          : "bg-red-500"
                    )}
                    style={{ width: `${(document.confidence_score || 0) * 100}%` }}
                  />
                </div>
              </div>

              <div className="pt-4 border-t">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium">Fields Verified</span>
                  <span className="text-sm font-semibold">
                    {verifiedFields.size} / {allFields.length}
                  </span>
                </div>
                <div className="w-full bg-gray-200 dark:bg-gray-800 rounded-full h-2">
                  <div
                    className="bg-blue-500 h-2 rounded-full transition-all"
                    style={{ width: `${(verifiedFields.size / allFields.length) * 100}%` }}
                  />
                </div>
              </div>

              <div className="pt-4 border-t space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Low Confidence Fields</span>
                  <Badge variant="outline" className="bg-red-100 dark:bg-red-900/30 text-red-800 dark:text-red-200">
                    {lowConfidenceFields.length}
                  </Badge>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Missing Fields</span>
                  <Badge variant="outline" className="bg-gray-100 dark:bg-gray-800">
                    {allFields.filter(f => !f.isPresent).length}
                  </Badge>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Actions Card */}
          <Card>
            <CardHeader>
              <CardTitle>Actions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Button
                onClick={handleSave}
                disabled={isUpdating}
                className="w-full"
                size="lg"
              >
                {isUpdating ? (
                  <>
                    <AlertCircle className="mr-2 h-4 w-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  <>
                    <Save className="mr-2 h-4 w-4" />
                    Save Changes
                  </>
                )}
              </Button>
              <Button
                variant="outline"
                onClick={() => router.back()}
                className="w-full"
              >
                Cancel
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}

export default function DocumentReviewPage() {
  return <DocumentReviewPageContent />
}

