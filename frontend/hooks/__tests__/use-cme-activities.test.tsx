import { describe, it, expect, vi, beforeEach } from "vitest"
import React from "react"
import { renderHook, waitFor } from "@testing-library/react"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { useCMEActivities } from "../use-cme-activities"
import type { CMEActivity } from "@/lib/types"

// Mock the API module
vi.mock("@/lib/api", () => ({
  fetchApi: vi.fn(),
  CME_API: {
    BASE: "http://localhost:8000/api/cme-activities",
    BY_ID: (id: string) => `http://localhost:8000/api/cme-activities/${id}`,
  },
}))

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  )
}

const baseActivity: CMEActivity = {
  id: "1",
  user_id: "user-123",
  title: "Advanced Cardiology",
  provider: "American Medical Association",
  activity_type: "Online Course",
  category: "Clinical",
  credits: 8,
  completion_date: "2024-01-15",
  state: "CA",
  certificate_url: null,
  notes: null,
  metadata: null,
  created_at: "2024-01-15T00:00:00Z",
  updated_at: "2024-01-15T00:00:00Z",
}

describe("useCMEActivities", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("returns activities data", async () => {
    const mockActivities: CMEActivity[] = [baseActivity]

    const { fetchApi } = await import("@/lib/api")
    vi.mocked(fetchApi).mockResolvedValue(mockActivities)

    const { result } = renderHook(() => useCMEActivities(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.activities).toEqual(mockActivities)
    })
  })

  it("returns loading state initially", () => {
    const { result } = renderHook(() => useCMEActivities(), {
      wrapper: createWrapper(),
    })

    expect(result.current.isLoading).toBe(true)
  })

  it("returns error state when fetch fails", async () => {
    const { fetchApi } = await import("@/lib/api")
    vi.mocked(fetchApi).mockRejectedValue(new Error("Failed to fetch"))

    const { result } = renderHook(() => useCMEActivities(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.error).toBeDefined()
    })
  })

  it("provides createActivity mutation", async () => {
    const { fetchApi } = await import("@/lib/api")
    const newActivity: CMEActivity = {
      ...baseActivity,
      id: "2",
      title: "Clinical Ethics Update",
      category: "Ethics",
      credits: 4,
      completion_date: "2024-02-01",
      state: null,
    }

    vi.mocked(fetchApi).mockResolvedValue(newActivity)

    const { result } = renderHook(() => useCMEActivities(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.createActivity).toBeDefined()
    })

    await result.current.createActivity.mutateAsync({
      title: "Clinical Ethics Update",
      provider: "Ethics Board",
      activity_type: "Workshop",
      category: "Ethics",
      credits: 4,
      completion_date: "2024-02-01",
      state: null,
    })

    await waitFor(() => {
      expect(fetchApi).toHaveBeenCalledWith(
        expect.stringContaining("/api/cme-activities"),
        expect.objectContaining({
          method: "POST",
        })
      )
    })
  })

  it("provides updateActivity mutation", async () => {
    const { fetchApi } = await import("@/lib/api")
    const updatedActivity: CMEActivity = {
      ...baseActivity,
      credits: 10,
    }

    vi.mocked(fetchApi).mockResolvedValue(updatedActivity)

    const { result } = renderHook(() => useCMEActivities(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.updateActivity).toBeDefined()
    })

    await result.current.updateActivity.mutateAsync({
      id: baseActivity.id,
      data: { credits: 10 },
    })

    await waitFor(() => {
      expect(fetchApi).toHaveBeenCalledWith(
        expect.stringContaining(`/api/cme-activities/${baseActivity.id}`),
        expect.objectContaining({
          method: "PUT",
        })
      )
    })
  })

  it("provides deleteActivity mutation", async () => {
    const { fetchApi } = await import("@/lib/api")
    vi.mocked(fetchApi).mockResolvedValue({})

    const { result } = renderHook(() => useCMEActivities(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.deleteActivity).toBeDefined()
    })

    await result.current.deleteActivity.mutateAsync(baseActivity.id)

    await waitFor(() => {
      expect(fetchApi).toHaveBeenCalledWith(
        expect.stringContaining(`/api/cme-activities/${baseActivity.id}`),
        expect.objectContaining({
          method: "DELETE",
        })
      )
    })
  })

  it("calculates total credits", async () => {
    const { fetchApi } = await import("@/lib/api")
    const mockActivities: CMEActivity[] = [
      baseActivity,
      {
        ...baseActivity,
        id: "2",
        title: "Opioid Prescribing Update",
        credits: 4,
        completion_date: "2024-02-01",
      },
    ]

    vi.mocked(fetchApi).mockResolvedValue(mockActivities)

    const { result } = renderHook(() => useCMEActivities(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.totalCredits).toBe(12)
    })
  })

  it("refetches activities after successful create", async () => {
    const { fetchApi } = await import("@/lib/api")
    const initialActivities: CMEActivity[] = []
    const createdActivity: CMEActivity = {
      ...baseActivity,
      title: "Telemedicine Best Practices",
      credits: 6,
      completion_date: "2024-03-10",
    }

    vi.mocked(fetchApi)
      .mockResolvedValueOnce(initialActivities) // Initial fetch
      .mockResolvedValueOnce(createdActivity) // Create mutation result
      .mockResolvedValueOnce([createdActivity]) // Refetch after create

    const { result } = renderHook(() => useCMEActivities(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.activities).toEqual(initialActivities)
    })

    await result.current.createActivity.mutateAsync({
      title: "Telemedicine Best Practices",
      provider: "Telehealth Association",
      activity_type: "Webinar",
      category: "Telemedicine",
      credits: 6,
      completion_date: "2024-03-10",
      state: "CA",
    })

    await waitFor(() => {
      expect(fetchApi).toHaveBeenCalledTimes(3)
    })
  })
})

