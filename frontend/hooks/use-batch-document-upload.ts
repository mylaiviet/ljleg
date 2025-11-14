"use client"

import { useState, useCallback, useRef } from "react"
import { useMutation } from "@tanstack/react-query"
import { UPLOAD_API } from "@/lib/api"
import type {
  ProcessedDocument,
  BatchUploadResponse,
  DocumentType,
  ExtractedData,
} from "@/lib/types"

/**
 * Hook for batch document upload with auto-detection.
 *
 * Features:
 * - Upload up to 20 documents at once
 * - Auto-detect document type (board_certification, state_license, etc.)
 * - Extract data matching Postgres schema
 * - Process documents individually with progress tracking
 *
 * @returns Batch upload state and functions
 */
export function useBatchDocumentUpload() {
  const [documents, setDocuments] = useState<ProcessedDocument[]>([])
  const [processingIndex, setProcessingIndex] = useState<number>(-1)
  // Client-safe counter for generating unique document IDs
  // Using ref to persist across renders without causing re-renders
  const documentIdCounter = useRef(0)

  /**
   * Process a single document with auto-detection
   */
  const processDocumentMutation = useMutation({
    mutationFn: async (file: File): Promise<{
      document_type: DocumentType
      extracted_data: ExtractedData
      confidence_score: number
      field_confidence: Record<string, number>
      warnings?: string[]
    }> => {
      const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK_UPLOAD !== "false"

      if (USE_MOCK) {
        // Warn about mock mode in development
        if (typeof window !== "undefined" && process.env.NODE_ENV === "development") {
          console.warn(
            "[Batch Upload] Using mock data - backend endpoint not available. Set NEXT_PUBLIC_USE_MOCK_UPLOAD=false to use real API."
          )
        }
        
        // Simulate API delay
        await new Promise((resolve) => setTimeout(resolve, 2000))

        // Mock auto-detection - randomly select document type for demo
        const mockTypes: DocumentType[] = [
          "state_license",
          "board_certification",
          "cme",
          "dea",
          "control_substance",
        ]
        const detectedType =
          mockTypes[Math.floor(Math.random() * mockTypes.length)]

        // Return mock data based on detected type
        if (detectedType === "state_license") {
          return {
            document_type: "state_license",
            extracted_data: {
              state: "CA",
              license_number: "A123456",
              license_type: "MD",
              issue_date: "2020-01-15",
              expiration_date: "2026-01-15",
              status: "active",
              renewal_cycle_months: 24,
            },
            confidence_score: 0.92,
            field_confidence: {
              state: 0.95,
              license_number: 0.98,
              license_type: 0.92,
              expiration_date: 0.90,
            },
          }
        } else if (detectedType === "board_certification") {
          return {
            document_type: "board_certification",
            extracted_data: {
              board_name: "American Board of Internal Medicine",
              specialty: "Internal Medicine",
              subspecialty: "Cardiology",
              certification_number: "123456",
              initial_certification_date: "2018-06-01",
              expiration_date: "2028-06-01",
              recertification_required: true,
              recertification_cycle_years: 10,
              status: "active",
            },
            confidence_score: 0.88,
            field_confidence: {
              board_name: 0.95,
              specialty: 0.90,
              certification_number: 0.85,
              expiration_date: 0.92,
            },
          }
        } else if (detectedType === "cme") {
          return {
            document_type: "cme",
            extracted_data: {
              title: "Advanced Cardiology Update 2024",
              provider: "American College of Cardiology",
              activity_type: "Conference",
              category: "Clinical",
              credits: 10.0,
              completion_date: "2024-03-15",
              state: "CA",
            },
            confidence_score: 0.93,
            field_confidence: {
              title: 0.98,
              provider: 0.95,
              credits: 0.96,
              completion_date: 0.93,
            },
          }
        } else if (detectedType === "dea") {
          return {
            document_type: "dea",
            extracted_data: {
              dea_number: "BC1234567",
              registration_type: "Practitioner",
              issue_date: "2023-01-01",
              expiration_date: "2026-01-01",
              status: "active",
              schedules: ["II", "III", "IV"],
            },
            confidence_score: 0.90,
            field_confidence: {
              dea_number: 0.98,
              expiration_date: 0.92,
              schedules: 0.85,
            },
          }
        } else {
          // control_substance
          return {
            document_type: "control_substance",
            extracted_data: {
              state: "CA",
              registration_number: "CS-123456",
              registration_type: "Practitioner",
              issue_date: "2023-01-01",
              expiration_date: "2026-01-01",
              status: "active",
            },
            confidence_score: 0.87,
            field_confidence: {
              state: 0.95,
              registration_number: 0.90,
              expiration_date: 0.88,
            },
          }
        }
      }

      // Real API call - Use httpOnly cookies for authentication (HIPAA-008)
      const formData = new FormData()
      formData.append("file", file)

      const response = await fetch(UPLOAD_API.PARSE_DOCUMENT_AUTO, {
        method: "POST",
        credentials: 'include',  // Send httpOnly access_token cookie
        // Don't set Content-Type - browser will set multipart/form-data with boundary
        body: formData,
      })

      if (!response.ok) {
        let errorMessage = "Failed to parse document"

        // Handle 401 specifically (authentication issue)
        if (response.status === 401) {
          errorMessage = "Not authenticated. Please log in again."
        } else {
          try {
            const error = await response.json()

            // Special handling for 404 (endpoint not implemented)
            if (response.status === 404) {
              errorMessage = "Backend endpoint not available. The document parsing service is not yet implemented."
            }
            // Handle error object
            else if (typeof error === "object" && error !== null) {
              errorMessage = error.detail || error.message || error.error || JSON.stringify(error)
            }
            // Handle string error
            else if (typeof error === "string") {
              errorMessage = error
            }
          } catch {
            // Failed to parse JSON error - use status text
            errorMessage = response.statusText || `HTTP ${response.status} error`
          }
        }

        throw new Error(errorMessage)
      }

      return response.json()
    },
  })

  /**
   * Process multiple documents sequentially
   */
  const processDocuments = useCallback(
    async (files: File[]) => {
      const MAX_FILES = 20
      if (files.length > MAX_FILES) {
        throw new Error(`Maximum ${MAX_FILES} files allowed`)
      }

      // Initialize documents state
      const initialDocuments: ProcessedDocument[] = files.map((file, index) => {
        // Use counter-based ID generator to prevent hydration mismatches
        // Counter only increments on client-side (guarded by typeof window check)
        const id = typeof window !== "undefined"
          ? `doc-${++documentIdCounter.current}-${index}`
          : `doc-temp-${index}` // Fallback for SSR (shouldn't happen with dynamic import)
        let filePreview: string | undefined

        // Create preview for images
        if (file.type.startsWith("image/")) {
          // Will be set asynchronously
        }

        return {
          id,
          file,
          filePreview,
          document_type: null,
          extracted_data: null,
          processing_status: "pending",
          verified_fields: new Set(),
          editable_data: {},
        }
      })

      setDocuments(initialDocuments)

      // Create previews for images (client-side only to prevent hydration errors)
      const documentsWithPreviews = await Promise.all(
        initialDocuments.map(async (doc) => {
          // Skip FileReader operations on server-side
          if (typeof window === "undefined") return doc
          
          if (doc.file.type.startsWith("image/")) {
            return new Promise<ProcessedDocument>((resolve) => {
              const reader = new FileReader()
              reader.onload = () => {
                resolve({
                  ...doc,
                  filePreview: reader.result as string,
                })
              }
              reader.onerror = () => resolve(doc)
              reader.readAsDataURL(doc.file)
            })
          }
          return doc
        })
      )

      setDocuments(documentsWithPreviews)

      // Process documents one by one
      for (let i = 0; i < files.length; i++) {
        setProcessingIndex(i)
        const doc = documentsWithPreviews[i]

        // Update status to processing
        setDocuments((prev) =>
          prev.map((d) =>
            d.id === doc.id ? { ...d, processing_status: "processing" } : d
          )
        )

        try {
          const result = await processDocumentMutation.mutateAsync(files[i])

          // Update document with extracted data
          setDocuments((prev) =>
            prev.map((d) =>
              d.id === doc.id
                ? {
                    ...d,
                    document_type: result.document_type,
                    extracted_data: result.extracted_data,
                    confidence_score: result.confidence_score,
                    field_confidence: result.field_confidence,
                    processing_status: "completed",
                    warnings: result.warnings,
                    editable_data: result.extracted_data as Record<string, any>,
                  }
                : d
            )
          )
        } catch (error) {
          // Update document with error - extract message properly
          let errorMessage = "Failed to process document"

          if (error instanceof Error) {
            errorMessage = error.message
          } else if (typeof error === "string") {
            errorMessage = error
          } else if (error && typeof error === "object") {
            // Handle error objects from API responses
            const errorObj = error as any
            errorMessage = errorObj.detail || errorObj.message || errorObj.error || JSON.stringify(error)
          }

          setDocuments((prev) =>
            prev.map((d) =>
              d.id === doc.id
                ? {
                    ...d,
                    processing_status: "failed",
                    error: errorMessage,
                  }
                : d
            )
          )
        }
      }

      setProcessingIndex(-1)
    },
    [processDocumentMutation]
  )

  /**
   * Remove a document from the list
   */
  const removeDocument = useCallback((id: string) => {
    setDocuments((prev) => prev.filter((d) => d.id !== id))
  }, [])

  /**
   * Update editable data for a document
   */
  const updateDocumentData = useCallback(
    (id: string, data: Record<string, any>) => {
      setDocuments((prev) =>
        prev.map((d) =>
          d.id === id ? { ...d, editable_data: { ...d.editable_data, ...data } } : d
        )
      )
    },
    []
  )

  /**
   * Toggle field verification for a document
   */
  const toggleFieldVerification = useCallback(
    (id: string, field: string) => {
      setDocuments((prev) =>
        prev.map((d) => {
          if (d.id !== id) return d
          const verifiedFields = new Set(d.verified_fields)
          if (verifiedFields.has(field)) {
            verifiedFields.delete(field)
          } else {
            verifiedFields.add(field)
          }
          return { ...d, verified_fields: verifiedFields }
        })
      )
    },
    []
  )

  /**
   * Reset all documents
   */
  const reset = useCallback(() => {
    setDocuments([])
    setProcessingIndex(-1)
  }, [])

  return {
    documents,
    processingIndex,
    isProcessing: processingIndex >= 0,
    processDocuments,
    removeDocument,
    updateDocumentData,
    toggleFieldVerification,
    reset,
  }
}

