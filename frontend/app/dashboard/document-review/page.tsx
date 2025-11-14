"use client"

import { useState, useCallback } from "react"
import { useRouter } from "next/navigation"
import { useDropzone } from "react-dropzone"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { useDocumentUpload, type ExtractedDocumentData } from "@/hooks/use-document-upload"
import { useLicenses } from "@/hooks/use-licenses"
import { useCMEActivities } from "@/hooks/use-cme-activities"
import { useToast } from "@/components/ui/toast"
import { Upload, FileText, X, CheckCircle2, AlertCircle, Edit2, Save, ArrowLeft } from "lucide-react"
import { cn } from "@/lib/utils"
import type { CreateLicenseRequest, CreateCMEActivityRequest } from "@/lib/types"

/**
 * Document Review Page
 *
 * Dedicated page for uploading, reviewing, and validating extracted document data.
 *
 * Features:
 * - Side-by-side document preview and extracted data
 * - Confidence score visualization (color-coded)
 * - Inline field editing
 * - Field verification checkboxes
 * - Save to appropriate module (License or CME)
 *
 * Note: Auth and layout handled by parent dashboard/layout.tsx
 */
function DocumentReviewPageContent() {
  const router = useRouter()
  const { uploadAsync, isUploading, error, reset } = useDocumentUpload()
  const { createLicense } = useLicenses()
  const { createActivity } = useCMEActivities()
  const { addToast } = useToast()

  // File upload state
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [filePreview, setFilePreview] = useState<string | null>(null)
  const [documentType, setDocumentType] = useState<"license" | "cme_certificate">("license")

  // Extracted data state
  const [extractedData, setExtractedData] = useState<ExtractedDocumentData | null>(null)
  const [editableData, setEditableData] = useState<Record<string, any>>({})
  const [verifiedFields, setVerifiedFields] = useState<Set<string>>(new Set())
  const [isEditing, setIsEditing] = useState<string | null>(null)

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        const file = acceptedFiles[0]
        setUploadedFile(file)
        setExtractedData(null)
        setEditableData({})
        setVerifiedFields(new Set())
        reset()

        // Create preview for images
        if (file.type.startsWith("image/")) {
          const reader = new FileReader()
          reader.onload = () => {
            setFilePreview(reader.result as string)
          }
          reader.readAsDataURL(file)
        } else {
          setFilePreview(null)
        }
      }
    },
    [reset]
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "image/jpeg": [".jpg", ".jpeg"],
      "image/png": [".png"],
    },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024, // 10MB
  })

  const handleParse = async () => {
    if (!uploadedFile) return

    try {
      const data = await uploadAsync({
        file: uploadedFile,
        documentType,
      })

      setExtractedData(data)

      // Initialize editable data with extracted values
      const initialData: Record<string, any> = {}
      if (documentType === "license") {
        initialData.category = data.category || ""
        initialData.state = data.state || ""
        initialData.license_type = data.license_type || ""
        initialData.license_number = data.license_number || ""
        initialData.issue_date = data.issue_date || ""
        initialData.expiration_date = data.expiration_date || ""
      } else {
        initialData.title = data.title || ""
        initialData.provider = data.provider || ""
        initialData.activity_type = data.activity_type || ""
        initialData.category = data.category || ""
        initialData.credits = data.credits || 0
        initialData.completion_date = data.completion_date || ""
        initialData.state = data.state || ""
      }
      setEditableData(initialData)
    } catch (err) {
      console.error("Upload error:", err)
    }
  }

  const handleFieldEdit = (field: string, value: any) => {
    setEditableData((prev) => ({ ...prev, [field]: value }))
  }

  const toggleVerified = (field: string) => {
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

  const handleSave = async () => {
    if (!extractedData) return

    try {
      if (documentType === "license") {
        const licenseData: CreateLicenseRequest = {
          state: editableData.state,
          license_type: editableData.license_type,
          license_number: editableData.license_number,
          issue_date: editableData.issue_date,
          expiration_date: editableData.expiration_date,
          status: "active",
          renewal_cycle_months: 24,
          metadata: {
            specialty: "General",
            confidence_scores: extractedData.confidence_scores,
            verified_fields: Array.from(verifiedFields),
          },
        }

        await createLicense.mutateAsync(licenseData)
        addToast({
          title: "License saved",
          description: "License has been saved successfully.",
          variant: "success",
        })
        router.push("/dashboard/licenses")
      } else {
        const activityData: CreateCMEActivityRequest = {
          title: editableData.title,
          credits: parseFloat(editableData.credits) || 0,
          completion_date: editableData.completion_date,
          activity_type: editableData.activity_type,
          category: editableData.category,
          provider: editableData.provider,
          state: editableData.state,
          notes: `Auto-imported from document. Verified fields: ${Array.from(verifiedFields).join(", ")}`,
        }

        await createActivity.mutateAsync(activityData)
        addToast({
          title: "CME activity saved",
          description: "CME activity has been saved successfully.",
          variant: "success",
        })
        router.push("/dashboard/cme-activities")
      }
    } catch (error) {
      addToast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to save document data.",
        variant: "error",
      })
    }
  }

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8">
        <Button
          variant="ghost"
          onClick={() => router.back()}
          className="mb-4"
        >
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back
        </Button>
        <h1 className="text-3xl font-bold tracking-tight">
          <span className="text-navy-blue">Document</span>{" "}
          <span className="text-deep-teal">Review & Validation</span>
        </h1>
        <p className="text-muted-foreground mt-2">
          Upload, review, and validate extracted document data before saving
        </p>
      </div>

      {/* Step 1: Upload & Select Type */}
      {!extractedData && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* Document Type Selection */}
          <Card>
            <CardHeader>
              <CardTitle>Step 1: Select Document Type</CardTitle>
              <CardDescription>Choose the type of document you're uploading</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-4">
                <Button
                  variant={documentType === "license" ? "default" : "outline"}
                  onClick={() => setDocumentType("license")}
                  className="h-24"
                >
                  <div className="text-center">
                    <FileText className="mx-auto h-6 w-6 mb-2" />
                    <div className="font-medium">License</div>
                  </div>
                </Button>
                <Button
                  variant={documentType === "cme_certificate" ? "default" : "outline"}
                  onClick={() => setDocumentType("cme_certificate")}
                  className="h-24"
                >
                  <div className="text-center">
                    <FileText className="mx-auto h-6 w-6 mb-2" />
                    <div className="font-medium">CME Certificate</div>
                  </div>
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Upload Area */}
          <Card>
            <CardHeader>
              <CardTitle>Step 2: Upload Document</CardTitle>
              <CardDescription>Upload your {documentType === "license" ? "license" : "CME certificate"} document</CardDescription>
            </CardHeader>
            <CardContent>
              {!uploadedFile ? (
                <div
                  {...getRootProps()}
                  className={cn(
                    "border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors",
                    isDragActive
                      ? "border-primary bg-primary/5"
                      : "border-muted-foreground/25 hover:border-primary/50"
                  )}
                >
                  <input {...getInputProps()} />
                  <Upload className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
                  <p className="text-sm font-medium mb-2">
                    {isDragActive
                      ? "Drop the file here"
                      : "Drag and drop your file here, or click to select"}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    PDF, JPG, or PNG (max 10MB)
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex items-center gap-3">
                      <FileText className="h-8 w-8 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-medium">{uploadedFile.name}</p>
                        <p className="text-xs text-muted-foreground">
                          {formatFileSize(uploadedFile.size)}
                        </p>
                      </div>
                    </div>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => {
                        setUploadedFile(null)
                        setFilePreview(null)
                      }}
                      aria-label="Remove file"
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  </div>

                  {filePreview && (
                    <div className="relative w-full max-h-48 flex justify-center items-center overflow-hidden bg-gray-50 border rounded-lg">
                      <img
                        src={filePreview}
                        alt="Preview"
                        className="object-contain w-full h-auto max-h-48 transition-all duration-300"
                      />
                    </div>
                  )}

                  {error && (
                    <ErrorDisplay
                      error={
                        error instanceof Error
                          ? error.message
                          : "Failed to parse document. Please try again."
                      }
                    />
                  )}

                  <Button onClick={handleParse} disabled={isUploading} className="w-full">
                    {isUploading ? (
                      <>
                        <LoadingSpinner className="mr-2 h-4 w-4" />
                        Parsing with AI...
                      </>
                    ) : (
                      "Parse with AI"
                    )}
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Step 3: Review & Validate */}
      {extractedData && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left: Document Preview */}
          <Card>
            <CardHeader>
              <CardTitle>Document Preview</CardTitle>
              <CardDescription>Original document</CardDescription>
            </CardHeader>
            <CardContent>
              {filePreview ? (
                <div className="relative w-full max-h-[90vh] flex justify-center items-center overflow-hidden bg-gray-50 rounded-lg">
                  <img
                    src={filePreview}
                    alt="Document"
                    className="object-contain w-full h-auto max-h-[90vh] transition-all duration-300 rounded"
                  />
                </div>
              ) : (
                <div className="border-2 border-dashed rounded-lg p-8 text-center">
                  <FileText className="mx-auto h-16 w-16 text-muted-foreground mb-4" />
                  <p className="text-sm text-muted-foreground">
                    {uploadedFile?.name}
                  </p>
                  <p className="text-xs text-muted-foreground mt-2">
                    PDF preview not available
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Right: Extracted Data with Validation */}
          <Card>
            <CardHeader>
              <CardTitle>Extracted Data</CardTitle>
              <CardDescription>Review and verify the extracted information</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {/* Confidence Legend */}
                <div className="flex items-center gap-4 p-3 bg-blue-50 dark:bg-blue-950/20 rounded-lg text-sm">
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full bg-green-600"></div>
                    <span>High (90%+)</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full bg-yellow-600"></div>
                    <span>Medium (70-90%)</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full bg-red-600"></div>
                    <span>Low (&lt;70%)</span>
                  </div>
                </div>

                {/* License Fields */}
                {documentType === "license" && (
                  <>
                    {["category", "state", "license_type", "license_number", "issue_date", "expiration_date"].map((field) => {
                      const confidence = extractedData.confidence_scores?.[field]
                      const fieldLabel = field.split("_").map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(" ")

                      return (
                        <div key={field} className="border rounded-lg p-4">
                          <div className="flex items-center justify-between mb-2">
                            <Label className="text-sm font-medium">{fieldLabel}</Label>
                            <div className="flex items-center gap-2">
                              {confidence && (
                                <span className={cn("text-xs px-2 py-1 rounded", getConfidenceBadgeColor(confidence))}>
                                  {Math.round(confidence * 100)}%
                                </span>
                              )}
                              <input
                                type="checkbox"
                                checked={verifiedFields.has(field)}
                                onChange={() => toggleVerified(field)}
                                className="h-4 w-4"
                                title="Mark as verified"
                              />
                            </div>
                          </div>
                          <Input
                            value={editableData[field] || ""}
                            onChange={(e) => handleFieldEdit(field, e.target.value)}
                            className={cn(
                              "font-mono text-sm",
                              confidence && confidence < 0.7 && "border-red-300 bg-red-50"
                            )}
                          />
                          {confidence && confidence < 0.7 && (
                            <div className="flex items-center gap-2 mt-2 text-xs text-red-600">
                              <AlertCircle className="h-3 w-3" />
                              Low confidence - please verify
                            </div>
                          )}
                        </div>
                      )
                    })}
                  </>
                )}

                {/* CME Fields */}
                {documentType === "cme_certificate" && (
                  <>
                    {["title", "provider", "activity_type", "category", "credits", "completion_date", "state"].map((field) => {
                      const confidence = extractedData.confidence_scores?.[field]
                      const fieldLabel = field.split("_").map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(" ")

                      return (
                        <div key={field} className="border rounded-lg p-4">
                          <div className="flex items-center justify-between mb-2">
                            <Label className="text-sm font-medium">{fieldLabel}</Label>
                            <div className="flex items-center gap-2">
                              {confidence && (
                                <span className={cn("text-xs px-2 py-1 rounded", getConfidenceBadgeColor(confidence))}>
                                  {Math.round(confidence * 100)}%
                                </span>
                              )}
                              <input
                                type="checkbox"
                                checked={verifiedFields.has(field)}
                                onChange={() => toggleVerified(field)}
                                className="h-4 w-4"
                                title="Mark as verified"
                              />
                            </div>
                          </div>
                          <Input
                            value={editableData[field] || ""}
                            onChange={(e) => handleFieldEdit(field, field === "credits" ? parseFloat(e.target.value) || 0 : e.target.value)}
                            type={field === "credits" ? "number" : field.includes("date") ? "date" : "text"}
                            step={field === "credits" ? "0.1" : undefined}
                            className={cn(
                              "font-mono text-sm",
                              confidence && confidence < 0.7 && "border-red-300 bg-red-50"
                            )}
                          />
                          {confidence && confidence < 0.7 && (
                            <div className="flex items-center gap-2 mt-2 text-xs text-red-600">
                              <AlertCircle className="h-3 w-3" />
                              Low confidence - please verify
                            </div>
                          )}
                        </div>
                      )
                    })}
                  </>
                )}

                {/* Action Buttons */}
                <div className="flex gap-2 pt-4 border-t">
                  <Button
                    variant="outline"
                    onClick={() => {
                      setExtractedData(null)
                      setUploadedFile(null)
                      setFilePreview(null)
                      setEditableData({})
                      setVerifiedFields(new Set())
                    }}
                    className="flex-1"
                  >
                    Start Over
                  </Button>
                  <Button
                    onClick={handleSave}
                    disabled={createLicense.isPending || createActivity.isPending}
                    className="flex-1"
                  >
                    {createLicense.isPending || createActivity.isPending ? (
                      <>
                        <LoadingSpinner className="mr-2 h-4 w-4" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <Save className="mr-2 h-4 w-4" />
                        Save {documentType === "license" ? "License" : "CME Activity"}
                      </>
                    )}
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}

export default function DocumentReviewPage() {
  return <DocumentReviewPageContent />
}
