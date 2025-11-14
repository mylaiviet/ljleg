import { useMutation } from "@tanstack/react-query"
import { UPLOAD_API } from "@/lib/api"

/**
 * Extracted data from document parsing.
 */
export interface ExtractedDocumentData {
  // Common fields
  document_type: "license" | "cme_certificate"
  confidence_scores?: Record<string, number>

  // License-specific fields
  state?: string
  license_type?: string
  license_number?: string
  issue_date?: string
  expiration_date?: string

  // CME-specific fields
  title?: string
  credits?: number
  completion_date?: string
  activity_type?: string
  provider?: string
  category?: string
}

/**
 * Document upload hook for AI-powered document parsing.
 *
 * Uses mock data when backend API is not available.
 * Switch to real API by setting USE_MOCK_UPLOAD=false in environment.
 */
export function useDocumentUpload() {
  const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK_UPLOAD !== "false"

  const uploadMutation = useMutation({
    mutationFn: async ({
      file,
      documentType,
    }: {
      file: File
      documentType: "license" | "cme_certificate"
    }): Promise<ExtractedDocumentData> => {
      if (USE_MOCK) {
        // Simulate API delay
        await new Promise((resolve) => setTimeout(resolve, 2000))

        // Return mock extracted data based on document type
        if (documentType === "license") {
          return {
            document_type: "license",
            state: "CA",
            license_type: "MD",
            license_number: "A123456",
            issue_date: "2020-01-15",
            expiration_date: "2026-01-15",
            confidence_scores: {
              state: 0.95,
              license_type: 0.92,
              license_number: 0.98,
              issue_date: 0.88,
              expiration_date: 0.90,
            },
          }
        } else {
          return {
            document_type: "cme_certificate",
            title: "Pain Management and Opioid Prescribing",
            provider: "American Medical Association",
            activity_type: "Online Course",
            category: "Pain Management",
            credits: 5.0,
            completion_date: "2025-11-01",
            confidence_scores: {
              title: 0.94,
              provider: 0.91,
              activity_type: 0.87,
              category: 0.89,
              credits: 0.96,
              completion_date: 0.93,
            },
          }
        }
      }

      // Real API call - Use httpOnly cookies for authentication (HIPAA-008)
      const formData = new FormData()
      formData.append("file", file)
      formData.append("document_type", documentType)

      const response = await fetch(UPLOAD_API.PARSE_DOCUMENT, {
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
            if (typeof error === "object" && error !== null) {
              errorMessage = error.detail || error.message || error.error || JSON.stringify(error)
            } else if (typeof error === "string") {
              errorMessage = error
            }
          } catch {
            errorMessage = response.statusText || `HTTP ${response.status} error`
          }
        }
        throw new Error(errorMessage)
      }

      return response.json()
    },
  })

  return {
    uploadDocument: uploadMutation.mutate,
    uploadAsync: uploadMutation.mutateAsync,
    isUploading: uploadMutation.isPending,
    error: uploadMutation.error,
    data: uploadMutation.data,
    reset: uploadMutation.reset,
  }
}

