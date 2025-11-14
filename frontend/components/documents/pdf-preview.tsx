"use client"

import { useState, useEffect } from "react"
import { FileText, Loader2, AlertCircle } from "lucide-react"

interface PDFPreviewProps {
  file: File
  className?: string
}

/**
 * PDF Preview Component
 *
 * Displays PDF documents using browser's native PDF viewer.
 * Falls back to download link if preview not supported.
 *
 * Note: For production, consider using react-pdf or pdf.js for better control.
 */
export function PDFPreview({ file, className = "" }: PDFPreviewProps) {
  const [objectUrl, setObjectUrl] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    // Only run on client side
    if (typeof window === "undefined") return

    try {
      // Create object URL for PDF file
      const url = URL.createObjectURL(file)
      setObjectUrl(url)
      setIsLoading(false)

      // Cleanup: revoke object URL when component unmounts
      return () => {
        URL.revokeObjectURL(url)
      }
    } catch (err) {
      console.error("Failed to create PDF preview:", err)
      setError("Failed to load PDF preview")
      setIsLoading(false)
    }
  }, [file])

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center p-8 border-2 border-dashed rounded-lg bg-gray-50">
        <Loader2 className="h-8 w-8 text-muted-foreground animate-spin mb-2" />
        <p className="text-sm text-muted-foreground">Loading PDF preview...</p>
      </div>
    )
  }

  if (error || !objectUrl) {
    return (
      <div className="flex flex-col items-center justify-center p-8 border-2 border-dashed rounded-lg bg-red-50">
        <AlertCircle className="h-8 w-8 text-red-600 mb-2" />
        <p className="text-sm text-red-600 mb-4">{error || "Failed to load PDF"}</p>
        <a
          href={objectUrl || "#"}
          download={file.name}
          className="text-sm text-blue-600 hover:underline"
        >
          Download PDF instead
        </a>
      </div>
    )
  }

  return (
    <div className={`border rounded-lg overflow-hidden bg-gray-50 flex items-center justify-center ${className}`}>
      <object
        data={objectUrl}
        type="application/pdf"
        className="w-full h-full min-h-[70vh] max-h-[85vh]"
        style={{ objectFit: 'contain' }}
        aria-label={`PDF preview of ${file.name}`}
      >
        {/* Fallback for browsers that don't support embedded PDFs */}
        <div className="flex flex-col items-center justify-center p-8 h-full min-h-[70vh]">
          <FileText className="h-16 w-16 text-muted-foreground mb-4" />
          <p className="text-sm font-medium mb-2">{file.name}</p>
          <p className="text-xs text-muted-foreground mb-4">
            Your browser doesn't support embedded PDFs
          </p>
          <a
            href={objectUrl}
            download={file.name}
            className="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
          >
            <FileText className="mr-2 h-4 w-4" />
            Download PDF
          </a>
        </div>
      </object>
    </div>
  )
}
