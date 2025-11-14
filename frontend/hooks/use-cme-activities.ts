"use client"

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { fetchApi, CME_API } from "@/lib/api"
import type { CMEActivity, CreateCMEActivityRequest, UpdateCMEActivityRequest } from "@/lib/types"

// MOCK DATA (matching backend API contract v1.0.0)
const MOCK_ACTIVITIES: CMEActivity[] = [
  {
    id: "1",
    user_id: "current-user",
    title: "Advanced Cardiology",
    provider: "American Medical Association",
    activity_type: "Online Course",
    category: "Clinical",
    credits: 8.0,
    completion_date: "2024-01-15",
    state: "CA",
    certificate_url: null,
    notes: "Advanced cardiology course",
    metadata: null,
    created_at: "2024-01-15T00:00:00Z",
    updated_at: "2024-01-15T00:00:00Z",
  },
  {
    id: "2",
    user_id: "current-user",
    title: "Ethics in Medicine",
    provider: "Medical Ethics Board",
    activity_type: "Workshop",
    category: "Ethics",
    credits: 4.0,
    completion_date: "2024-02-20",
    state: null,
    certificate_url: null,
    notes: null,
    metadata: null,
    created_at: "2024-02-20T00:00:00Z",
    updated_at: "2024-02-20T00:00:00Z",
  },
  {
    id: "3",
    user_id: "current-user",
    title: "Pain Management",
    provider: "Pain Management Institute",
    activity_type: "Conference",
    category: "Pain Management",
    credits: 6.0,
    completion_date: "2024-03-10",
    state: "CA",
    certificate_url: "https://example.com/cert.pdf",
    notes: "Pain management certification",
    metadata: null,
    created_at: "2024-03-10T00:00:00Z",
    updated_at: "2024-03-10T00:00:00Z",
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
 * Calculates total CME credits from an array of activities.
 *
 * @param {CMEActivity[]} activities - Array of CME activities
 * @returns {number} Total credits across all activities
 */
function calculateTotalCredits(activities: CMEActivity[]): number {
  if (!Array.isArray(activities)) return 0
  return activities.reduce((sum, activity) => sum + activity.credits, 0)
}

/**
 * Fetches CME activities from API or returns mock data.
 *
 * @returns {Promise<CMEActivity[]>} Promise resolving to array of CME activities
 * @throws {Error} If API call fails
 */
async function fetchCMEActivities(): Promise<CMEActivity[]> {
  if (shouldUseMockData()) {
    return createMockPromise(MOCK_ACTIVITIES)
  }
  return fetchApi<CMEActivity[]>(CME_API.BASE)
}

/**
 * Creates a new CME activity via API or returns mock data.
 *
 * @param {CreateCMEActivityRequest} data - CME activity creation data
 * @returns {Promise<CMEActivity>} Promise resolving to created activity
 * @throws {Error} If API call fails
 */
async function createActivityApi(data: CreateCMEActivityRequest): Promise<CMEActivity> {
  if (shouldUseMockData()) {
    const newActivity: CMEActivity = {
      id: String(Date.now()),
      user_id: "current-user",
      ...data,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    }
    return createMockPromise(newActivity)
  }
  return fetchApi<CMEActivity>(CME_API.BASE, {
    method: "POST",
    body: JSON.stringify(data),
  })
}

/**
 * Updates an existing CME activity via API or returns mock data.
 *
 * @param {string} id - CME activity ID
 * @param {UpdateCMEActivityRequest} data - CME activity update data
 * @returns {Promise<CMEActivity>} Promise resolving to updated activity
 * @throws {Error} If activity not found or API call fails
 */
async function updateActivityApi(
  id: string,
  data: UpdateCMEActivityRequest
): Promise<CMEActivity> {
  if (shouldUseMockData()) {
    const existing = MOCK_ACTIVITIES.find((a) => a.id === id)
    if (!existing) {
      throw new Error(`CME activity with id ${id} not found`)
    }
    const updated: CMEActivity = {
      ...existing,
      ...data,
      updated_at: new Date().toISOString(),
    }
    return createMockPromise(updated)
  }
  return fetchApi<CMEActivity>(CME_API.BY_ID(id), {
    method: "PUT",
    body: JSON.stringify(data),
  })
}

/**
 * Deletes a CME activity via API or returns mock success.
 *
 * @param {string} id - CME activity ID
 * @returns {Promise<void>} Promise that resolves when deletion completes
 * @throws {Error} If API call fails
 */
async function deleteActivityApi(id: string): Promise<void> {
  if (shouldUseMockData()) {
    return createMockPromise<void>(undefined)
  }
  return fetchApi<void>(CME_API.BY_ID(id), {
    method: "DELETE",
  })
}

/**
 * Hook for managing CME (Continuing Medical Education) activities.
 *
 * Provides React Query hooks for fetching, creating, updating, and deleting CME activities.
 * Uses mock data during development (when NEXT_PUBLIC_USE_MOCK_DATA=true) and
 * real API calls in tests and production.
 *
 * @returns {Object} CME activity management hooks and data
 * @returns {CMEActivity[]} returns.activities - Array of CME activities
 * @returns {number} returns.totalCredits - Total CME credits across all activities
 * @returns {boolean} returns.isLoading - Loading state
 * @returns {Error | null} returns.error - Error state
 * @returns {UseMutationResult<CMEActivity, Error, CreateCMEActivityRequest>} returns.createActivity - Create mutation
 * @returns {UseMutationResult<CMEActivity, Error, {id: string, data: UpdateCMEActivityRequest}>} returns.updateActivity - Update mutation
 * @returns {UseMutationResult<void, Error, string>} returns.deleteActivity - Delete mutation
 *
 * @example
 * ```tsx
 * function CMEActivityPage() {
 *   const { activities, totalHours, isLoading, createActivity } = useCMEActivities()
 *
 *   if (isLoading) return <LoadingSpinner />
 *
 *   return (
 *     <div>
 *       <p>Total Credits: {totalCredits}</p>
 *       {activities.map(activity => (
 *         <ActivityCard key={activity.id} activity={activity} />
 *       ))}
 *     </div>
 *   )
 * }
 * ```
 *
 * @todo When CME-001 complete:
 * - Remove mock data (MOCK_ACTIVITIES constant)
 * - Remove shouldUseMockData() checks
 * - Update error handling to match backend responses
 * - Test with real backend API
 *
 * @see {@link https://tanstack.com/query/latest/docs/react/overview} React Query documentation
 * @see modules/cme/API-CONTRACT.md (will be created by Claude Code)
 */
export function useCMEActivities() {
  const queryClient = useQueryClient()

  // Query key constant for consistency
  const CME_ACTIVITIES_QUERY_KEY = ["cme-activities"] as const

  // Fetch CME activities query
  const {
    data: activities = [],
    isLoading,
    error,
  } = useQuery<CMEActivity[]>({
    queryKey: CME_ACTIVITIES_QUERY_KEY,
    queryFn: fetchCMEActivities,
    staleTime: 5 * 60 * 1000, // 5 minutes
  })

  // Calculate total credits (memoized via derived state)
  const totalCredits = calculateTotalCredits(activities)

  // Create activity mutation
  const createActivity = useMutation({
    mutationFn: createActivityApi,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: CME_ACTIVITIES_QUERY_KEY })
    },
    onError: (error: Error) => {
      console.error("Failed to create CME activity:", error)
    },
  })

  // Update activity mutation
  const updateActivity = useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateCMEActivityRequest }) =>
      updateActivityApi(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: CME_ACTIVITIES_QUERY_KEY })
    },
    onError: (error: Error) => {
      console.error("Failed to update CME activity:", error)
    },
  })

  // Delete activity mutation
  const deleteActivity = useMutation({
    mutationFn: deleteActivityApi,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: CME_ACTIVITIES_QUERY_KEY })
    },
    onError: (error: Error) => {
      console.error("Failed to delete CME activity:", error)
    },
  })

  return {
    activities,
    isLoading,
    error,
    totalCredits,
    createActivity,
    updateActivity,
    deleteActivity,
  }
}

