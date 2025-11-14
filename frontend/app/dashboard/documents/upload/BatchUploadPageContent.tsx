"use client"

import { useState, useCallback, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useDropzone } from "react-dropzone"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { useBatchDocumentUpload } from "@/hooks/use-batch-document-upload"
import { useToast } from "@/components/ui/toast"
import {
  Upload,
  FileText,
  X,
  CheckCircle2,
  AlertCircle,
  ArrowLeft,
  Eye,
  ChevronRight,
  ChevronLeft,
  Sparkles,
  Search,
  MousePointerClick,
  Save,
} from "lucide-react"
import { cn } from "@/lib/utils"
import type { ProcessedDocument, DocumentType } from "@/lib/types"
import { DocumentValidationView } from "@/components/documents/document-validation-view"
import { getUserFriendlyError } from "@/lib/error-messages"
import { UPLOAD_API } from "@/lib/api"

const MAX_FILES = 20

/**
 * Batch Document Upload Page Content
 *
 * Allows users to upload up to 20 documents at once without specifying document type.
 * LLM auto-detects document type and extracts data matching Postgres schema.
 * Users can then validate and verify extracted data document by document.
 */
export default function BatchUploadPageContent() {
  const router = useRouter()
  const { addToast } = useToast()
  const {
    documents,
    processingIndex,
    isProcessing,
    processDocuments,
    removeDocument,
    updateDocumentData,
    toggleFieldVerification,
    reset,
  } = useBatchDocumentUpload()

  const [currentDocumentIndex, setCurrentDocumentIndex] = useState<number>(-1)
  const [showValidation, setShowValidation] = useState(false)
  const [isMockMode, setIsMockMode] = useState(false)
  const [isSavingAll, setIsSavingAll] = useState(false)
  const [saveProgress, setSaveProgress] = useState({ current: 0, total: 0 })

  // Check environment variable on client-side only
  useEffect(() => {
    setIsMockMode(process.env.NEXT_PUBLIC_USE_MOCK_UPLOAD !== "false")
  }, [])

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      const remainingSlots = MAX_FILES - documents.length
      if (acceptedFiles.length > remainingSlots) {
        addToast({
          title: "Too many files",
          description: `You can only upload up to ${MAX_FILES} files total. ${remainingSlots} slots remaining.`,
          variant: "error",
        })
        return
      }

      const filesToProcess = acceptedFiles.slice(0, remainingSlots)
      processDocuments(filesToProcess).catch((error) => {
        const friendlyError = getUserFriendlyError(error)
        addToast({
          title: "Upload error",
          description: friendlyError.message,
          variant: "error",
        })
      })
    },
    [documents.length, processDocuments, addToast]
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "image/jpeg": [".jpg", ".jpeg"],
      "image/png": [".png"],
    },
    maxFiles: MAX_FILES,
    maxSize: 10 * 1024 * 1024, // 10MB per file
    disabled: isProcessing || documents.length >= MAX_FILES,
  })

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  const getDocumentTypeLabel = (type: DocumentType | null): string => {
    if (!type) return "Unknown"
    const labels: Record<DocumentType, string> = {
      board_certification: "Board Certification",
      state_license: "State License",
      controlled_substance: "Controlled Substance",
      dea: "DEA Registration",
      cme: "CME Certificate",
      drivers_license: "Driver's License",
      diploma: "Diploma",
      other: "Other",
    }
    return labels[type]
  }

  const getDocumentTypeColor = (type: DocumentType | null): string => {
    if (!type) return "bg-gray-100 text-gray-800"
    const colors: Record<DocumentType, string> = {
      board_certification: "bg-blue-100 text-blue-800",
      state_license: "bg-green-100 text-green-800",
      controlled_substance: "bg-purple-100 text-purple-800",
      dea: "bg-orange-100 text-orange-800",
      cme: "bg-indigo-100 text-indigo-800",
      drivers_license: "bg-yellow-100 text-yellow-800",
      diploma: "bg-pink-100 text-pink-800",
      other: "bg-gray-100 text-gray-800",
    }
    return colors[type]
  }

  const handleStartValidation = () => {
    if (documents.length === 0) {
      addToast({
        title: "No documents",
        description: "Please upload documents first",
        variant: "error",
      })
      return
    }

    const completedDocs = documents.filter(
      (d) => d.processing_status === "completed"
    )
    if (completedDocs.length === 0) {
      addToast({
        title: "No processed documents",
        description: "Please wait for documents to finish processing",
        variant: "error",
      })
      return
    }

    // Start with first completed document
    const firstCompletedIndex = documents.findIndex(
      (d) => d.processing_status === "completed"
    )
    setCurrentDocumentIndex(firstCompletedIndex)
    setShowValidation(true)
  }

  const handleNextDocument = () => {
    const nextIndex = documents.findIndex(
      (d, idx) => idx > currentDocumentIndex && d.processing_status === "completed"
    )
    if (nextIndex >= 0) {
      setCurrentDocumentIndex(nextIndex)
    }
  }

  const handlePreviousDocument = () => {
    const prevIndex = documents
      .map((d, idx) => ({ d, idx }))
      .reverse()
      .find(({ d, idx }) => idx < currentDocumentIndex && d.processing_status === "completed")
    if (prevIndex) {
      setCurrentDocumentIndex(prevIndex.idx)
    }
  }

  const handleSaveAll = async () => {
    const completedDocs = documents.filter((d) => d.processing_status === "completed")

    if (completedDocs.length === 0) {
      addToast({
        title: "No documents to save",
        description: "Please wait for documents to finish processing",
        variant: "error",
      })
      return
    }

    setIsSavingAll(true)
    setSaveProgress({ current: 0, total: completedDocs.length })

    let successCount = 0
    let errorCount = 0
    const errors: string[] = []

    for (let i = 0; i < completedDocs.length; i++) {
      const doc = completedDocs[i]
      setSaveProgress({ current: i + 1, total: completedDocs.length })

      try {
        if (!doc.file || !doc.document_type) {
          errorCount++
          errors.push(`${doc.file?.name || "Unknown"}: Missing document type`)
          continue
        }

        // Prepare form data
        const formData = new FormData()
        formData.append("file", doc.file)
        formData.append("document_type", doc.document_type)
        formData.append(
          "extracted_data",
          JSON.stringify(doc.editable_data || doc.extracted_data || {})
        )
        formData.append(
          "confidence_score",
          String(doc.confidence_score || 0)
        )

        // Save document
        const response = await fetch(UPLOAD_API.SAVE_DOCUMENT, {
          method: "POST",
          credentials: 'include',
          body: formData,
        })

        if (!response.ok) {
          if (response.status === 401) {
            addToast({
              title: "Authentication required",
              description: "Please log in again to save documents",
              variant: "error",
            })
            setIsSavingAll(false)
            return
          }

          const error = await response.json()
          errorCount++
          errors.push(`${doc.file.name}: ${error.detail || "Failed to save"}`)
          continue
        }

        successCount++
      } catch (error) {
        errorCount++
        errors.push(`${doc.file.name}: ${error instanceof Error ? error.message : "Unknown error"}`)
      }
    }

    setIsSavingAll(false)
    setSaveProgress({ current: 0, total: 0 })

    // Show summary
    if (successCount > 0 && errorCount === 0) {
      addToast({
        title: "All documents saved!",
        description: `Successfully saved ${successCount} document${successCount !== 1 ? 's' : ''}`,
        variant: "success",
      })
      router.push("/dashboard/documents")
    } else if (successCount > 0 && errorCount > 0) {
      addToast({
        title: "Partially saved",
        description: `Saved ${successCount} document${successCount !== 1 ? 's' : ''}, ${errorCount} failed`,
        variant: "error",
      })
    } else {
      addToast({
        title: "Save failed",
        description: errors[0] || "Failed to save documents",
        variant: "error",
      })
    }
  }

  const currentDocument = documents[currentDocumentIndex]
  const completedCount = documents.filter(
    (d) => d.processing_status === "completed"
  ).length
  const failedCount = documents.filter((d) => d.processing_status === "failed").length
  const pendingCount = documents.filter((d) => d.processing_status === "pending").length
  const processingCount = documents.filter(
    (d) => d.processing_status === "processing"
  ).length

  // Show validation view if in validation mode
  if (showValidation && currentDocument) {
    return (
      <DocumentValidationView
        document={currentDocument}
        documentIndex={currentDocumentIndex}
        totalDocuments={documents.length}
        completedCount={completedCount}
        onNext={handleNextDocument}
        onPrevious={handlePreviousDocument}
        onUpdateData={(data) => updateDocumentData(currentDocument.id, data)}
        onToggleVerification={(field) =>
          toggleFieldVerification(currentDocument.id, field)
        }
        onBack={() => setShowValidation(false)}
        onSave={async () => {
          if (!currentDocument.file || !currentDocument.document_type) {
            addToast({
              title: "Cannot save document",
              description: "Document type not detected or file missing",
              variant: "error",
            })
            return
          }

          try {
            // Prepare form data
            const formData = new FormData()
            formData.append("file", currentDocument.file)
            formData.append("document_type", currentDocument.document_type)
            formData.append(
              "extracted_data",
              JSON.stringify(currentDocument.editable_data || currentDocument.extracted_data || {})
            )
            formData.append(
              "confidence_score",
              String(currentDocument.confidence_score || 0)
            )

            // Save document - Use httpOnly cookies for authentication (HIPAA-008)
            const response = await fetch(UPLOAD_API.SAVE_DOCUMENT, {
              method: "POST",
              credentials: 'include',  // Send httpOnly access_token cookie
              body: formData,
            })

            if (!response.ok) {
              // Handle 401 specifically
              if (response.status === 401) {
                addToast({
                  title: "Authentication required",
                  description: "Please log in again to save documents",
                  variant: "error",
                })
                return
              }

              const error = await response.json()
              throw new Error(error.detail || "Failed to save document")
            }

            const savedDoc = await response.json()

            addToast({
              title: "Document saved",
              description: `${currentDocument.file.name} has been saved successfully`,
              variant: "success",
            })

            // Handoff: Redirect to create License/CME from document based on type
            const documentType = currentDocument.document_type
            const documentId = savedDoc.id

            // If more documents to review, ask user what to do
            const hasMoreDocuments = currentDocumentIndex < documents.length - 1

            if (hasMoreDocuments) {
              // For batch uploads, continue to next document
              // User can access saved documents later from My Documents page
              handleNextDocument()
            } else {
              // Last document - redirect to My Documents to verify save
              setShowValidation(false)

              addToast({
                title: "All documents saved",
                description: "View your saved documents in 'My Documents'",
                variant: "success",
              })
              router.push("/dashboard/documents")
            }
          } catch (error) {
            addToast({
              title: "Error saving document",
              description: error instanceof Error ? error.message : "Failed to save document",
              variant: "error",
            })
          }
        }}
        onSaveAll={handleSaveAll}
      />
    )
  }

  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8">
        <Button variant="ghost" onClick={() => router.back()} className="mb-4">
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back
        </Button>
        <div className="flex items-center gap-3 mb-3">
          <div className="p-3 bg-primary/10 rounded-lg">
            <Upload className="h-8 w-8 text-primary" />
          </div>
          <div>
            <h1 className="text-3xl font-bold tracking-tight">
              <span className="text-navy-blue">Upload</span>{" "}
              <span className="text-deep-teal">Documents</span>
            </h1>
            <p className="text-muted-foreground">
              Upload up to {MAX_FILES} documents. We&apos;ll automatically detect the document type and extract the information for you.
            </p>
          </div>
        </div>
      </div>

      {/* Backend Status Banner - Only show after client-side check */}
      {isMockMode && (
        <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 text-blue-600 mt-0.5 flex-shrink-0" />
            <div className="flex-1">
              <p className="text-sm font-medium text-blue-900">
                Using Demo Mode
              </p>
              <p className="text-xs text-blue-700 mt-1">
                The backend document parsing service is not yet available. Documents will be processed with mock data for demonstration purposes.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Upload Area */}
      <Card className="mb-6 border-2">
        <CardHeader>
          <CardTitle className="text-xl">Upload Documents</CardTitle>
          <CardDescription className="text-base">
            Drag and drop files here, or click to select. PDF, JPG, or PNG (max 10MB each)
          </CardDescription>
        </CardHeader>
        <CardContent>
          {documents.length < MAX_FILES && (
            <div
              {...getRootProps()}
              className={cn(
                "border-2 border-dashed rounded-lg p-12 text-center cursor-pointer transition-all duration-200",
                isDragActive
                  ? "border-primary bg-primary/10 scale-[1.02]"
                  : "border-muted-foreground/25 hover:border-primary/50 hover:bg-primary/5",
                isProcessing && "opacity-50 cursor-not-allowed"
              )}
            >
              <input {...getInputProps()} />
              <div className="flex flex-col items-center justify-center">
                <div className={cn(
                  "p-4 rounded-full mb-4 transition-colors",
                  isDragActive ? "bg-primary/20" : "bg-primary/10"
                )}>
                  <Upload className={cn(
                    "h-16 w-16 transition-colors",
                    isDragActive ? "text-primary" : "text-primary/70"
                  )} />
                </div>
                <p className="text-lg font-semibold mb-2">
                  {isDragActive
                    ? "Drop the files here"
                    : "Drag and drop your documents here, or click to select"}
                </p>
                <p className="text-sm text-muted-foreground mb-4">
                  Supports PDF, JPG, and PNG files up to 10MB each
                </p>
                <div className="inline-flex items-center gap-2 px-4 py-2 bg-muted rounded-md">
                  <FileText className="h-4 w-4 text-muted-foreground" />
                  <span className="text-sm font-medium">
                    {documents.length} of {MAX_FILES} files uploaded
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Documents List */}
          {documents.length > 0 && (
            <div className="mt-6 space-y-3">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold">
                  Uploaded Documents ({documents.length})
                </h3>
                <div className="flex items-center gap-4 text-sm text-muted-foreground">
                  {completedCount > 0 && (
                    <span className="flex items-center gap-1">
                      <CheckCircle2 className="h-4 w-4 text-green-600" />
                      {completedCount} completed
                    </span>
                  )}
                  {processingCount > 0 && (
                    <span className="flex items-center gap-1">
                      <LoadingSpinner className="h-4 w-4" />
                      {processingCount} processing
                    </span>
                  )}
                  {pendingCount > 0 && (
                    <span className="flex items-center gap-1">
                      <FileText className="h-4 w-4" />
                      {pendingCount} pending
                    </span>
                  )}
                  {failedCount > 0 && (
                    <span className="flex items-center gap-1">
                      <AlertCircle className="h-4 w-4 text-red-600" />
                      {failedCount} failed
                    </span>
                  )}
                </div>
              </div>

              {documents.map((doc, index) => (
                <div
                  key={doc.id}
                  className={cn(
                    "border rounded-lg p-4 flex items-center justify-between",
                    doc.processing_status === "completed" && "border-green-200 bg-green-50/50",
                    doc.processing_status === "failed" && "border-red-200 bg-red-50/50",
                    doc.processing_status === "processing" && "border-blue-200 bg-blue-50/50"
                  )}
                >
                  <div className="flex items-center gap-4 flex-1">
                    <FileText className="h-8 w-8 text-muted-foreground" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{doc.file.name}</p>
                      <p className="text-xs text-muted-foreground">
                        {formatFileSize(doc.file.size)}
                      </p>
                      {doc.document_type && (
                        <span
                          className={cn(
                            "inline-block mt-1 text-xs px-2 py-0.5 rounded",
                            getDocumentTypeColor(doc.document_type)
                          )}
                        >
                          {getDocumentTypeLabel(doc.document_type)}
                        </span>
                      )}
                      {doc.confidence_score && (
                        <span className="ml-2 text-xs text-muted-foreground">
                          {Math.round(doc.confidence_score * 100)}% confidence
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      {doc.processing_status === "processing" && (
                        <>
                          <LoadingSpinner className="h-4 w-4" />
                          <span className="text-sm text-muted-foreground">
                            Processing...
                          </span>
                        </>
                      )}
                      {doc.processing_status === "completed" && (
                        <CheckCircle2 className="h-5 w-5 text-green-600" />
                      )}
                      {doc.processing_status === "failed" && (
                        <>
                          <AlertCircle className="h-5 w-5 text-red-600" />
                          <div className="flex flex-col">
                            <span className="text-xs font-medium text-red-600">Processing Failed</span>
                            <span className="text-xs text-red-600">
                              {doc.error ? getUserFriendlyError(doc.error).message : "Unknown error"}
                            </span>
                          </div>
                        </>
                      )}
                      {doc.processing_status === "pending" && (
                        <span className="text-xs text-muted-foreground">Pending</span>
                      )}
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => removeDocument(doc.id)}
                    disabled={doc.processing_status === "processing"}
                    aria-label="Remove file"
                  >
                    <X className="h-4 w-4" />
                  </Button>
                </div>
              ))}
            </div>
          )}

          {/* Action Buttons */}
          {documents.length > 0 && (
            <div className="mt-6 space-y-3">
              {/* Save All Progress */}
              {isSavingAll && (
                <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-blue-900">
                      Saving documents...
                    </span>
                    <span className="text-sm text-blue-700">
                      {saveProgress.current} of {saveProgress.total}
                    </span>
                  </div>
                  <div className="w-full bg-blue-200 rounded-full h-2">
                    <div
                      className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                      style={{
                        width: `${(saveProgress.current / saveProgress.total) * 100}%`
                      }}
                    />
                  </div>
                </div>
              )}

              <div className="flex gap-3">
                <Button
                  variant="outline"
                  onClick={reset}
                  disabled={isProcessing || isSavingAll}
                  className="flex-1"
                >
                  Clear All
                </Button>
                <Button
                  onClick={handleStartValidation}
                  disabled={
                    isProcessing ||
                    isSavingAll ||
                    completedCount === 0 ||
                    documents.some((d) => d.processing_status === "processing")
                  }
                  variant="outline"
                  className="flex-1"
                >
                  <Eye className="mr-2 h-4 w-4" />
                  Review & Edit Individual
                </Button>
                <Button
                  onClick={handleSaveAll}
                  disabled={
                    isProcessing ||
                    isSavingAll ||
                    completedCount === 0 ||
                    documents.some((d) => d.processing_status === "processing")
                  }
                  className="flex-1 bg-green-600 hover:bg-green-700"
                >
                  <Save className="mr-2 h-4 w-4" />
                  Save All ({completedCount})
                </Button>
              </div>
              <p className="text-xs text-muted-foreground text-center">
                💡 Use "Save All" for quick batch save, or "Review & Edit Individual" to verify/edit each document
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Instructions */}
      <Card className="border-2">
        <CardHeader>
          <CardTitle className="text-2xl flex items-center gap-2">
            <Sparkles className="h-6 w-6 text-primary" />
            How it works
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-6">
            {/* Step 1 */}
            <div className="flex gap-4">
              <div className="flex-shrink-0">
                <div className="w-10 h-10 rounded-full bg-primary text-primary-foreground flex items-center justify-center font-bold text-lg">
                  1
                </div>
              </div>
              <div className="flex-1 pt-1">
                <h3 className="font-semibold text-lg mb-1">Upload up to 20 documents at a time</h3>
                <p className="text-muted-foreground text-sm">
                  Drag and drop your files or click to browse. Supports PDF, JPG, and PNG formats.
                </p>
              </div>
            </div>

            {/* Step 2 */}
            <div className="flex gap-4">
              <div className="flex-shrink-0">
                <div className="w-10 h-10 rounded-full bg-primary text-primary-foreground flex items-center justify-center font-bold text-lg">
                  2
                </div>
              </div>
              <div className="flex-1 pt-1">
                <h3 className="font-semibold text-lg mb-1 flex items-center gap-2">
                  AI does heavy lifting and extracts the information
                  <Sparkles className="h-5 w-5 text-primary" />
                </h3>
                <p className="text-muted-foreground text-sm">
                  Our intelligent system automatically detects document types and extracts all relevant data with high accuracy.
                </p>
              </div>
            </div>

            {/* Step 3 */}
            <div className="flex gap-4">
              <div className="flex-shrink-0">
                <div className="w-10 h-10 rounded-full bg-primary text-primary-foreground flex items-center justify-center font-bold text-lg">
                  3
                </div>
              </div>
              <div className="flex-1 pt-1">
                <h3 className="font-semibold text-lg mb-1 flex items-center gap-2">
                  You perform a quick review and make any edits in one simple view
                  <Search className="h-5 w-5 text-primary" />
                </h3>
                <p className="text-muted-foreground text-sm">
                  Review extracted information in an easy-to-use interface. Make corrections or add missing details as needed.
                </p>
              </div>
            </div>

            {/* Step 4 */}
            <div className="flex gap-4">
              <div className="flex-shrink-0">
                <div className="w-10 h-10 rounded-full bg-primary text-primary-foreground flex items-center justify-center font-bold text-lg">
                  4
                </div>
              </div>
              <div className="flex-1 pt-1">
                <h3 className="font-semibold text-lg mb-1 flex items-center gap-2">
                  One click save, after you approve and store your verified data directly into your account
                  <MousePointerClick className="h-5 w-5 text-primary" />
                </h3>
                <p className="text-muted-foreground text-sm">
                  Once you&apos;re satisfied with the accuracy, save everything with a single click. Your data is securely stored and ready to use.
                </p>
              </div>
            </div>
          </div>

          {/* Call to Action */}
          <div className="mt-8 p-4 bg-primary/5 border border-primary/20 rounded-lg">
            <p className="text-sm text-center font-medium">
              <span className="text-primary">💡 Pro Tip:</span> Upload multiple documents at once to save time. Our AI processes them in parallel!
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

