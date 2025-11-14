import { describe, it, expect, vi, beforeEach } from 'vitest'
import React from 'react'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import {
  useComplianceStatus,
  useGapAnalysis,
  useComplianceSummaryReport,
  downloadActivitiesCSV,
} from '../use-compliance'
import type {
  ComplianceStatusResponse,
  GapAnalysisResponse,
  ComplianceSummaryReport,
} from '@/lib/types'

// Mock the API module
vi.mock('@/lib/api', () => ({
  fetchApi: vi.fn(),
  COMPLIANCE_API: {
    STATUS: 'http://localhost:8000/api/compliance/status',
    GAP_ANALYSIS: 'http://localhost:8000/api/compliance/gap-analysis',
    REPORTS_SUMMARY: 'http://localhost:8000/api/compliance/reports/summary',
    REPORTS_ACTIVITIES: 'http://localhost:8000/api/compliance/reports/activities',
  },
  getAuthToken: vi.fn(() => 'mock-token'),
}))

// Mock localStorage
const localStorageMock = {
  getItem: vi.fn(() => 'mock-token'),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
}
Object.defineProperty(window, 'localStorage', {
  value: localStorageMock,
})

// Mock fetch for CSV download
global.fetch = vi.fn()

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

describe('useComplianceStatus', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('returns compliance status data', async () => {
    const mockStatus: ComplianceStatusResponse = {
      user_id: 'user-123',
      total_licenses: 2,
      compliant_count: 1,
      at_risk_count: 0,
      non_compliant_count: 1,
      overall_status: 'non-compliant',
      overall_color: 'red',
      states: [
        {
          state: 'CA',
          state_name: 'California',
          license_id: 'license-1',
          license_type: 'MD',
          license_status: 'active',
          expiration_date: '2026-12-31',
          days_until_expiration: 365,
          total_cme_required: 50.0,
          total_cme_earned: 50.0,
          cme_percentage: 100.0,
          compliance_status: 'compliant',
          compliance_color: 'green',
          action_items: ['✅ CME requirements met for CA. Stay current!'],
        },
      ],
    }

    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue(mockStatus)

    const { result } = renderHook(() => useComplianceStatus(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.data).toEqual(mockStatus)
    })
  })

  it('returns loading state initially', () => {
    const { result } = renderHook(() => useComplianceStatus(), {
      wrapper: createWrapper(),
    })

    expect(result.current.isLoading).toBe(true)
  })

  it('returns error state when fetch fails', async () => {
    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockRejectedValue(new Error('Failed to fetch'))

    const { result } = renderHook(() => useComplianceStatus(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.error).toBeDefined()
    })
  })

  it('handles empty states array', async () => {
    const mockStatus: ComplianceStatusResponse = {
      user_id: 'user-123',
      total_licenses: 0,
      compliant_count: 0,
      at_risk_count: 0,
      non_compliant_count: 0,
      overall_status: 'compliant',
      overall_color: 'green',
      states: [],
    }

    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue(mockStatus)

    const { result } = renderHook(() => useComplianceStatus(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.data?.states).toEqual([])
    })
  })

  it('handles multiple states', async () => {
    const mockStatus: ComplianceStatusResponse = {
      user_id: 'user-123',
      total_licenses: 2,
      compliant_count: 1,
      at_risk_count: 1,
      non_compliant_count: 0,
      overall_status: 'at-risk',
      overall_color: 'yellow',
      states: [
        {
          state: 'CA',
          state_name: 'California',
          license_id: 'license-1',
          license_type: 'MD',
          license_status: 'active',
          expiration_date: '2026-12-31',
          days_until_expiration: 365,
          total_cme_required: 50.0,
          total_cme_earned: 50.0,
          cme_percentage: 100.0,
          compliance_status: 'compliant',
          compliance_color: 'green',
          action_items: [],
        },
        {
          state: 'TX',
          state_name: 'Texas',
          license_id: 'license-2',
          license_type: 'MD',
          license_status: 'active',
          expiration_date: '2025-03-15',
          days_until_expiration: 60,
          total_cme_required: 48.0,
          total_cme_earned: 30.0,
          cme_percentage: 62.5,
          compliance_status: 'at-risk',
          compliance_color: 'yellow',
          action_items: ['🟡 License expires in 60 days. Begin renewal process.'],
        },
      ],
    }

    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue(mockStatus)

    const { result } = renderHook(() => useComplianceStatus(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.data?.states).toHaveLength(2)
    })
  })

  it('handles network timeout error', async () => {
    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockRejectedValue(new Error('Network timeout'))

    const { result } = renderHook(() => useComplianceStatus(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.error).toBeDefined()
      expect(result.current.isLoading).toBe(false)
    })
  })
})

