import { describe, it, expect, vi } from 'vitest'
import React from 'react'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { LicenseTable } from '../license-table'
import type { License } from '@/lib/types'

// Helper function to render with QueryClient wrapper
const renderWithClient = (ui: React.ReactElement) => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      {ui}
    </QueryClientProvider>
  )
}

const mockLicenses: License[] = [
  {
    id: '1',
    user_id: 'user-123',
    state: 'CA',
    license_number: 'A123456',
    license_type: 'MD',
    issue_date: '2020-01-15',
    expiration_date: '2026-01-15',
    status: 'active',
    renewal_cycle_months: 24,
    metadata: {
      specialty: 'Internal Medicine',
    },
    created_at: '2020-01-15T00:00:00Z',
    updated_at: '2020-01-15T00:00:00Z',
  },
  {
    id: '2',
    user_id: 'user-123',
    state: 'NY',
    license_number: 'B789012',
    license_type: 'MD',
    issue_date: '2019-06-01',
    expiration_date: '2025-06-01',
    status: 'active',
    renewal_cycle_months: 24,
    metadata: {
      specialty: 'Cardiology',
    },
    created_at: '2019-06-01T00:00:00Z',
    updated_at: '2019-06-01T00:00:00Z',
  },
  {
    id: '3',
    user_id: 'user-123',
    state: 'TX',
    license_number: 'C345678',
    license_type: 'MD',
    issue_date: '2018-03-10',
    expiration_date: '2024-03-10',
    status: 'expired',
    renewal_cycle_months: 24,
    metadata: null,
    created_at: '2018-03-10T00:00:00Z',
    updated_at: '2018-03-10T00:00:00Z',
  },
]

describe('LicenseTable', () => {
  it('renders license table with data', () => {
    renderWithClient(<LicenseTable licenses={mockLicenses} />)

    // These will FAIL - component doesn't exist yet!
    expect(screen.getByText('CA')).toBeInTheDocument()
    expect(screen.getByText('A123456')).toBeInTheDocument()
    expect(screen.getByText('Active')).toBeInTheDocument()
  })

  it('displays all license columns correctly', () => {
    renderWithClient(<LicenseTable licenses={mockLicenses} />)

    expect(screen.getByText('State')).toBeInTheDocument()
    expect(screen.getByText('License #')).toBeInTheDocument()
    expect(screen.getByText('Issue Date')).toBeInTheDocument()
    expect(screen.getByText('Expiration Date')).toBeInTheDocument()
    expect(screen.getByText('Status')).toBeInTheDocument()
    expect(screen.getByText('Specialty')).toBeInTheDocument()
    expect(screen.getByText('Actions')).toBeInTheDocument()
  })

  it('shows empty state when no licenses', () => {
    renderWithClient(<LicenseTable licenses={[]} />)

    expect(screen.getByText(/no licenses found/i)).toBeInTheDocument()
  })

  it('displays all licenses in the list', () => {
    renderWithClient(<LicenseTable licenses={mockLicenses} />)

    expect(screen.getByText('CA')).toBeInTheDocument()
    expect(screen.getByText('NY')).toBeInTheDocument()
    expect(screen.getByText('TX')).toBeInTheDocument()
    expect(screen.getByText('A123456')).toBeInTheDocument()
    expect(screen.getByText('B789012')).toBeInTheDocument()
    expect(screen.getByText('C345678')).toBeInTheDocument()
  })

  it('shows edit button for each license', () => {
    renderWithClient(<LicenseTable licenses={mockLicenses} />)

    const editButtons = screen.getAllByRole('button', { name: /edit/i })
    expect(editButtons).toHaveLength(mockLicenses.length)
  })

  it('shows delete button for each license', () => {
    renderWithClient(<LicenseTable licenses={mockLicenses} />)

    const deleteButtons = screen.getAllByRole('button', { name: /delete/i })
    expect(deleteButtons).toHaveLength(mockLicenses.length)
  })

  it('displays status badges with correct styling', () => {
    renderWithClient(<LicenseTable licenses={mockLicenses} />)

    expect(screen.getByText('Active')).toBeInTheDocument()
    expect(screen.getByText('Expiring Soon')).toBeInTheDocument()
    expect(screen.getByText('Expired')).toBeInTheDocument()
  })

  it('formats dates correctly', () => {
    renderWithClient(<LicenseTable licenses={[mockLicenses[0]]} />)

    const rows = screen.getAllByRole('row')
    const dataRow = rows[1]

    expect(within(dataRow).getByText('Jan 15, 2020')).toBeInTheDocument()
    expect(within(dataRow).getByText('Jan 15, 2026')).toBeInTheDocument()
  })

  it('handles licenses without specialty', () => {
    const licenseWithoutSpecialty: License = {
      ...mockLicenses[0],
      metadata: null,
    }

    renderWithClient(<LicenseTable licenses={[licenseWithoutSpecialty]} />)

    expect(screen.getByText('CA')).toBeInTheDocument()
    // Should show "N/A" or empty for specialty
    expect(screen.getByText(/N\/A|—|-/i)).toBeInTheDocument()
  })

  it('calls onEdit when edit button is clicked', async () => {
    const handleEdit = vi.fn()
    const user = userEvent.setup()

    renderWithClient(<LicenseTable licenses={mockLicenses} onEdit={handleEdit} />)

    const editButton = screen.getAllByRole('button', { name: /edit/i })[0]
    await user.click(editButton)

    expect(handleEdit).toHaveBeenCalledWith(mockLicenses[0])
  })

  it('calls onDelete when delete button is clicked', async () => {
    const handleDelete = vi.fn()
    const user = userEvent.setup()

    renderWithClient(<LicenseTable licenses={mockLicenses} onDelete={handleDelete} />)

    const deleteButton = screen.getAllByRole('button', { name: /delete/i })[0]
    await user.click(deleteButton)

    expect(handleDelete).toHaveBeenCalledWith(mockLicenses[0])
  })

  it('is accessible with proper ARIA labels', () => {
    renderWithClient(<LicenseTable licenses={mockLicenses} />)

    const table = screen.getByRole('table')
    expect(table).toHaveAttribute('aria-label', expect.stringContaining('license'))
  })

  it('supports keyboard navigation', async () => {
    const handleEdit = vi.fn()
    const user = userEvent.setup()

    renderWithClient(<LicenseTable licenses={mockLicenses} onEdit={handleEdit} />)

    const editButton = screen.getAllByRole('button', { name: /edit/i })[0]
    editButton.focus()
    await user.keyboard('{Enter}')

    expect(handleEdit).toHaveBeenCalled()
  })
})

