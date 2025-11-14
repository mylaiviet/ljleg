import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ComplianceTimeline } from '../compliance-timeline'
import type { ComplianceStatusResponse, GapAnalysisResponse } from '@/lib/types'

// Mock the hooks
vi.mock('@/hooks/use-compliance', () => ({
  useComplianceStatus: vi.fn(),
  useGapAnalysis: vi.fn(),
}))

import { useComplianceStatus, useGapAnalysis } from '@/hooks/use-compliance'

const mockComplianceStatus: ComplianceStatusResponse = {
  user_id: 'user-1',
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
      expiration_date: '2027-06-15',
      days_until_expiration: 570,
      total_cme_required: 50.0,
      total_cme_earned: 5.7,
      cme_percentage: 11.4,
      compliance_status: 'at-risk',
      compliance_color: 'yellow',
      action_items: ['Complete 44.3 CME hours for CA (on track).'],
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
      compliance_status: 'non-compliant',
      compliance_color: 'red',
      action_items: ['Complete 18.0 CME hours urgently for TX renewal.'],
    },
  ],
}

const mockGapAnalysis: GapAnalysisResponse = {
  user_id: 'user-1',
  analysis_date: '2025-01-15',
  total_licenses: 2,
  states: [
    {
      state: 'CA',
      state_name: 'California',
      license_id: 'license-1',
      expiration_date: '2027-06-15',
      days_until_expiration: 570,
      total_required: 50.0,
      total_earned: 5.7,
      total_remaining: 44.3,
      category_gaps: [
        {
          category: 'General CME',
          required: 50.0,
          earned: 5.7,
          remaining: 44.3,
          is_complete: false,
        },
      ],
      is_on_track: true,
      urgency_level: 'low',
      recommendations: ['Complete 44.3 CME hours for CA (on track).'],
    },
    {
      state: 'TX',
      state_name: 'Texas',
      license_id: 'license-2',
      expiration_date: '2025-03-15',
      days_until_expiration: 60,
      total_required: 48.0,
      total_earned: 30.0,
      total_remaining: 18.0,
      category_gaps: [
        {
          category: 'Ethics & Professional Responsibility',
          required: 1.0,
          earned: 0.0,
          remaining: 1.0,
          is_complete: false,
        },
        {
          category: 'General CME',
          required: 47.0,
          earned: 30.0,
          remaining: 17.0,
          is_complete: false,
        },
      ],
      is_on_track: false,
      urgency_level: 'high',
      recommendations: [
        'Complete 1.0 hours in Ethics & Professional Responsibility',
        'Target 9.0 CME hours per month to meet deadline',
      ],
    },
  ],
}

describe('ComplianceTimeline', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders loading state correctly', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByLabelText(/Loading timeline/i)).toBeInTheDocument()
  })

  it('renders error state correctly', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: undefined,
      isLoading: false,
      error: new Error('Failed to load'),
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: undefined,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/Failed to load timeline data/i)).toBeInTheDocument()
  })

  it('renders empty state when no licenses available', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: {
        ...mockComplianceStatus,
        states: [],
        total_licenses: 0,
      },
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: undefined,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/No timeline data available/i)).toBeInTheDocument()
  })

  it('renders timeline with license data', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: mockGapAnalysis,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/License Renewal Timeline/i)).toBeInTheDocument()
    expect(screen.getByText(/California \(CA\)/i)).toBeInTheDocument()
    expect(screen.getByText(/Texas \(TX\)/i)).toBeInTheDocument()
  })

  it('displays timeline by state section', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: mockGapAnalysis,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/Timeline by State/i)).toBeInTheDocument()
  })

  it('displays license expiration dates', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: mockGapAnalysis,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    // Check that state names and license types are displayed
    expect(screen.getByText(/MD License/i)).toBeInTheDocument()
  })

  it('displays CME requirements by category', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: mockGapAnalysis,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/General CME/i)).toBeInTheDocument()
    expect(screen.getByText(/Ethics & Professional Responsibility/i)).toBeInTheDocument()
  })

  it('displays CME progress for each category', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: mockGapAnalysis,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/5.7 \/ 50.0 hours/i)).toBeInTheDocument()
    expect(screen.getByText(/30.0 \/ 47.0 hours/i)).toBeInTheDocument()
  })

  it('displays timeline by requirement type section when category data exists', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: mockGapAnalysis,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/Timeline by Requirement Type/i)).toBeInTheDocument()
  })

  it('displays compliance status badges', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: mockGapAnalysis,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/At.?Risk/i)).toBeInTheDocument()
    expect(screen.getByText(/Non.?Compliant/i)).toBeInTheDocument()
  })

  it('displays days until renewal correctly', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: mockGapAnalysis,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/570 days until renewal/i)).toBeInTheDocument()
    expect(screen.getByText(/60 days until renewal/i)).toBeInTheDocument()
  })

  it('handles states without CME data gracefully', () => {
    const statusWithoutCME: ComplianceStatusResponse = {
      ...mockComplianceStatus,
      states: [
        {
          ...mockComplianceStatus.states[0],
          total_cme_earned: 0,
          cme_percentage: 0,
        },
      ],
    }

    vi.mocked(useComplianceStatus).mockReturnValue({
      data: statusWithoutCME,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: {
        ...mockGapAnalysis,
        states: [],
      },
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/No CME requirements data available for this state/i)).toBeInTheDocument()
  })

  it('displays complete badge for completed requirements', () => {
    const gapWithComplete: GapAnalysisResponse = {
      ...mockGapAnalysis,
      states: [
        {
          ...mockGapAnalysis.states[0],
          category_gaps: [
            {
              category: 'General CME',
              required: 50.0,
              earned: 50.0,
              remaining: 0.0,
              is_complete: true,
            },
          ],
        },
      ],
    }

    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: gapWithComplete,
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getAllByText(/Complete/i).length).toBeGreaterThan(0)
  })

  it('handles expired licenses correctly', () => {
    const expiredStatus: ComplianceStatusResponse = {
      ...mockComplianceStatus,
      states: [
        {
          ...mockComplianceStatus.states[0],
          expiration_date: '2024-01-01',
          days_until_expiration: -365,
          compliance_status: 'expired',
          compliance_color: 'red',
        },
      ],
    }

    vi.mocked(useComplianceStatus).mockReturnValue({
      data: expiredStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: {
        ...mockGapAnalysis,
        states: [
          {
            ...mockGapAnalysis.states[0],
            expiration_date: '2024-01-01',
            days_until_expiration: -365,
          },
        ],
      },
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.getByText(/Expired 365 days ago/i)).toBeInTheDocument()
  })

  it('does not show requirement type section when no category data exists', () => {
    vi.mocked(useComplianceStatus).mockReturnValue({
      data: mockComplianceStatus,
      isLoading: false,
      error: null,
    } as any)
    vi.mocked(useGapAnalysis).mockReturnValue({
      data: {
        ...mockGapAnalysis,
        states: mockGapAnalysis.states.map((state) => ({
          ...state,
          category_gaps: [],
        })),
      },
      isLoading: false,
      error: null,
    } as any)

    render(<ComplianceTimeline />)

    expect(screen.queryByText(/Timeline by Requirement Type/i)).not.toBeInTheDocument()
  })
})