describe('useGapAnalysis', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('returns gap analysis data', async () => {
    const mockGapAnalysis: GapAnalysisResponse = {
      user_id: 'user-123',
      analysis_date: '2025-11-05',
      total_licenses: 1,
      states: [
        {
          state: 'CA',
          state_name: 'California',
          license_id: 'license-1',
          expiration_date: '2026-12-31',
          days_until_expiration: 365,
          total_required: 50.0,
          total_earned: 30.0,
          total_remaining: 20.0,
          category_gaps: [
            {
              category: 'Pain Management',
              required: 12.0,
              earned: 12.0,
              remaining: 0.0,
              is_complete: true,
            },
          ],
          is_on_track: true,
          urgency_level: 'low',
          recommendations: ['Complete 20.0 hours to meet requirements'],
        },
      ],
    }

    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue(mockGapAnalysis)

    const { result } = renderHook(() => useGapAnalysis(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.data).toEqual(mockGapAnalysis)
    })
  })

  it('returns loading state initially', () => {
    const { result } = renderHook(() => useGapAnalysis(), {
      wrapper: createWrapper(),
    })

    expect(result.current.isLoading).toBe(true)
  })

  it('returns error state when fetch fails', async () => {
    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockRejectedValue(new Error('Failed to fetch'))

    const { result } = renderHook(() => useGapAnalysis(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.error).toBeDefined()
    })
  })

  it('handles critical urgency level', async () => {
    const mockGapAnalysis: GapAnalysisResponse = {
      user_id: 'user-123',
      analysis_date: '2025-11-05',
      total_licenses: 1,
      states: [
        {
          state: 'TX',
          state_name: 'Texas',
          license_id: 'license-1',
          expiration_date: '2025-11-10',
          days_until_expiration: 5,
          total_required: 48.0,
          total_earned: 20.0,
          total_remaining: 28.0,
          category_gaps: [],
          is_on_track: false,
          urgency_level: 'critical',
          recommendations: ['Complete 28.0 hours urgently'],
        },
      ],
    }

    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue(mockGapAnalysis)

    const { result } = renderHook(() => useGapAnalysis(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.data?.states[0].urgency_level).toBe('critical')
    })
  })

  it('handles expired licenses', async () => {
    const mockGapAnalysis: GapAnalysisResponse = {
      user_id: 'user-123',
      analysis_date: '2025-11-05',
      total_licenses: 1,
      states: [
        {
          state: 'NY',
          state_name: 'New York',
          license_id: 'license-1',
          expiration_date: '2025-10-01',
          days_until_expiration: -35,
          total_required: 50.0,
          total_earned: 50.0,
          total_remaining: 0.0,
          category_gaps: [],
          is_on_track: false,
          urgency_level: 'critical',
          recommendations: ['License has expired. Renew immediately.'],
        },
      ],
    }

    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue(mockGapAnalysis)

    const { result } = renderHook(() => useGapAnalysis(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.data?.states[0].days_until_expiration).toBeLessThan(0)
    })
  })

  it('handles empty category gaps', async () => {
    const mockGapAnalysis: GapAnalysisResponse = {
      user_id: 'user-123',
      analysis_date: '2025-11-05',
      total_licenses: 1,
      states: [
        {
          state: 'CA',
          state_name: 'California',
          license_id: 'license-1',
          expiration_date: '2026-12-31',
          days_until_expiration: 365,
          total_required: 50.0,
          total_earned: 50.0,
          total_remaining: 0.0,
          category_gaps: [],
          is_on_track: true,
          urgency_level: 'low',
          recommendations: [],
        },
      ],
    }

    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue(mockGapAnalysis)

    const { result } = renderHook(() => useGapAnalysis(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.data?.states[0].category_gaps).toEqual([])
    })
  })
})

describe('useComplianceSummaryReport', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('returns summary report data', async () => {
    const mockReport: ComplianceSummaryReport = {
      user_id: 'user-123',
      generated_at: '2025-11-05',
      total_licenses: 1,
      compliant_licenses: 1,
      states: [
        {
          state: 'CA',
          state_name: 'California',
          license_id: 'license-1',
          license_type: 'MD',
          license_status: 'active',
          expiration_date: '2026-12-31',
          days_until_expiration: 365,
          total_cme_required: 50.0,
          total_cme_earned: 50.0,
          cme_percentage: 100.0,
          compliance_status: 'compliant',
          compliance_color: 'green',
          action_items: [],
        },
      ],
    }

    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockResolvedValue(mockReport)

    const { result } = renderHook(() => useComplianceSummaryReport(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.data).toEqual(mockReport)
    })
  })

  it('returns loading state initially', () => {
    const { result } = renderHook(() => useComplianceSummaryReport(), {
      wrapper: createWrapper(),
    })

    expect(result.current.isLoading).toBe(true)
  })

  it('returns error state when fetch fails', async () => {
    const { fetchApi } = await import('@/lib/api')
    vi.mocked(fetchApi).mockRejectedValue(new Error('Failed to fetch'))

    const { result } = renderHook(() => useComplianceSummaryReport(), {
      wrapper: createWrapper(),
    })

    await waitFor(() => {
      expect(result.current.error).toBeDefined()
    })
  })
})

