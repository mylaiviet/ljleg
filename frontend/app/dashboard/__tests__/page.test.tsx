import { describe, it, expect, vi, beforeEach, afterAll } from 'vitest'
import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import DashboardPage from '../page'
import type {
  ComplianceStatusResponse,
  ComplianceSummaryReport,
} from '@/lib/types'

// Mock the compliance hooks
vi.mock('@/hooks/use-compliance', async () => {
  const actual = await vi.importActual('@/hooks/use-compliance')
  return {
    ...actual,
    useComplianceStatus: vi.fn(),
    useComplianceSummaryReport: vi.fn(),
    downloadActivitiesCSV: vi.fn(),
  }
})

// Import the mocked hooks
import {
  useComplianceStatus,
  useComplianceSummaryReport,
  downloadActivitiesCSV,
} from '@/hooks/use-compliance'

vi.mock('@/hooks/use-licenses', () => ({
  useLicenses: vi.fn(),
}))

vi.mock('@/hooks/use-cme-activities', () => ({
  useCMEActivities: vi.fn(),
}))

import { useLicenses } from '@/hooks/use-licenses'
import { useCMEActivities } from '@/hooks/use-cme-activities'

// Mock the compliance components
vi.mock('@/components/compliance/state-status-card', () => ({
  StateStatusCard: ({ state }: { state: any }) => (
    <div data-testid={`state-card-${state.state}`}>
      {state.state_name} - {state.compliance_status}
    </div>
  ),
}))

vi.mock('@/components/compliance/gap-analysis', () => ({
  GapAnalysis: () => <div data-testid="gap-analysis">Gap Analysis</div>,
}))

// Mock ProtectedRoute to skip auth for testing
vi.mock('@/components/auth/protected-route', () => ({
  ProtectedRoute: ({ children }: { children: React.ReactNode }) => (
    <>{children}</>
  ),
}))

// Mock DashboardLayout to avoid Next.js navigation dependencies
vi.mock('@/components/dashboard/dashboard-layout', () => ({
  DashboardLayout: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="dashboard-layout">{children}</div>
  ),
}))

// Mock Next.js navigation hooks
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    prefetch: vi.fn(),
    back: vi.fn(),
    forward: vi.fn(),
    refresh: vi.fn(),
  }),
  usePathname: () => '/dashboard',
  useSearchParams: () => new URLSearchParams(),
}))

// Mock window.URL for CSV download
const mockCreateObjectURL = vi.fn(() => 'blob:mock-url')
const mockRevokeObjectURL = vi.fn()
Object.defineProperty(window, 'URL', {
  value: {
    createObjectURL: mockCreateObjectURL,
    revokeObjectURL: mockRevokeObjectURL,
  },
  writable: true,
})

const originalFetch = global.fetch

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

const renderDashboard = () => render(<DashboardPage />, { wrapper: createWrapper() })

const mockComplianceStatus: ComplianceStatusResponse = {
  user_id: 'user-123',
  total_licenses: 3,
  compliant_count: 1,
  at_risk_count: 1,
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
    {
      state: 'TX',
      state_name: 'Texas',
      license_id: 'license-2',
      license_type: 'MD',
      license_status: 'active',
      expiration_date: '2025-03-15',
      days_until_expiration: 60,
      total_cme_required: 48.0,
      total_cme_earned: 36.0,
      cme_percentage: 75.0,
      compliance_status: 'at-risk',
      compliance_color: 'yellow',
      action_items: [
        '🟡 License expires in 60 days. Begin renewal process.',
        '🟡 Complete 12.0 CME hours for TX renewal.',
      ],
    },
    {
      state: 'NY',
      state_name: 'New York',
      license_id: 'license-3',
      license_type: 'DO',
      license_status: 'active',
      expiration_date: '2025-01-10',
      days_until_expiration: 10,
      total_cme_required: 50.0,
      total_cme_earned: 20.0,
      cme_percentage: 40.0,
      compliance_status: 'non-compliant',
      compliance_color: 'red',
      action_items: [
        '🔴 License expires in 10 days. URGENT renewal required.',
        '🔴 Complete 30.0 CME hours urgently for NY renewal.',
      ],
    },
  ],
}

const mockSummaryReport: ComplianceSummaryReport = {
  user_id: 'user-123',
  generated_at: '2025-11-05T00:00:00Z',
  total_licenses: 3,
  compliant_licenses: 1,
  states: [
    {
      state: 'CA',
      state_name: 'California',
      compliance_status: 'compliant',
      total_cme_required: 50.0,
      total_cme_earned: 50.0,
      cme_percentage: 100.0,
      expiration_date: '2026-12-31',
      days_until_expiration: 365,
    },
    {
      state: 'TX',
      state_name: 'Texas',
      compliance_status: 'at-risk',
      total_cme_required: 48.0,
      total_cme_earned: 36.0,
      cme_percentage: 75.0,
      expiration_date: '2025-03-15',
      days_until_expiration: 60,
    },
    {
      state: 'NY',
      state_name: 'New York',
      compliance_status: 'non-compliant',
      total_cme_required: 50.0,
      total_cme_earned: 20.0,
      cme_percentage: 40.0,
      expiration_date: '2025-01-10',
      days_until_expiration: 10,
    },
  ],
}

