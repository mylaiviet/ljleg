"use client"

/**
 * My Documents Page
 *
 * Displays all uploaded documents in a searchable, filterable table.
 * Features:
 * - Document type icons
 * - Sortable columns
 * - Filter by type and status
 * - Search by filename
 * - Download and delete actions
 * - Pagination
 *
 * Author: Claude Code
 * Session: 20251108-145817
 */

import { useState } from "react"
import { useRouter } from "next/navigation"
import { useDocuments, getDocumentDownloadUrl } from "@/hooks/use-documents"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  FileText,
  Award,
  GraduationCap,
  CreditCard,
  Pill,
  BadgeCheck,
  File,
  Download,
  Trash2,
  Search,
  Filter,
  FileCheck,
  AlertCircle,
  Clock,
  CheckCircle,
  XCircle,
  Eye,
} from "lucide-react"
import type { Document, DocumentType, DocumentStatus } from "@/lib/types"
import { format } from "date-fns"

/**
 * Get icon for document type
 */
function getDocumentTypeIcon(type: DocumentType) {
  const iconClass = "h-5 w-5"

  switch (type) {
    case "state_license":
      return <BadgeCheck className={iconClass + " text-blue-600"} />
    case "board_certification":
      return <FileCheck className={iconClass + " text-green-600"} />
    case "cme":
      return <Award className={iconClass + " text-yellow-600"} />
    case "dea":
      return <Pill className={iconClass + " text-red-600"} />
    case "controlled_substance":
      return <CreditCard className={iconClass + " text-purple-600"} />
    case "drivers_license":
      return <CreditCard className={iconClass + " text-gray-600"} />
    case "diploma":
      return <GraduationCap className={iconClass + " text-indigo-600"} />
    case "other":
      return <File className={iconClass + " text-gray-500"} />
    default:
      return <FileText className={iconClass + " text-gray-500"} />
  }
}

/**
 * Get human-readable document type name
 */
function getDocumentTypeName(type: DocumentType): string {
  const names: Record<DocumentType, string> = {
    state_license: "State License",
    board_certification: "Board Certification",
    cme: "CME Certificate",
    dea: "DEA Registration",
    controlled_substance: "Controlled Substance",
    drivers_license: "Driver's License",
    diploma: "Medical Diploma",
    other: "Other Document",
  }
  return names[type]
}

/**
 * Get status badge component
 */
function getStatusBadge(status: DocumentStatus) {
  const baseClass = "inline-flex items-center gap-1 px-2 py-1 rounded text-xs font-medium"

  switch (status) {
    case "approved":
      return (
        <span className={`${baseClass} bg-green-100 text-green-800`}>
          <CheckCircle className="h-3 w-3" />
          Approved
        </span>
      )
    case "review":
      return (
        <span className={`${baseClass} bg-yellow-100 text-yellow-800`}>
          <Clock className="h-3 w-3" />
          Review
        </span>
      )
    case "parsed":
      return (
        <span className={`${baseClass} bg-blue-100 text-blue-800`}>
          <FileCheck className="h-3 w-3" />
          Parsed
        </span>
      )
    case "error":
      return (
        <span className={`${baseClass} bg-red-100 text-red-800`}>
          <AlertCircle className="h-3 w-3" />
          Error
        </span>
      )
    case "rejected":
      return (
        <span className={`${baseClass} bg-red-100 text-red-800`}>
          <XCircle className="h-3 w-3" />
          Rejected
        </span>
      )
    default:
      return (
        <span className={`${baseClass} bg-gray-100 text-gray-800`}>
          {status}
        </span>
      )
  }
}

/**
 * Format file size for display
 */
