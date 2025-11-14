import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { StateStatusCard } from '../state-status-card'
import type { StateComplianceStatus } from '@/lib/types'

const mockStateCompliant: StateComplianceStatus = {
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
}

const mockStateAtRisk: StateComplianceStatus = {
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
  action_items: [
    '🟡 License expires in 60 days. Begin renewal process.',
    '🔴 Complete 18.0 CME hours urgently for TX renewal.',
  ],
}

const mockStateNonCompliant: StateComplianceStatus = {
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
  action_items: ['🔴 Critical: Complete 30.0 CME hours immediately'],
}

const mockStateExpired: StateComplianceStatus = {
  state: 'FL',
  state_name: 'Florida',
  license_id: 'license-4',
  license_type: 'MD',
  license_status: 'expired',
  expiration_date: '2024-12-01',
  days_until_expiration: -35,
  total_cme_required: 50.0,
  total_cme_earned: 50.0,
  cme_percentage: 100.0,
  compliance_status: 'expired',
  compliance_color: 'red',
  action_items: ['License has expired. Renew immediately.'],
}

describe('StateStatusCard', () => {
  it('renders compliant state correctly', () => {
    render(<StateStatusCard state={mockStateCompliant} />)

    expect(screen.getByText('California (CA)')).toBeInTheDocument()
    expect(screen.getByText('MD License')).toBeInTheDocument()
    expect(screen.getByText(/Compliant/i)).toBeInTheDocument()
    expect(screen.getByText(/50.0 \/ 50.0 hours/i)).toBeInTheDocument()
    expect(screen.getByText(/100.0%/i)).toBeInTheDocument()
  })

  it('renders at-risk state correctly', () => {
    render(<StateStatusCard state={mockStateAtRisk} />)

    expect(screen.getByText('Texas (TX)')).toBeInTheDocument()
    expect(screen.getByText(/At.?Risk/i)).toBeInTheDocument()
    expect(screen.getByText(/30.0 \/ 48.0 hours/i)).toBeInTheDocument()
    expect(screen.getByText(/62.5%/i)).toBeInTheDocument()
  })

  it('renders non-compliant state correctly', () => {
    render(<StateStatusCard state={mockStateNonCompliant} />)

    expect(screen.getByText('New York (NY)')).toBeInTheDocument()
    expect(screen.getByText(/Non.?Compliant/i)).toBeInTheDocument()
    expect(screen.getByText(/20.0 \/ 50.0 hours/i)).toBeInTheDocument()
  })

  it('renders expired state correctly', () => {
    render(<StateStatusCard state={mockStateExpired} />)

    expect(screen.getByText('Florida (FL)')).toBeInTheDocument()
    expect(screen.getByText(/Expired/i)).toBeInTheDocument()
    expect(screen.getByText(/Expired 35 days ago/i)).toBeInTheDocument()
  })

  it('displays expiration date correctly', () => {
    render(<StateStatusCard state={mockStateCompliant} />)

    expect(screen.getByText(/Dec 31, 2026/i)).toBeInTheDocument()
  })

  it('displays days until expiration correctly', () => {
    render(<StateStatusCard state={mockStateAtRisk} />)

    expect(screen.getByText(/Expires in 60 days/i)).toBeInTheDocument()
  })

  it('displays action items when present', () => {
    render(<StateStatusCard state={mockStateAtRisk} />)

    expect(screen.getByText(/Action Items/i)).toBeInTheDocument()
    expect(
      screen.getByText(/License expires in 60 days. Begin renewal process./i)
    ).toBeInTheDocument()
  })

  it('handles state without action items', () => {
    const stateWithoutActions: StateComplianceStatus = {
      ...mockStateCompliant,
      action_items: [],
    }

    render(<StateStatusCard state={stateWithoutActions} />)

    expect(screen.queryByText(/Action Items/i)).not.toBeInTheDocument()
  })

  it('displays license status badge', () => {
    render(<StateStatusCard state={mockStateCompliant} />)

    expect(screen.getByText(/Active/i)).toBeInTheDocument()
  })

  it('handles different license types', () => {
    render(<StateStatusCard state={mockStateNonCompliant} />)

    expect(screen.getByText('DO License')).toBeInTheDocument()
  })

  it('displays CME progress percentage', () => {
    render(<StateStatusCard state={mockStateCompliant} />)

    const progressText = screen.getByText(/100.0%/i)
    expect(progressText).toBeInTheDocument()
  })

  it('handles zero CME earned', () => {
    const stateWithZeroCME: StateComplianceStatus = {
      ...mockStateCompliant,
      total_cme_earned: 0.0,
      cme_percentage: 0.0,
    }

    render(<StateStatusCard state={stateWithZeroCME} />)

    expect(screen.getByText(/0.0 \/ 50.0 hours/i)).toBeInTheDocument()
  })

  it('handles over 100% CME completion', () => {
    const stateWithOverCompletion: StateComplianceStatus = {
      ...mockStateCompliant,
      total_cme_earned: 60.0,
      cme_percentage: 120.0,
    }

    render(<StateStatusCard state={stateWithOverCompletion} />)

    expect(screen.getByText(/60.0 \/ 50.0 hours/i)).toBeInTheDocument()
    expect(screen.getByText(/120.0%/i)).toBeInTheDocument()
  })

  it('formats days until expiration for tomorrow', () => {
    const stateExpiringTomorrow: StateComplianceStatus = {
      ...mockStateCompliant,
      days_until_expiration: 1,
    }

    render(<StateStatusCard state={stateExpiringTomorrow} />)

    expect(screen.getByText(/Expires tomorrow/i)).toBeInTheDocument()
  })

  it('formats days until expiration for today', () => {
    const stateExpiringToday: StateComplianceStatus = {
      ...mockStateCompliant,
      days_until_expiration: 0,
    }

    render(<StateStatusCard state={stateExpiringToday} />)

    expect(screen.getByText(/Expires today/i)).toBeInTheDocument()
  })
})








