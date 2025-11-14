"use client"

import { useState, useCallback } from "react"
import { useDropzone } from "react-dropzone"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { Upload, FileText, X, CheckCircle2, AlertTriangle } from "lucide-react"
import { useDocumentUpload, type ExtractedDocumentData } from "@/hooks/use-document-upload"
import { getUserFriendlyError } from "@/lib/error-messages"
import { cn } from "@/lib/utils"
import { DocumentFields, type DocumentFieldsProps } from "@/components/documents/document-fields"
import { ConfidenceBadge } from "@/components/documents/confidence-badge"

interface DocumentUploadProps {
  documentType?: "license" | "cme_certificate"
  onUploadSuccess: (extractedData: ExtractedDocumentData) => void
  trigger?: React.ReactNode
}

const MAX_FILE_SIZE = 5 * 1024 * 1024 // 5MB for AWS Bedrock
const MAX_FILE_SIZE_DISPLAY = 10 * 1024 * 1024 // 10MB for dropzone (but warn at 5MB)
const SUPPORTED_FILE_TYPES = ["application/pdf", "image/jpeg", "image/png"]

/**
 * Document upload component with drag-and-drop support and AI parsing.
 *
 * Features:
 * - Drag-and-drop file upload
 * - File type validation (PDF, JPG, PNG)
 * - File preview
 * - AI parsing with loading states
 * - Extracted data review modal
 * - Confidence scores display
 */
