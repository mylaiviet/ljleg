import { describe, it, expect, vi } from 'vitest'
import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { LicenseForm } from '../license-form'
import type { License, CreateLicenseRequest } from '@/lib/types'

// Mock the DocumentUpload component
vi.mock('@/components/upload/document-upload', () => ({
  DocumentUpload: () => <div data-testid="document-upload">Document Upload Mock</div>,
}))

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

const mockLicense: License = {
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
}

describe('LicenseForm', () => {
  it('renders form fields for creating a new license', () => {
    renderWithClient(<LicenseForm onSubmit={vi.fn()} />)

    expect(screen.getByLabelText(/state/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/license number/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/license type/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/issue date/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/expiration date/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/status/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/renewal cycle/i)).toBeInTheDocument()
  })

  it('renders form with existing license data for editing', async () => {
    renderWithClient(<LicenseForm license={mockLicense} onSubmit={vi.fn()} />)

    await waitFor(() => {
      expect(screen.getByDisplayValue('CA')).toBeInTheDocument()
    })
    expect(screen.getByDisplayValue('A123456')).toBeInTheDocument()
    expect(screen.getByDisplayValue('2020-01-15')).toBeInTheDocument()
    expect(screen.getByDisplayValue('2026-01-15')).toBeInTheDocument()
  })

  it('shows submit button with correct text for create mode', () => {
    renderWithClient(<LicenseForm onSubmit={vi.fn()} />)

    expect(screen.getByRole('button', { name: /add license|create/i })).toBeInTheDocument()
  })

  it('shows submit button with correct text for edit mode', () => {
    renderWithClient(<LicenseForm license={mockLicense} onSubmit={vi.fn()} />)

    expect(screen.getByRole('button', { name: /update|save/i })).toBeInTheDocument()
  })

  it('validates required fields', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn()

    renderWithClient(<LicenseForm onSubmit={handleSubmit} />)

    const submitButton = screen.getByRole('button', { name: /add|create|submit/i })
    await user.click(submitButton)

    await waitFor(
      () => {
        expect(handleSubmit).not.toHaveBeenCalled()
        expect(screen.getByText(/state is required/i)).toBeInTheDocument()
      },
      { timeout: 3000 }
    )
  })

  it('submits form with correct data', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn()

    renderWithClient(<LicenseForm onSubmit={handleSubmit} />)

    // Fill in form
    await user.selectOptions(screen.getByLabelText(/state/i), 'CA')
    await user.type(screen.getByLabelText(/license number/i), 'A123456')
    await user.selectOptions(screen.getByLabelText(/license type/i), 'MD')
    await user.type(screen.getByLabelText(/issue date/i), '2020-01-15')
    await user.type(screen.getByLabelText(/expiration date/i), '2026-01-15')
    await user.selectOptions(screen.getByLabelText(/status/i), 'active')
    await user.type(screen.getByLabelText(/renewal cycle/i), '24')
    await user.type(screen.getByLabelText(/specialty/i), 'Internal Medicine')

    const submitButton = screen.getByRole('button', { name: /add|create|submit/i })
    await user.click(submitButton)

    await waitFor(
      () => {
        expect(handleSubmit).toHaveBeenCalledWith(
          expect.objectContaining({
            state: 'CA',
            license_number: 'A123456',
            license_type: 'MD',
            issue_date: '2020-01-15',
            expiration_date: '2026-01-15',
            status: 'active',
            renewal_cycle_months: 24,
            metadata: expect.objectContaining({
              specialty: 'Internal Medicine',
            }),
          })
        )
      },
      { timeout: 3000 }
    )
  })

  it('validates expiration date is after issue date', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn()

    renderWithClient(<LicenseForm onSubmit={handleSubmit} />)

    await user.selectOptions(screen.getByLabelText(/state/i), 'CA')
    await user.type(screen.getByLabelText(/license number/i), 'A123456')
    await user.selectOptions(screen.getByLabelText(/license type/i), 'MD')
    await user.type(screen.getByLabelText(/issue date/i), '2026-01-15')
    await user.type(screen.getByLabelText(/expiration date/i), '2020-01-15')
    await user.selectOptions(screen.getByLabelText(/status/i), 'active')
    await user.type(screen.getByLabelText(/renewal cycle/i), '24')

    const submitButton = screen.getByRole('button', { name: /add|create|submit/i })
    await user.click(submitButton)

    await waitFor(
      () => {
        expect(handleSubmit).not.toHaveBeenCalled()
        expect(screen.getByText(/expiration date must be after issue date/i)).toBeInTheDocument()
      },
      { timeout: 3000 }
    )
  })

  it('validates license number format', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn()

    renderWithClient(<LicenseForm onSubmit={handleSubmit} />)

    await user.selectOptions(screen.getByLabelText(/state/i), 'CA')
    await user.type(screen.getByLabelText(/license number/i), '123') // Too short
    await user.selectOptions(screen.getByLabelText(/license type/i), 'MD')
    await user.type(screen.getByLabelText(/issue date/i), '2020-01-15')
    await user.type(screen.getByLabelText(/expiration date/i), '2026-01-15')
    await user.selectOptions(screen.getByLabelText(/status/i), 'active')
    await user.type(screen.getByLabelText(/renewal cycle/i), '24')

    const submitButton = screen.getByRole('button', { name: /add|create|submit/i })
    await user.click(submitButton)

    await waitFor(
      () => {
        expect(handleSubmit).not.toHaveBeenCalled()
        expect(screen.getByText(/license number must be at least/i)).toBeInTheDocument()
      },
      { timeout: 3000 }
    )
  })

  it('shows loading state during submission', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn(() => new Promise((resolve) => setTimeout(resolve, 100)))

    renderWithClient(<LicenseForm onSubmit={handleSubmit} />)

    // Fill form
    await user.selectOptions(screen.getByLabelText(/state/i), 'CA')
    await user.type(screen.getByLabelText(/license number/i), 'A123456')
    await user.selectOptions(screen.getByLabelText(/license type/i), 'MD')
    await user.type(screen.getByLabelText(/issue date/i), '2020-01-15')
    await user.type(screen.getByLabelText(/expiration date/i), '2026-01-15')
    await user.selectOptions(screen.getByLabelText(/status/i), 'active')
    await user.type(screen.getByLabelText(/renewal cycle/i), '24')

    const submitButton = screen.getByRole('button', { name: /add|create|submit/i })
    await user.click(submitButton)

    await waitFor(
      () => {
        expect(screen.getByText(/submitting|loading/i)).toBeInTheDocument()
        expect(submitButton).toBeDisabled()
      },
      { timeout: 3000 }
    )
  })

  it('calls onCancel when cancel button is clicked', async () => {
    const user = userEvent.setup()
    const handleCancel = vi.fn()

    renderWithClient(<LicenseForm onSubmit={vi.fn()} onCancel={handleCancel} />)

    const cancelButton = screen.getByRole('button', { name: /cancel/i })
    await user.click(cancelButton)

    expect(handleCancel).toHaveBeenCalled()
  })

  it('displays error message when provided', () => {
    renderWithClient(<LicenseForm onSubmit={vi.fn()} error="Something went wrong" />)

    expect(screen.getByText('Something went wrong')).toBeInTheDocument()
  })

  it('is accessible with proper labels', () => {
    renderWithClient(<LicenseForm onSubmit={vi.fn()} />)

    expect(screen.getByLabelText(/state/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/license number/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/license type/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/issue date/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/expiration date/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/renewal cycle/i)).toBeInTheDocument()
  })
})

