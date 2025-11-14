import { describe, it, expect, vi, beforeEach } from 'vitest'
import React from 'react'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useLicenses } from '../use-licenses'
import type { License } from '@/lib/types'

// Mock the API module
vi.mock('@/lib/api', () => ({
  fetchApi: vi.fn(),
  LICENSES_API: {
    BASE: 'http://localhost:8000/api/licenses',
    BY_ID: (id: string) => `http://localhost:8000/api/licenses/${id}`,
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

describe('useLicenses', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('returns licenses data', async () => {
    const mockLicenses: License[] = [
      {
        id: '1',
        user_id: 'user-123',
        state: 'CA',
        license_number: 'A123456',
        issue_date: '2020-01-15',
        expiration_date: '2026-01-15',
        status: 'active',
        created_at: '2020-01-15T00:00:00Z',
        updated_at: '2020-01-15T00:00:00Z',
      },
    ]

    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue(mockLicenses)

    const { result } = renderHook(() => useLicenses(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.licenses).toEqual(mockLicenses)
    })
  })

  it('returns loading state initially', () => {
    const { result } = renderHook(() => useLicenses(), {
      wrapper: createWrapper(),
    })

    expect(result.current.isLoading).toBe(true)
  })

  it('returns error state when fetch fails', async () => {
    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockRejectedValue(new Error('Failed to fetch'))

    const { result } = renderHook(() => useLicenses(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.error).toBeDefined()
    })
  })

  it('provides createLicense mutation', async () => {
    const { fetchApi } = await import('@/lib/api')
    const newLicense: License = {
      id: '2',
      user_id: 'user-123',
      state: 'NY',
      license_number: 'B789012',
      issue_date: '2021-01-01',
      expiration_date: '2027-01-01',
      status: 'active',
      created_at: '2021-01-01T00:00:00Z',
      updated_at: '2021-01-01T00:00:00Z',
    }

    vi.mocked(fetchApi).mockResolvedValue(newLicense)

    const { result } = renderHook(() => useLicenses(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.createLicense).toBeDefined()
    })

    await result.current.createLicense.mutateAsync({
      state: 'NY',
      license_number: 'B789012',
      issue_date: '2021-01-01',
      expiration_date: '2027-01-01',
    })

    await waitFor(() => {
      expect(fetchApi).toHaveBeenCalledWith(
        expect.stringContaining('/api/licenses'),
        expect.objectContaining({
          method: 'POST',
        })
      )
    })
  })

  it('provides updateLicense mutation', async () => {
    const { fetchApi } = await import('@/lib/api')
    const updatedLicense: License = {
      id: '1',
      user_id: 'user-123',
      state: 'CA',
      license_number: 'A123456',
      issue_date: '2020-01-15',
      expiration_date: '2026-01-15',
      status: 'active',
      specialty: 'Internal Medicine',
      created_at: '2020-01-15T00:00:00Z',
      updated_at: '2020-01-15T00:00:00Z',
    }

    vi.mocked(fetchApi).mockResolvedValue(updatedLicense)

    const { result } = renderHook(() => useLicenses(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.updateLicense).toBeDefined()
    })

    await result.current.updateLicense.mutateAsync({
      id: '1',
      data: { specialty: 'Internal Medicine' },
    })

    await waitFor(() => {
      expect(fetchApi).toHaveBeenCalledWith(
        expect.stringContaining('/api/licenses/1'),
        expect.objectContaining({
          method: 'PUT',
        })
      )
    })
  })

  it('provides deleteLicense mutation', async () => {
    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue({})

    const { result } = renderHook(() => useLicenses(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.deleteLicense).toBeDefined()
    })

    await result.current.deleteLicense.mutateAsync('1')

    await waitFor(() => {
      expect(fetchApi).toHaveBeenCalledWith(
        expect.stringContaining('/api/licenses/1'),
        expect.objectContaining({
          method: 'DELETE',
        })
      )
    })
  })

  it('refetches licenses after successful create', async () => {
    const { fetchApi } = await import('@/lib/api')
    const mockLicenses: License[] = []
    const newLicense: License = {
      id: '1',
      user_id: 'user-123',
      state: 'CA',
      license_number: 'A123456',
      issue_date: '2020-01-15',
      expiration_date: '2026-01-15',
      status: 'active',
      created_at: '2020-01-15T00:00:00Z',
      updated_at: '2020-01-15T00:00:00Z',
    }

    vi.mocked(fetchApi)
      .mockResolvedValueOnce(mockLicenses) // Initial fetch
      .mockResolvedValueOnce(newLicense) // Create mutation
      .mockResolvedValueOnce([newLicense]) // Refetch after create

    const { result } = renderHook(() => useLicenses(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.licenses).toEqual(mockLicenses)
    })

    await result.current.createLicense.mutateAsync({
      state: 'CA',
      license_number: 'A123456',
      issue_date: '2020-01-15',
      expiration_date: '2026-01-15',
    })

    await waitFor(() => {
      expect(fetchApi).toHaveBeenCalledTimes(3) // Initial + create + refetch
    })
  })
})