export function DocumentUpload({
  documentType: initialDocumentType,
  onUploadSuccess,
  trigger,
}: DocumentUploadProps) {
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [selectedDocumentType, setSelectedDocumentType] = useState<
    "license" | "cme_certificate" | null
  >(initialDocumentType || null)
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [filePreview, setFilePreview] = useState<string | null>(null)
  const [extractedData, setExtractedData] = useState<ExtractedDocumentData | null>(null)
  const [showReviewModal, setShowReviewModal] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)
  const [detectedDocumentType, setDetectedDocumentType] = useState<string | null>(null)
  const { uploadAsync, isUploading, error, data, reset } = useDocumentUpload()

  // Use selected type or fall back to prop
  const documentType = selectedDocumentType || initialDocumentType || "license"

  /**
   * Validates file before upload.
   * Returns null if valid, error message if invalid.
   */
  const validateFile = (file: File): string | null => {
    // Check file size (5MB limit for AWS Bedrock)
    if (file.size > MAX_FILE_SIZE) {
      return `This file is ${formatFileSize(file.size)}, which exceeds the 5 MB limit. Please compress it or use a smaller file.`
    }

    // Check file type
    if (!SUPPORTED_FILE_TYPES.includes(file.type)) {
      return "This file type is not supported. Please upload a PDF, JPG, or PNG file."
    }

    // Check if it's likely a photo (very large images might be photos instead of documents)
    if (file.type.startsWith("image/") && file.size > 3 * 1024 * 1024) {
      // Warn but don't block - user might intentionally upload a high-res photo
      // This is just a warning, not an error
    }

    return null
  }

  const onDrop = useCallback(
    (acceptedFiles: File[], rejectedFiles: any[]) => {
      setValidationError(null)

      // Handle rejected files (wrong type, too large, etc.)
      if (rejectedFiles.length > 0) {
        const rejection = rejectedFiles[0]
        if (rejection.errors) {
          const error = rejection.errors[0]
          if (error.code === "file-too-large") {
            setValidationError(
              `This file is too large (${formatFileSize(rejection.file.size)}). Maximum size is 10 MB.`
            )
          } else if (error.code === "file-invalid-type") {
            setValidationError("This file type is not supported. Please upload a PDF, JPG, or PNG file.")
          } else {
            setValidationError(error.message || "This file cannot be uploaded.")
          }
        }
        return
      }

      if (acceptedFiles.length > 0) {
        const file = acceptedFiles[0]

        // Additional client-side validation
        const validationError = validateFile(file)
        if (validationError) {
          setValidationError(validationError)
          return
        }

        setUploadedFile(file)
        setValidationError(null)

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
    []
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "image/jpeg": [".jpg", ".jpeg"],
      "image/png": [".png"],
    },
    maxFiles: 1,
    maxSize: MAX_FILE_SIZE_DISPLAY, // 10MB for dropzone (but warn at 5MB)
  })

  const handleParse = async () => {
    if (!uploadedFile) return

    // Validate document type is selected
    if (!selectedDocumentType && !initialDocumentType) {
      setValidationError("Please select a document type before uploading.")
      return
    }

    // Final validation before upload
    const validationError = validateFile(uploadedFile)
    if (validationError) {
      setValidationError(validationError)
      return
    }

    try {
      reset()
      setValidationError(null)
      const extractedData = await uploadAsync({
        file: uploadedFile,
        documentType,
      })

      // Store detected type for confirmation screen
      setDetectedDocumentType(extractedData.document_type || null)

      // Show extracted data in review modal
      setExtractedData(extractedData)
      setShowReviewModal(true)
    } catch (err) {
      // Error is handled by the hook and will be displayed with user-friendly message
      console.error("Upload error:", err)
    }
  }

  const handleUseExtractedData = () => {
    if (extractedData) {
      onUploadSuccess(extractedData)
      handleClose()
    }
  }

  const handleClose = () => {
    setIsDialogOpen(false)
    setUploadedFile(null)
    setFilePreview(null)
    setExtractedData(null)
    setShowReviewModal(false)
    setValidationError(null)
    setDetectedDocumentType(null)
    reset()
  }

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  const getFileSizeWarning = (bytes: number): { warning: boolean; message: string | null } => {
    if (bytes > MAX_FILE_SIZE) {
      return {
        warning: true,
        message: `This file exceeds the 5 MB limit. Please compress it before uploading.`,
      }
    }
    if (bytes > MAX_FILE_SIZE * 0.8) {
      return {
        warning: true,
        message: `This file is close to the 5 MB limit. Consider compressing it for faster upload.`,
      }
    }
    return { warning: false, message: null }
  }

  // Get user-friendly error message
  const errorMessage = error
    ? getUserFriendlyError(error).message
    : validationError

  return (
    <>
      {trigger ? (
        <div onClick={() => setIsDialogOpen(true)}>{trigger}</div>
      ) : (
        <Button
          type="button"
          variant="outline"
          onClick={() => setIsDialogOpen(true)}
          className="w-full sm:w-auto"
        >
          <Upload className="mr-2 h-4 w-4" />
          Upload {documentType === "license" ? "License Document" : "CME Certificate"}
        </Button>
      )}

      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle>
              Upload {documentType === "license" ? "License Document" : "CME Certificate"}
            </DialogTitle>
            <DialogDescription>
              {documentType === "license"
                ? "Upload your license document and we'll extract the details automatically."
                : "Upload your CME certificate and we'll extract the activity details automatically."}
            </DialogDescription>
          </DialogHeader>

          {!uploadedFile && !showReviewModal && (
            <div className="space-y-4">
              {/* Document Type Selector (only show if type not pre-specified) */}
              {!initialDocumentType && (
                <div className="space-y-2">
                  <label className="text-sm font-medium">Document Type</label>
                  <Select
                    value={selectedDocumentType || ""}
                    onValueChange={(value) =>
                      setSelectedDocumentType(value as "license" | "cme_certificate")
                    }
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select document type" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="license">Medical License</SelectItem>
                      <SelectItem value="cme_certificate">CME Certificate</SelectItem>
                    </SelectContent>
                  </Select>
                  <p className="text-xs text-muted-foreground">
                    Select the type of document you're uploading
                  </p>
                </div>
              )}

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
                  PDF, JPG, or PNG (max 10MB, recommended: under 5MB)
                </p>
              </div>

              {validationError && (
                <Alert variant="destructive">
                  <AlertTriangle className="h-4 w-4" />
                  <AlertDescription>{validationError}</AlertDescription>
                </Alert>
              )}
            </div>
          )}

          {uploadedFile && !showReviewModal && (
            <div className="space-y-4">
              <div className="flex items-center justify-between p-4 border rounded-lg">
                <div className="flex items-center gap-3">
                  <FileText className="h-8 w-8 text-muted-foreground" />
                  <div>
                    <p className="text-sm font-medium">{uploadedFile.name}</p>
                    <div className="flex items-center gap-2">
                      <p className="text-xs text-muted-foreground">
                        {formatFileSize(uploadedFile.size)}
                      </p>
                      {getFileSizeWarning(uploadedFile.size).warning && (
                        <span className="text-xs text-amber-600 dark:text-amber-400">
                          ⚠️ {getFileSizeWarning(uploadedFile.size).message}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => {
                    setUploadedFile(null)
                    setFilePreview(null)
                    setValidationError(null)
                  }}
                  aria-label="Remove file"
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>

              {/* File size indicator */}
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-muted-foreground">File size</span>
                  <span
                    className={cn(
                      "font-medium",
                      uploadedFile.size > MAX_FILE_SIZE
                        ? "text-destructive"
                        : uploadedFile.size > MAX_FILE_SIZE * 0.8
                          ? "text-amber-600 dark:text-amber-400"
                          : "text-green-600 dark:text-green-400"
                    )}
                  >
                    {formatFileSize(uploadedFile.size)} / {formatFileSize(MAX_FILE_SIZE)} max
                  </span>
                </div>
                <div className="h-2 bg-muted rounded-full overflow-hidden">
                  <div
                    className={cn(
                      "h-full transition-all",
                      uploadedFile.size > MAX_FILE_SIZE
                        ? "bg-destructive"
                        : uploadedFile.size > MAX_FILE_SIZE * 0.8
                          ? "bg-amber-500"
                          : "bg-green-500"
                    )}
                    style={{
                      width: `${Math.min((uploadedFile.size / MAX_FILE_SIZE) * 100, 100)}%`,
                    }}
                  />
                </div>
              </div>

              {filePreview && (
                <div className="border rounded-lg p-2">
                  <img
                    src={filePreview}
                    alt="Preview"
                    className="max-h-48 mx-auto rounded"
                  />
                </div>
              )}

              {errorMessage && (
                <Alert variant="destructive">
                  <AlertTriangle className="h-4 w-4" />
                  <AlertDescription>
                    {errorMessage}
                    {getUserFriendlyError(error || validationError).suggestions && (
                      <ul className="mt-2 list-disc list-inside space-y-1 text-xs">
                        {getUserFriendlyError(error || validationError).suggestions?.map(
                          (suggestion, idx) => (
                            <li key={idx}>{suggestion}</li>
                          )
                        )}
                      </ul>
                    )}
                  </AlertDescription>
                </Alert>
              )}

              <DialogFooter>
                <Button variant="outline" onClick={handleClose}>
                  Cancel
                </Button>
                <Button
                  onClick={handleParse}
                  disabled={isUploading || !uploadedFile || uploadedFile.size > MAX_FILE_SIZE}
                >
                  {isUploading ? (
                    <>
                      <LoadingSpinner className="mr-2 h-4 w-4" />
                      Parsing with AI...
                    </>
                  ) : (
                    "Parse with AI"
                  )}
                </Button>
              </DialogFooter>
            </div>
          )}

          {isUploading && (
            <div className="flex flex-col items-center justify-center py-8">
              <LoadingSpinner className="h-8 w-8 mb-4" />
              <p className="text-sm text-muted-foreground">
                Analyzing document with AI... This may take a few seconds.
              </p>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Review Extracted Data Modal with Type Confirmation */}
      <Dialog open={showReviewModal} onOpenChange={setShowReviewModal}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>Review Extracted Data</DialogTitle>
            <DialogDescription>
              {detectedDocumentType && detectedDocumentType !== documentType ? (
                <>
                  We detected this as:{" "}
                  <strong>
                    {detectedDocumentType === "license"
                      ? "Medical License"
                      : detectedDocumentType === "cme_certificate"
                        ? "CME Certificate"
                        : detectedDocumentType}
                  </strong>
                  . Is this correct?
                </>
              ) : (
                "Please review the extracted information. You can edit it after applying to the form."
              )}
            </DialogDescription>
          </DialogHeader>

          {/* Document Type Confirmation */}
          {detectedDocumentType && detectedDocumentType !== documentType && (
            <Alert>
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                <p className="mb-2">
                  Detected type: <strong>{detectedDocumentType}</strong>
                </p>
                <p className="mb-2">
                  Selected type: <strong>{documentType}</strong>
                </p>
                <p className="text-xs text-muted-foreground">
                  You can change the document type if the detection was incorrect.
                </p>
              </AlertDescription>
            </Alert>
          )}

          {extractedData && (
            <div className="space-y-4">
              {/* Overall Confidence Badge */}
              {extractedData.confidence_scores && (
                <div className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-900/50 rounded-lg">
                  <span className="text-sm font-medium">Overall Confidence</span>
                  <ConfidenceBadge
                    confidence={
                      Object.values(extractedData.confidence_scores).reduce(
                        (sum, score) => sum + score,
                        0
                      ) / Object.keys(extractedData.confidence_scores).length
                    }
                    size="md"
                  />
                </div>
              )}

              {/* Document Fields */}
              {documentType === "license" ? (
                <DocumentFields
                  fields={[
                    {
                      label: "State",
                      field: "state",
                      value: extractedData.state,
                      confidence: extractedData.confidence_scores?.state,
                      isPresent: !!extractedData.state,
                      isLowConfidence:
                        extractedData.confidence_scores?.state !== undefined &&
                        extractedData.confidence_scores.state < 0.7,
                    },
                    {
                      label: "License Type",
                      field: "license_type",
                      value: extractedData.license_type,
                      confidence: extractedData.confidence_scores?.license_type,
                      isPresent: !!extractedData.license_type,
                      isLowConfidence:
                        extractedData.confidence_scores?.license_type !== undefined &&
                        extractedData.confidence_scores.license_type < 0.7,
                    },
                    {
                      label: "License Number",
                      field: "license_number",
                      value: extractedData.license_number,
                      confidence: extractedData.confidence_scores?.license_number,
                      isPresent: !!extractedData.license_number,
                      isLowConfidence:
                        extractedData.confidence_scores?.license_number !== undefined &&
                        extractedData.confidence_scores.license_number < 0.7,
                    },
                    {
                      label: "Issue Date",
                      field: "issue_date",
                      value: extractedData.issue_date,
                      type: "date",
                      confidence: extractedData.confidence_scores?.issue_date,
                      isPresent: !!extractedData.issue_date,
                      isLowConfidence:
                        extractedData.confidence_scores?.issue_date !== undefined &&
                        extractedData.confidence_scores.issue_date < 0.7,
                    },
                    {
                      label: "Expiration Date",
                      field: "expiration_date",
                      value: extractedData.expiration_date,
                      type: "date",
                      confidence: extractedData.confidence_scores?.expiration_date,
                      isPresent: !!extractedData.expiration_date,
                      isLowConfidence:
                        extractedData.confidence_scores?.expiration_date !== undefined &&
                        extractedData.confidence_scores.expiration_date < 0.7,
                    },
                  ]}
                  completeness={{
                    present: [
                      extractedData.state,
                      extractedData.license_type,
                      extractedData.license_number,
                      extractedData.issue_date,
                      extractedData.expiration_date,
                    ].filter(Boolean).length,
                    total: 5,
                    missing: [
                      !extractedData.state && "state",
                      !extractedData.license_type && "license_type",
                      !extractedData.license_number && "license_number",
                      !extractedData.issue_date && "issue_date",
                      !extractedData.expiration_date && "expiration_date",
                    ].filter(Boolean) as string[],
                  }}
                />
              ) : (
                <DocumentFields
                  fields={[
                    {
                      label: "Title",
                      field: "title",
                      value: extractedData.title,
                      confidence: extractedData.confidence_scores?.title,
                      isPresent: !!extractedData.title,
                      isLowConfidence:
                        extractedData.confidence_scores?.title !== undefined &&
                        extractedData.confidence_scores.title < 0.7,
                    },
                    {
                      label: "Provider",
                      field: "provider",
                      value: extractedData.provider,
                      confidence: extractedData.confidence_scores?.provider,
                      isPresent: !!extractedData.provider,
                      isLowConfidence:
                        extractedData.confidence_scores?.provider !== undefined &&
                        extractedData.confidence_scores.provider < 0.7,
                    },
                    {
                      label: "Activity Type",
                      field: "activity_type",
                      value: extractedData.activity_type,
                      confidence: extractedData.confidence_scores?.activity_type,
                      isPresent: !!extractedData.activity_type,
                      isLowConfidence:
                        extractedData.confidence_scores?.activity_type !== undefined &&
                        extractedData.confidence_scores.activity_type < 0.7,
                    },
                    {
                      label: "Category",
                      field: "category",
                      value: extractedData.category,
                      confidence: extractedData.confidence_scores?.category,
                      isPresent: !!extractedData.category,
                      isLowConfidence:
                        extractedData.confidence_scores?.category !== undefined &&
                        extractedData.confidence_scores.category < 0.7,
                    },
                    {
                      label: "Credits",
                      field: "credits",
                      value: extractedData.credits,
                      type: "number",
                      confidence: extractedData.confidence_scores?.credits,
                      isPresent: extractedData.credits !== undefined && extractedData.credits !== null,
                      isLowConfidence:
                        extractedData.confidence_scores?.credits !== undefined &&
                        extractedData.confidence_scores.credits < 0.7,
                    },
                    {
                      label: "Completion Date",
                      field: "completion_date",
                      value: extractedData.completion_date,
                      type: "date",
                      confidence: extractedData.confidence_scores?.completion_date,
                      isPresent: !!extractedData.completion_date,
                      isLowConfidence:
                        extractedData.confidence_scores?.completion_date !== undefined &&
                        extractedData.confidence_scores.completion_date < 0.7,
                    },
                  ]}
                  completeness={{
                    present: [
                      extractedData.title,
                      extractedData.provider,
                      extractedData.activity_type,
                      extractedData.category,
                      extractedData.credits,
                      extractedData.completion_date,
                    ].filter((v) => v !== undefined && v !== null).length,
                    total: 6,
                    missing: [
                      !extractedData.title && "title",
                      !extractedData.provider && "provider",
                      !extractedData.activity_type && "activity_type",
                      !extractedData.category && "category",
                      (extractedData.credits === undefined || extractedData.credits === null) && "credits",
                      !extractedData.completion_date && "completion_date",
                    ].filter(Boolean) as string[],
                  }}
                />
              )}

              <div className="flex items-center gap-2 p-3 bg-blue-50 dark:bg-blue-950/20 rounded-lg">
                <CheckCircle2 className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                <p className="text-xs text-blue-800 dark:text-blue-200">
                  You can edit these fields after applying them to the form.
                </p>
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setShowReviewModal(false)}>
              Cancel
            </Button>
            <Button onClick={handleUseExtractedData}>
              Use This Data
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  )
}

