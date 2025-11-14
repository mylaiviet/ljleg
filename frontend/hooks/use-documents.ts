/**
 * Documents hook for managing document list operations.
 *
 * Provides functionality for:
 * - Fetching document list with pagination
 * - Filtering documents by type and status
 * - Deleting documents
 * - Downloading documents
 *
 * Author: Claude Code
 * Session: 20251108-145817
 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { fetchApi, DOCUMENTS_API } from "@/lib/api"
import type { Document, DocumentListResponse, DocumentType, DocumentStatus, DocumentUpdateRequest } from "@/lib/types"

/**
 * Fetch documents list with pagination and filters
 */
async function fetchDocuments(params: {
  page?: number
  pageSize?: number
  documentType?: DocumentType | null
  documentStatus?: DocumentStatus | null
  search?: string | null
}): Promise<DocumentListResponse> {
  const queryParams = new URLSearchParams()

  if (params.page) queryParams.append("page", params.page.toString())
  if (params.pageSize) queryParams.append("page_size", params.pageSize.toString())
  if (params.documentType) queryParams.append("document_type", params.documentType)
  if (params.documentStatus) queryParams.append("document_status", params.documentStatus)
  if (params.search) queryParams.append("search", params.search)

  const url = `${DOCUMENTS_API.BASE}?${queryParams.toString()}`

  return fetchApi<DocumentListResponse>(url)
}

/**
 * Fetch a single document by ID
 */
async function fetchDocument(documentId: string): Promise<Document> {
  return fetchApi<Document>(DOCUMENTS_API.BY_ID(documentId))
}

/**
 * Update a document
 */
async function updateDocument(documentId: string, data: DocumentUpdateRequest): Promise<Document> {
  return fetchApi<Document>(DOCUMENTS_API.BY_ID(documentId), {
    method: "PATCH",
    body: JSON.stringify(data),
  })
}

/**
 * Delete a document
 */
async function deleteDocument(documentId: string): Promise<void> {
  return fetchApi<void>(DOCUMENTS_API.BY_ID(documentId), {
    method: "DELETE",
  })
}

/**
 * Hook for managing documents list
 */
export function useDocuments(params: {
  page?: number
  pageSize?: number
  documentType?: DocumentType | null
  documentStatus?: DocumentStatus | null
  search?: string | null
}) {
  const queryClient = useQueryClient()

  // Fetch documents
  const {
    data,
    isLoading,
    error,
    refetch
  } = useQuery({
    queryKey: ["documents", params],
    queryFn: () => fetchDocuments(params),
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: deleteDocument,
    onSuccess: () => {
      // Invalidate and refetch documents list
      queryClient.invalidateQueries({ queryKey: ["documents"] })
    },
  })

  return {
    documents: data?.documents || [],
    total: data?.total || 0,
    page: data?.page || 1,
    pageSize: data?.page_size || 20,
    hasMore: data?.has_more || false,
    isLoading,
    error,
    refetch,
    deleteDocument: deleteMutation.mutate,
    isDeleting: deleteMutation.isPending,
  }
}

/**
 * Hook for managing a single document
 */
export function useDocument(documentId: string) {
  const queryClient = useQueryClient()

  // Fetch document
  const {
    data: document,
    isLoading,
    error,
    refetch
  } = useQuery({
    queryKey: ["document", documentId],
    queryFn: () => fetchDocument(documentId),
    enabled: !!documentId,
  })

  // Update mutation
  const updateMutation = useMutation({
    mutationFn: (data: DocumentUpdateRequest) => updateDocument(documentId, data),
    onSuccess: (updatedDocument) => {
      // Update the cached document
      queryClient.setQueryData(["document", documentId], updatedDocument)
      // Invalidate documents list to refresh
      queryClient.invalidateQueries({ queryKey: ["documents"] })
    },
  })

  return {
    document,
    isLoading,
    error,
    refetch,
    updateDocument: updateMutation.mutate,
    updateDocumentAsync: updateMutation.mutateAsync,
    isUpdating: updateMutation.isPending,
  }
}

/**
 * Get download URL for a document
 */
export function getDocumentDownloadUrl(documentId: string): string {
  return DOCUMENTS_API.DOWNLOAD(documentId)
}