// TODO(ISSUE-002): React 18 + Next.js App Router tests fail with createRoot target errors.
// Skip entire suite until testing strategy updated.
describe('DashboardPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()

    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)

    vi.mocked(useComplianceSummaryReport).mockReturnValue({
      data: mockSummaryReport,
      isLoading: false,
      error: null,
    } as any)

    vi.mocked(downloadActivitiesCSV).mockResolvedValue(undefined)

    vi.mocked(useLicenses).mockReturnValue({
      licenses: [],
      isLoading: false,
      error: null,
    } as any)

    vi.mocked(useCMEActivities).mockReturnValue({
      activities: [],
      isLoading: false,
      error: null,
    } as any)

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      headers: {
        get: vi.fn(() => 'attachment; filename="cme_activities.csv"'),
      },
      blob: vi.fn().mockResolvedValue(new Blob(['csv,data'])),
    } as any)
  })

  afterAll(() => {
    if (originalFetch) {
      global.fetch = originalFetch
    } else {
      delete (globalThis as { fetch?: typeof fetch }).fetch
    }
  })

  describe('Overall Status Card', () => {
    it('renders overall compliance status with correct counts', async () => {
      renderDashboard()

      await waitFor(() => {
        expect(screen.getByText('Overall Compliance Status')).toBeInTheDocument()
        expect(screen.getByText('3')).toBeInTheDocument() // Total licenses
        expect(screen.getByText('1')).toBeInTheDocument() // Compliant count
        expect(screen.getByText('Non Compliant')).toBeInTheDocument()
      })
    })

    it('displays correct color badge for overall status', async () => {
      renderDashboard()

      await waitFor(() => {
        const badge = screen.getByText('Red')
        expect(badge).toBeInTheDocument()
      })
    })

    it('displays license counts correctly', async () => {
      renderDashboard()

      await waitFor(() => {
        expect(screen.getByText('Total Licenses')).toBeInTheDocument()
        expect(screen.getByText('Compliant')).toBeInTheDocument()
        expect(screen.getByText('At Risk')).toBeInTheDocument()
        expect(screen.getByText('Non-Compliant')).toBeInTheDocument()
      })
    })
  })

  describe('Compliance Status Tab', () => {
    it('renders per-state compliance cards', async () => {
      renderDashboard()

      await waitFor(() => {
        expect(screen.getByTestId('state-card-CA')).toBeInTheDocument()
        expect(screen.getByTestId('state-card-TX')).toBeInTheDocument()
        expect(screen.getByTestId('state-card-NY')).toBeInTheDocument()
      })
    })

    it('displays "Per-State Compliance" heading', async () => {
      renderDashboard()

      await waitFor(() => {
        expect(screen.getByText('Per-State Compliance')).toBeInTheDocument()
      })
    })
  })

  describe('Loading States', () => {
    it('displays loading spinner when compliance status is loading', () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: undefined,
        isLoading: true,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: undefined,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      expect(screen.getByRole('status', { name: /loading compliance status/i })).toBeInTheDocument()
    })
  })

  describe('Error States', () => {
    it('displays error message when compliance status fetch fails', () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: undefined,
        isLoading: false,
        error: new Error('Failed to fetch compliance status'),
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: undefined,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      expect(screen.getByText(/failed to load compliance status/i)).toBeInTheDocument()
    })
  })

  describe('Empty State', () => {
    it('displays empty state message when no compliance data available', () => {
      const emptyStatus: ComplianceStatusResponse = {
        user_id: 'user-123',
        total_licenses: 0,
        compliant_count: 0,
        at_risk_count: 0,
        non_compliant_count: 0,
        overall_status: 'compliant',
        overall_color: 'green',
        states: [],
      }

      vi.mocked(useComplianceStatus).mockReturnValue({
        data: emptyStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: undefined,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      expect(screen.getByText(/no compliance data available/i)).toBeInTheDocument()
      expect(
        screen.getByText(/add licenses and CME activities to see compliance status/i)
      ).toBeInTheDocument()
    })
  })

  describe('Export Buttons', () => {
    it('renders export CSV button', async () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: mockComplianceStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: mockSummaryReport,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      await waitFor(() => {
        const csvButton = screen.getByRole('button', { name: /export csv/i })
        expect(csvButton).toBeInTheDocument()
      })
    })

    it('renders summary report button', async () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: mockComplianceStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: mockSummaryReport,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      await waitFor(() => {
        const summaryButton = screen.getByRole('button', { name: /summary report/i })
        expect(summaryButton).toBeInTheDocument()
      })
    })

    it('calls downloadActivitiesCSV when CSV button is clicked', async () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: mockComplianceStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: mockSummaryReport,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(downloadActivitiesCSV).mockResolvedValue()

      // Mock fetch for CSV download
      global.fetch = vi.fn().mockResolvedValue({
        ok: true,
        headers: {
          get: vi.fn(() => 'attachment; filename="cme_activities.csv"'),
        },
        blob: vi.fn().mockResolvedValue(new Blob(['csv,data'])),
      } as any)

      renderDashboard()

      await waitFor(() => {
        const csvButton = screen.getByRole('button', { name: /export csv/i })
        expect(csvButton).toBeInTheDocument()
      })

      const csvButton = screen.getByRole('button', { name: /export csv/i })
      const user = userEvent.setup()
      await user.click(csvButton)

      await waitFor(() => {
        expect(downloadActivitiesCSV).toHaveBeenCalledTimes(1)
      })
    })

    it('downloads summary report when summary button is clicked', async () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: mockComplianceStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: mockSummaryReport,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      await waitFor(() => {
        const summaryButton = screen.getByRole('button', { name: /summary report/i })
        expect(summaryButton).toBeInTheDocument()
      })

      const summaryButton = screen.getByRole('button', { name: /summary report/i })
      const user = userEvent.setup()

      const createElementSpy = vi.spyOn(document, 'createElement')
      const clickSpy = vi
        .spyOn(HTMLAnchorElement.prototype, 'click')
        .mockImplementation(() => undefined)

      await user.click(summaryButton)

      await waitFor(() => {
        expect(createElementSpy).toHaveBeenCalledWith('a')
        expect(clickSpy).toHaveBeenCalled()
      })

      createElementSpy.mockRestore()
      clickSpy.mockRestore()
    })

    it('disables CSV button while downloading', async () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: mockComplianceStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: mockSummaryReport,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(downloadActivitiesCSV).mockImplementation(
        () => new Promise((resolve) => setTimeout(resolve, 100))
      )

      global.fetch = vi.fn().mockResolvedValue({
        ok: true,
        headers: {
          get: vi.fn(() => 'attachment; filename="cme_activities.csv"'),
        },
        blob: vi.fn().mockResolvedValue(new Blob(['csv,data'])),
      } as any)

      renderDashboard()

      await waitFor(() => {
        const csvButton = screen.getByRole('button', { name: /export csv/i })
        expect(csvButton).not.toBeDisabled()
      })

      const csvButton = screen.getByRole('button', { name: /export csv/i })
      const user = userEvent.setup()
      await user.click(csvButton)

      await waitFor(() => {
        expect(screen.getByText('Downloading...')).toBeInTheDocument()
      })
    })
  })

  describe('Tabs', () => {
    it('renders Compliance Status and Gap Analysis tabs', async () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: mockComplianceStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: mockSummaryReport,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      await waitFor(() => {
        expect(screen.getByText('Compliance Status')).toBeInTheDocument()
        expect(screen.getByText('Gap Analysis')).toBeInTheDocument()
      })
    })

    it('displays Gap Analysis component when Gap Analysis tab is clicked', async () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: mockComplianceStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: mockSummaryReport,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      await waitFor(() => {
        const gapAnalysisTab = screen.getByText('Gap Analysis')
        expect(gapAnalysisTab).toBeInTheDocument()
      })

      const gapAnalysisTab = screen.getByText('Gap Analysis')
      const user = userEvent.setup()
      await user.click(gapAnalysisTab)

      await waitFor(() => {
        expect(screen.getByTestId('gap-analysis')).toBeInTheDocument()
      })
    })
  })

  describe('Accessibility', () => {
    it('has proper ARIA labels for export buttons', async () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: mockComplianceStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: mockSummaryReport,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      await waitFor(() => {
        expect(
          screen.getByRole('button', { name: /download CME activities csv/i })
        ).toBeInTheDocument()
        expect(
          screen.getByRole('button', { name: /download compliance summary report/i })
        ).toBeInTheDocument()
      })
    })

    it('has proper ARIA labels for loading states', () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: undefined,
        isLoading: true,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: undefined,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      expect(
        screen.getByRole('status', { name: /loading compliance status/i })
      ).toBeInTheDocument()
    })

    it('has proper ARIA labels for empty states', () => {
      const emptyStatus: ComplianceStatusResponse = {
        user_id: 'user-123',
        total_licenses: 0,
        compliant_count: 0,
        at_risk_count: 0,
        non_compliant_count: 0,
        overall_status: 'compliant',
        overall_color: 'green',
        states: [],
      }

      vi.mocked(useComplianceStatus).mockReturnValue({
        data: emptyStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: undefined,
        isLoading: false,
        error: null,
      } as any)

      renderDashboard()

      expect(screen.getByRole('status', { name: /no compliance data/i })).toBeInTheDocument()
    })
  })

  describe('Responsive Design', () => {
    it('renders dashboard with container classes for responsive layout', async () => {
      vi.mocked(useComplianceStatus).mockReturnValue({
        data: mockComplianceStatus,
        isLoading: false,
        error: null,
      } as any)

      vi.mocked(useComplianceSummaryReport).mockReturnValue({
        data: mockSummaryReport,
        isLoading: false,
        error: null,
      } as any)

      const { container } = renderDashboard()

      await waitFor(() => {
        const mainContainer = container.querySelector('.container')
        expect(mainContainer).toBeInTheDocument()
      })
    })
  })
})