function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function MyDocumentsPage() {
  const router = useRouter()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [filterType, setFilterType] = useState<DocumentType | null>(null)
  const [filterStatus, setFilterStatus] = useState<DocumentStatus | null>(null)

  const { documents, total, hasMore, isLoading, deleteDocument, isDeleting } = useDocuments({
    page,
    pageSize: 20,
    search: search || null,
    documentType: filterType,
    documentStatus: filterStatus,
  })

  const handleView = (documentId: string) => {
    router.push(`/dashboard/documents/${documentId}`)
  }

  const handleDelete = (documentId: string, filename: string) => {
    if (confirm(`Are you sure you want to delete "${filename}"?`)) {
      deleteDocument(documentId)
    }
  }

  const handleDownload = (documentId: string, filename: string) => {
    const url = getDocumentDownloadUrl(documentId)
    const link = document.createElement("a")
    link.href = url
    link.download = filename
    link.click()
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold">
          <span className="text-navy-blue">My</span>{" "}
          <span className="text-deep-teal">Documents</span>
        </h1>
        <p className="text-gray-600 mt-1">
          View and manage all your uploaded documents
        </p>
      </div>

      {/* Filters */}
      <div className="bg-white p-4 rounded-lg shadow space-y-4">
        <div className="flex items-center gap-4 flex-wrap">
          {/* Search */}
          <div className="flex-1 min-w-[250px]">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                type="text"
                placeholder="Search by filename..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-10"
              />
            </div>
          </div>

          {/* Type Filter */}
          <select
            value={filterType || ""}
            onChange={(e) => setFilterType(e.target.value as DocumentType || null)}
            className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Types</option>
            <option value="state_license">State License</option>
            <option value="board_certification">Board Certification</option>
            <option value="cme">CME Certificate</option>
            <option value="dea">DEA Registration</option>
            <option value="controlled_substance">Controlled Substance</option>
            <option value="diploma">Diploma</option>
            <option value="other">Other</option>
          </select>

          {/* Status Filter */}
          <select
            value={filterStatus || ""}
            onChange={(e) => setFilterStatus(e.target.value as DocumentStatus || null)}
            className="border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Status</option>
            <option value="approved">Approved</option>
            <option value="review">Review</option>
            <option value="parsed">Parsed</option>
            <option value="error">Error</option>
          </select>
        </div>

        {/* Results count */}
        <p className="text-sm text-gray-600">
          Showing {documents.length} of {total} document{total !== 1 ? "s" : ""}
        </p>
      </div>

      {/* Documents Table */}
      {isLoading ? (
        <div className="bg-white p-12 rounded-lg shadow text-center">
          <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent"></div>
          <p className="text-gray-600 mt-4">Loading documents...</p>
        </div>
      ) : documents.length === 0 ? (
        <div className="bg-white p-12 rounded-lg shadow text-center">
          <FileText className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-navy-blue mb-2">No documents found</h3>
          <p className="text-gray-600 mb-4">
            {search || filterType || filterStatus
              ? "Try adjusting your filters"
              : "Upload your first document to get started"}
          </p>
          <Button
            onClick={() => (window.location.href = "/dashboard/documents/upload")}
            className="bg-blue-600 hover:bg-blue-700"
          >
            Upload Document
          </Button>
        </div>
      ) : (
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Type
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Filename
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Uploaded By
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Upload Date
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Size
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center gap-2">
                        {getDocumentTypeIcon(doc.document_type)}
                        <span className="text-sm text-gray-900">
                          {getDocumentTypeName(doc.document_type)}
                        </span>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <button
                        onClick={() => handleView(doc.id)}
                        className="text-sm font-medium text-blue-600 hover:text-blue-800 hover:underline truncate max-w-xs text-left"
                      >
                        {doc.original_filename}
                      </button>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {getStatusBadge(doc.document_status)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                      {doc.uploaded_by_name}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                      {format(new Date(doc.uploaded_at), "MMM d, yyyy h:mm a")}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                      {formatFileSize(doc.file_size_bytes)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium space-x-2">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleView(doc.id)}
                        className="text-gray-600 hover:text-gray-800"
                        title="View document"
                      >
                        <Eye className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleDownload(doc.id, doc.original_filename)}
                        className="text-blue-600 hover:text-blue-700"
                        title="Download document"
                      >
                        <Download className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleDelete(doc.id, doc.original_filename)}
                        disabled={isDeleting}
                        className="text-red-600 hover:text-red-700"
                        title="Delete document"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          {total > 20 && (
            <div className="bg-gray-50 px-6 py-4 border-t border-gray-200 flex items-center justify-between">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(page - 1)}
                disabled={page === 1}
              >
                Previous
              </Button>
              <span className="text-sm text-gray-600">
                Page {page}
              </span>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(page + 1)}
                disabled={!hasMore}
              >
                Next
              </Button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
