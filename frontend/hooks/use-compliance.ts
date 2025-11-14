"use client"

import { useQuery } from "@tanstack/react-query"
import { fetchApi, COMPLIANCE_API } from "@/lib/api"
import type {
  ComplianceStatusResponse,
  GapAnalysisResponse,
  ComplianceSummaryReport,
} from "@/lib/types"

/**
 * Hook for fetching compliance status.
 *
 * @returns {Object} Compliance status query result
 * @returns {ComplianceStatusResponse | undefined} returns.data - Compliance status data
 * @returns {boolean} returns.isLoading - Loading state
 * @returns {Error | null} returns.error - Error state
 */
export function useComplianceStatus() {
  return useQuery<ComplianceStatusResponse>({
    queryKey: ["compliance", "status"],
    queryFn: () => fetchApi<ComplianceStatusResponse>(COMPLIANCE_API.STATUS),
    staleTime: 2 * 60 * 1000, // 2 minutes (compliance status can change)
    refetchOnWindowFocus: false, // Respect staleTime - don't auto-refetch on focus
  })
}

/**
 * Hook for fetching gap analysis.
 *
 * @returns {Object} Gap analysis query result
 * @returns {GapAnalysisResponse | undefined} returns.data - Gap analysis data
 * @returns {boolean} returns.isLoading - Loading state
 * @returns {Error | null} returns.error - Error state
 */
export function useGapAnalysis() {
  return useQuery<GapAnalysisResponse>({
    queryKey: ["compliance", "gap-analysis"],
    queryFn: () => fetchApi<GapAnalysisResponse>(COMPLIANCE_API.GAP_ANALYSIS),
    staleTime: 5 * 60 * 1000, // 5 minutes
    refetchOnWindowFocus: false, // Respect staleTime - don't auto-refetch on focus
  })
}

/**
 * Hook for fetching compliance summary report.
 *
 * @returns {Object} Summary report query result
 * @returns {ComplianceSummaryReport | undefined} returns.data - Summary report data
 * @returns {boolean} returns.isLoading - Loading state
 * @returns {Error | null} returns.error - Error state
 */
export function useComplianceSummaryReport() {
  return useQuery<ComplianceSummaryReport>({
    queryKey: ["compliance", "summary-report"],
    queryFn: () =>
      fetchApi<ComplianceSummaryReport>(COMPLIANCE_API.REPORTS_SUMMARY),
    staleTime: 5 * 60 * 1000, // 5 minutes
    refetchOnWindowFocus: false, // Don't auto-refetch reports
  })
}

/**
 * Downloads CME activities as CSV file.
 *
 * Uses httpOnly cookies for authentication (HIPAA-008).
 * No localStorage tokens or Authorization headers needed.
 *
 * @returns {Promise<void>} Promise that resolves when download completes
 * @throws {Error} If download fails (401 = not authenticated, 404 = endpoint not found)
 */
export async function downloadActivitiesCSV(): Promise<void> {
  // Use httpOnly cookies for authentication (HIPAA-008: XSS Protection)
  const response = await fetch(COMPLIANCE_API.REPORTS_ACTIVITIES, {
    method: "GET",
    credentials: "include", // Send httpOnly access_token cookie
    headers: {
      Accept: "text/csv", // Request CSV format
    },
  })

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error("Not authenticated. Please log in again.")
    } else if (response.status === 404) {
      throw new Error("CSV export endpoint not available")
    }
    throw new Error(`Failed to download CSV: ${response.statusText}`)
  }

  // Get filename from Content-Disposition header or use default
  const contentDisposition = response.headers.get("Content-Disposition")
  let filename = "cme_activities.csv"
  if (contentDisposition) {
    const filenameMatch = contentDisposition.match(/filename="(.+)"/)
    if (filenameMatch) {
      filename = filenameMatch[1]
    }
  }

  // Create blob and download
  const blob = await response.blob()
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement("a")
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  window.URL.revokeObjectURL(url)
}