describe('downloadActivitiesCSV', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorageMock.getItem.mockReturnValue('mock-token')
  })

  it('downloads CSV file successfully', async () => {
    const mockBlob = new Blob(['CSV content'], { type: 'text/csv' })
    const mockResponse = {
      ok: true,
      headers: {
        get: vi.fn((header: string) => {
          if (header === 'Content-Disposition') {
            return 'attachment; filename="cme_activities_2025-11-05.csv"'
          }
          return null
        }),
      },
      blob: vi.fn().mockResolvedValue(mockBlob),
    }

    vi.mocked(global.fetch).mockResolvedValue(mockResponse as unknown as Response)

    // Mock DOM methods
    const createElementSpy = vi.spyOn(document, 'createElement')
    const appendChildSpy = vi.spyOn(document.body, 'appendChild')
    const removeChildSpy = vi.spyOn(document.body, 'removeChild')
    const clickSpy = vi.fn()

    const mockAnchor = {
      href: '',
      download: '',
      click: clickSpy,
    } as unknown as HTMLAnchorElement

    createElementSpy.mockReturnValue(mockAnchor)
    appendChildSpy.mockImplementation(() => mockAnchor)
    removeChildSpy.mockImplementation(() => mockAnchor)

    // Mock URL.createObjectURL and revokeObjectURL
    const createObjectURLSpy = vi.spyOn(window.URL, 'createObjectURL')
    const revokeObjectURLSpy = vi.spyOn(window.URL, 'revokeObjectURL')
    createObjectURLSpy.mockReturnValue('blob:mock-url')
    revokeObjectURLSpy.mockImplementation(() => {})

    await downloadActivitiesCSV()

    expect(global.fetch).toHaveBeenCalledWith(
      'http://localhost:8000/api/compliance/reports/activities',
      {
        headers: {
          Authorization: 'Bearer mock-token',
        },
      }
    )
    expect(createObjectURLSpy).toHaveBeenCalled()
    expect(clickSpy).toHaveBeenCalled()
    expect(revokeObjectURLSpy).toHaveBeenCalled()
  })

  it('throws error when no token is available', async () => {
    localStorageMock.getItem.mockReturnValue(null)

    await expect(downloadActivitiesCSV()).rejects.toThrow('Authentication required')
  })

  it('throws error when fetch fails', async () => {
    vi.mocked(global.fetch).mockRejectedValue(new Error('Network error'))

    await expect(downloadActivitiesCSV()).rejects.toThrow()
  })

  it('handles non-OK response', async () => {
    const mockResponse = {
      ok: false,
      statusText: 'Internal Server Error',
    }

    vi.mocked(global.fetch).mockResolvedValue(mockResponse as Response)

    await expect(downloadActivitiesCSV()).rejects.toThrow()
  })

  it('uses default filename when Content-Disposition header is missing', async () => {
    const mockBlob = new Blob(['CSV content'], { type: 'text/csv' })
    const mockResponse = {
      ok: true,
      headers: {
        get: vi.fn(() => null),
      },
      blob: vi.fn().mockResolvedValue(mockBlob),
    }

    vi.mocked(global.fetch).mockResolvedValue(mockResponse as unknown as Response)

    const createElementSpy = vi.spyOn(document, 'createElement')
    const clickSpy = vi.fn()

    const mockAnchor = {
      href: '',
      download: '',
      click: clickSpy,
    } as unknown as HTMLAnchorElement

    createElementSpy.mockReturnValue(mockAnchor)
    vi.spyOn(document.body, 'appendChild').mockImplementation(() => mockAnchor)
    vi.spyOn(document.body, 'removeChild').mockImplementation(() => mockAnchor)
    vi.spyOn(window.URL, 'createObjectURL').mockReturnValue('blob:mock-url')
    vi.spyOn(window.URL, 'revokeObjectURL').mockImplementation(() => {})

    await downloadActivitiesCSV()

    expect(mockAnchor.download).toBe('cme_activities.csv')
  })
})








