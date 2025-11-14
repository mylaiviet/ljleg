import { describe, it, expect, vi } from 'vitest'
import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { CMEActivityForm } from '../cme-activity-form'
import type { CMEActivity, CreateCMEActivityRequest } from '@/lib/types'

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

const mockActivity: CMEActivity = {
  id: '1',
  user_id: 'user-123',
  title: 'Advanced Cardiology',
  provider: 'American Medical Association',
  activity_type: 'Online Course',
  category: 'Clinical',
  credits: 8,
  completion_date: '2024-01-15',
  state: null,
  certificate_url: null,
  notes: 'Advanced cardiology course',
  metadata: null,
  created_at: '2024-01-15T00:00:00Z',
  updated_at: '2024-01-15T00:00:00Z',
}

describe('CMEActivityForm', () => {
  it('renders form fields for creating a new activity', () => {
    renderWithClient(<CMEActivityForm onSubmit={vi.fn()} />)

    expect(screen.getByLabelText(/title/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/provider/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/completion date/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/credits/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/category/i)).toBeInTheDocument()
  })

  it('renders form with existing activity data for editing', () => {
    renderWithClient(<CMEActivityForm activity={mockActivity} onSubmit={vi.fn()} />)

    expect(screen.getByDisplayValue('Advanced Cardiology')).toBeInTheDocument()
    expect(screen.getByDisplayValue('American Medical Association')).toBeInTheDocument()
    expect(screen.getByDisplayValue('2024-01-15')).toBeInTheDocument()
    expect(screen.getByDisplayValue('8')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Online Course')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Clinical')).toBeInTheDocument()
  })

  it('shows submit button with correct text for create mode', () => {
    renderWithClient(<CMEActivityForm onSubmit={vi.fn()} />)

    expect(screen.getByRole('button', { name: /log activity|add|create/i })).toBeInTheDocument()
  })

  it('shows submit button with correct text for edit mode', () => {
    renderWithClient(<CMEActivityForm activity={mockActivity} onSubmit={vi.fn()} />)

    expect(screen.getByRole('button', { name: /update|save/i })).toBeInTheDocument()
  })

  it('validates required fields', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn()

    renderWithClient(<CMEActivityForm onSubmit={handleSubmit} />)

    const submitButton = screen.getByRole('button', { name: /log|add|create|submit/i })
    await user.click(submitButton)

    await waitFor(
      () => {
        expect(handleSubmit).not.toHaveBeenCalled()
        expect(screen.getByText(/title is required/i)).toBeInTheDocument()
      },
      { timeout: 3000 }
    )
  })

  it('submits form with correct data', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn()

    renderWithClient(<CMEActivityForm onSubmit={handleSubmit} />)

    // Fill in form
    await user.type(screen.getByLabelText(/title/i), 'Advanced Cardiology')
    await user.type(screen.getByLabelText(/provider/i), 'American Medical Association')
    await user.selectOptions(screen.getByLabelText(/activity type/i), 'Online Course')
    await user.selectOptions(screen.getByLabelText(/category/i), 'Clinical')
    await user.type(screen.getByLabelText(/credits/i), '8')
    await user.type(screen.getByLabelText(/completion date/i), '2024-01-15')

    const submitButton = screen.getByRole('button', { name: /log|add|create|submit/i })
    await user.click(submitButton)

    await waitFor(
      () => {
        expect(handleSubmit).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Advanced Cardiology',
            provider: 'American Medical Association',
            activity_type: 'Online Course',
            category: 'Clinical',
            credits: 8,
            completion_date: '2024-01-15',
          })
        )
      },
      { timeout: 3000 }
    )
  })

  it('validates credits is a positive number', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn()

    renderWithClient(<CMEActivityForm onSubmit={handleSubmit} />)

    await user.type(screen.getByLabelText(/title/i), 'Test Course')
    await user.type(screen.getByLabelText(/provider/i), 'Test Provider')
    await user.selectOptions(screen.getByLabelText(/activity type/i), 'Online Course')
    await user.selectOptions(screen.getByLabelText(/category/i), 'Clinical')
    await user.type(screen.getByLabelText(/completion date/i), '2024-01-15')
    await user.type(screen.getByLabelText(/credits/i), '-5')

    const submitButton = screen.getByRole('button', { name: /log|add|create|submit/i })
    await user.click(submitButton)

    await waitFor(
      () => {
        expect(handleSubmit).not.toHaveBeenCalled()
        expect(screen.getByText(/credits must be a valid number/i)).toBeInTheDocument()
      },
      { timeout: 3000 }
    )
  })

  it('validates credits is not zero', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn()

    renderWithClient(<CMEActivityForm onSubmit={handleSubmit} />)

    await user.type(screen.getByLabelText(/title/i), 'Test Course')
    await user.type(screen.getByLabelText(/provider/i), 'Test Provider')
    await user.selectOptions(screen.getByLabelText(/activity type/i), 'Online Course')
    await user.selectOptions(screen.getByLabelText(/category/i), 'Clinical')
    await user.type(screen.getByLabelText(/completion date/i), '2024-01-15')
    await user.type(screen.getByLabelText(/credits/i), '0')

    const submitButton = screen.getByRole('button', { name: /log|add|create|submit/i })
    await user.click(submitButton)

    await waitFor(
      () => {
        expect(handleSubmit).not.toHaveBeenCalled()
        expect(screen.getByText(/credits must be greater than 0/i)).toBeInTheDocument()
      },
      { timeout: 3000 }
    )
  })

  it('shows loading state during submission', async () => {
    const user = userEvent.setup()
    const handleSubmit = vi.fn(() => new Promise((resolve) => setTimeout(resolve, 100)))

    renderWithClient(<CMEActivityForm onSubmit={handleSubmit} />)

    // Fill form
    await user.type(screen.getByLabelText(/title/i), 'Test Course')
    await user.type(screen.getByLabelText(/provider/i), 'Test Provider')
    await user.selectOptions(screen.getByLabelText(/activity type/i), 'Online Course')
    await user.selectOptions(screen.getByLabelText(/category/i), 'Clinical')
    await user.type(screen.getByLabelText(/completion date/i), '2024-01-15')
    await user.type(screen.getByLabelText(/credits/i), '8')

    const submitButton = screen.getByRole('button', { name: /log|add|create|submit/i })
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

    renderWithClient(<CMEActivityForm onSubmit={vi.fn()} onCancel={handleCancel} />)

    const cancelButton = screen.getByRole('button', { name: /cancel/i })
    await user.click(cancelButton)

    expect(handleCancel).toHaveBeenCalled()
  })

  it('displays error message when provided', () => {
    renderWithClient(<CMEActivityForm onSubmit={vi.fn()} error="Something went wrong" />)

    expect(screen.getByText('Something went wrong')).toBeInTheDocument()
  })

  it('is accessible with proper labels', () => {
    renderWithClient(<CMEActivityForm onSubmit={vi.fn()} />)

    expect(screen.getByLabelText(/title/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/provider/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/completion date/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/credits/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/category/i)).toBeInTheDocument()
  })
})

