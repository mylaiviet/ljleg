"use client"

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { fetchApi, LICENSES_API } from "@/lib/api"
import type { License, CreateLicenseRequest, UpdateLicenseRequest } from "@/lib/types"

// MOCK DATA (matching backend API contract v1.0.0)
const MOCK_LICENSES: License[] = [
  {
    id: "1",
    user_id: "current-user",
    state: "CA",
    license_number: "A123456",
    license_type: "MD",
    issue_date: "2020-01-15",
    expiration_date: "2026-01-15",
    status: "active",
    renewal_cycle_months: 24,
    metadata: { specialty: "Internal Medicine" },
    created_at: "2020-01-15T00:00:00Z",
    updated_at: "2020-01-15T00:00:00Z",
  },
  {
    id: "2",
    user_id: "current-user",
    state: "NY",
    license_number: "B789012",
    license_type: "MD",
    issue_date: "2019-06-01",
    expiration_date: "2025-06-01",
    status: "active",
    renewal_cycle_months: 24,
    metadata: { specialty: "Cardiology" },
    created_at: "2019-06-01T00:00:00Z",
    updated_at: "2019-06-01T00:00:00Z",
  },
]

/**
 * Checks if mock data should be used based on environment variable.
 *
 * @returns {boolean} True if mock data should be used, false otherwise
 */
function shouldUseMockData(): boolean {
  return process.env.NEXT_PUBLIC_USE_MOCK_DATA === "true"
}

/**
 * Creates a delayed promise that resolves with mock data.
 *
 * @param {T} data - Data to resolve with
 * @param {number} delay - Delay in milliseconds (default: 500)
 * @returns {Promise<T>} Promise that resolves after delay
 */
function createMockPromise<T>(data: T, delay = 500): Promise<T> {
  return new Promise<T>((resolve) => {
    setTimeout(() => resolve(data), delay)
  })
}

/**
 * Fetches licenses from API or returns mock data.
 *
 * @returns {Promise<License[]>} Promise resolving to array of licenses
 * @throws {Error} If API call fails
 */
async function fetchLicenses(): Promise<License[]> {
  if (shouldUseMockData()) {
    return createMockPromise(MOCK_LICENSES)
  }
  return fetchApi<License[]>(LICENSES_API.BASE)
}

/**
 * Creates a new license via API or returns mock data.
 *
 * @param {CreateLicenseRequest} data - License creation data
 * @returns {Promise<License>} Promise resolving to created license
 * @throws {Error} If API call fails
 */
async function createLicenseApi(data: CreateLicenseRequest): Promise<License> {
  if (shouldUseMockData()) {
    const newLicense: License = {
      id: String(Date.now()),
      user_id: "current-user",
      ...data,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    }
    return createMockPromise(newLicense)
  }
  return fetchApi<License>(LICENSES_API.BASE, {
    method: "POST",
    body: JSON.stringify(data),
  })
}

/**
 * Updates an existing license via API or returns mock data.
 *
 * @param {string} id - License ID
 * @param {UpdateLicenseRequest} data - License update data
 * @returns {Promise<License>} Promise resolving to updated license
 * @throws {Error} If license not found or API call fails
 */
async function updateLicenseApi(
  id: string,
  data: UpdateLicenseRequest
): Promise<License> {
  if (shouldUseMockData()) {
    const existing = MOCK_LICENSES.find((l) => l.id === id)
    if (!existing) {
      throw new Error(`License with id ${id} not found`)
    }
    const updated: License = {
      ...existing,
      ...data,
      updated_at: new Date().toISOString(),
    }
    return createMockPromise(updated)
  }
  return fetchApi<License>(LICENSES_API.BY_ID(id), {
    method: "PUT",
    body: JSON.stringify(data),
  })
}

/**
 * Deletes a license via API or returns mock success.
 *
 * @param {string} id - License ID
 * @returns {Promise<void>} Promise that resolves when deletion completes
 * @throws {Error} If API call fails
 */
async function deleteLicenseApi(id: string): Promise<void> {
  if (shouldUseMockData()) {
    return createMockPromise<void>(undefined)
  }
  return fetchApi<void>(LICENSES_API.BY_ID(id), {
    method: "DELETE",
  })
}

/**
 * Hook for managing licenses.
 *
 * Provides React Query hooks for fetching, creating, updating, and deleting licenses.
 * Uses mock data during development (when NEXT_PUBLIC_USE_MOCK_DATA=true) and
 * real API calls in tests and production.
 *
 * @returns {Object} License management hooks and data
 * @returns {License[]} returns.licenses - Array of licenses
 * @returns {boolean} returns.isLoading - Loading state
 * @returns {Error | null} returns.error - Error state
 * @returns {UseMutationResult<License, Error, CreateLicenseRequest>} returns.createLicense - Create mutation
 * @returns {UseMutationResult<License, Error, {id: string, data: UpdateLicenseRequest}>} returns.updateLicense - Update mutation
 * @returns {UseMutationResult<void, Error, string>} returns.deleteLicense - Delete mutation
 *
 * @example
 * ```tsx
 * function LicensePage() {
 *   const { licenses, isLoading, createLicense } = useLicenses()
 *
 *   if (isLoading) return <LoadingSpinner />
 *
 *   return (
 *     <div>
 *       {licenses.map(license => (
 *         <LicenseCard key={license.id} license={license} />
 *       ))}
 *     </div>
 *   )
 * }
 * ```
 *
 * @todo When LICENSE-001 complete:
 * - Remove mock data (MOCK_LICENSES constant)
 * - Remove shouldUseMockData() checks
 * - Update error handling to match backend responses
 * - Test with real backend API
 *
 * @see {@link https://tanstack.com/query/latest/docs/react/overview} React Query documentation
 * @see modules/licenses/API-CONTRACT.md (will be created by Claude Code)
 */
export function useLicenses() {
  const queryClient = useQueryClient()

  // Query key constant for consistency
  const LICENSES_QUERY_KEY = ["licenses"] as const

  // Fetch licenses query
  const {
    data: licenses = [],
    isLoading,
    error,
  } = useQuery<License[]>({
    queryKey: LICENSES_QUERY_KEY,
    queryFn: fetchLicenses,
    staleTime: 5 * 60 * 1000, // 5 minutes
  })

  // Create license mutation
  const createLicense = useMutation({
    mutationFn: createLicenseApi,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: LICENSES_QUERY_KEY })
    },
    onError: (error: Error) => {
      console.error("Failed to create license:", error)
    },
  })

  // Update license mutation
  const updateLicense = useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateLicenseRequest }) =>
      updateLicenseApi(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: LICENSES_QUERY_KEY })
    },
    onError: (error: Error) => {
      console.error("Failed to update license:", error)
    },
  })

  // Delete license mutation
  const deleteLicense = useMutation({
    mutationFn: deleteLicenseApi,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: LICENSES_QUERY_KEY })
    },
    onError: (error: Error) => {
      console.error("Failed to delete license:", error)
    },
  })

  return {
    licenses,
    isLoading,
    error,
    createLicense,
    updateLicense,
    deleteLicense,
  }
}

