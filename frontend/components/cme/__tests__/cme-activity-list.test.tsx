import { describe, it, expect, vi } from 'vitest'
import React from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { CMEActivityList } from '../cme-activity-list'
import type { CMEActivity } from '@/lib/types'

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

const mockActivities: CMEActivity[] = [
  {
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
  },
  {
    id: '2',
    user_id: 'user-123',
    title: 'Ethics in Medicine',
    provider: 'Medical Ethics Board',
    activity_type: 'Workshop',
    category: 'Ethics',
    credits: 4,
    completion_date: '2024-02-20',
    state: null,
    certificate_url: null,
    notes: null,
    metadata: null,
    created_at: '2024-02-20T00:00:00Z',
    updated_at: '2024-02-20T00:00:00Z',
  },
  {
    id: '3',
    user_id: 'user-123',
    title: 'Pain Management',
    provider: 'Pain Management Institute',
    activity_type: 'Conference',
    category: 'Pain Management',
    credits: 6,
    completion_date: '2024-03-10',
    state: 'CA',
    certificate_url: 'https://example.com/cert.pdf',
    notes: 'Pain management certification',
    metadata: null,
    created_at: '2024-03-10T00:00:00Z',
    updated_at: '2024-03-10T00:00:00Z',
  },
]

describe('CMEActivityList', () => {
  it('renders CME activity list with data', () => {
    renderWithClient(<CMEActivityList activities={mockActivities} />)

    expect(screen.getByText('Advanced Cardiology')).toBeInTheDocument()
    expect(screen.getByText('Ethics in Medicine')).toBeInTheDocument()
    expect(screen.getByText('Pain Management')).toBeInTheDocument()
  })

  it('displays all activity columns correctly', () => {
    renderWithClient(<CMEActivityList activities={mockActivities} />)

    expect(screen.getByText('Title')).toBeInTheDocument()
    expect(screen.getByText('Provider')).toBeInTheDocument()
    expect(screen.getByText('Completion Date')).toBeInTheDocument()
    expect(screen.getByText('Credits')).toBeInTheDocument()
    expect(screen.getByText('Category')).toBeInTheDocument()
    expect(screen.getByText('Actions')).toBeInTheDocument()
  })

  it('shows empty state when no activities', () => {
    renderWithClient(<CMEActivityList activities={[]} />)

    expect(screen.getByText(/no activities found/i)).toBeInTheDocument()
  })

  it('displays credits correctly', () => {
    renderWithClient(<CMEActivityList activities={mockActivities} />)

    expect(screen.getByText('8')).toBeInTheDocument()
    expect(screen.getByText('4')).toBeInTheDocument()
    expect(screen.getByText('6')).toBeInTheDocument()
  })

  it('displays category labels correctly', () => {
    renderWithClient(<CMEActivityList activities={mockActivities} />)

    expect(screen.getByText(/clinical/i)).toBeInTheDocument()
    expect(screen.getByText(/ethics/i)).toBeInTheDocument()
    expect(screen.getByText(/pain management/i)).toBeInTheDocument()
  })

  it('shows edit button for each activity', () => {
    renderWithClient(<CMEActivityList activities={mockActivities} />)

    const editButtons = screen.getAllByRole('button', { name: /edit/i })
    expect(editButtons).toHaveLength(mockActivities.length)
  })

  it('shows delete button for each activity', () => {
    renderWithClient(<CMEActivityList activities={mockActivities} />)

    const deleteButtons = screen.getAllByRole('button', { name: /delete/i })
    expect(deleteButtons).toHaveLength(mockActivities.length)
  })

  it('displays certificate link when available', () => {
    renderWithClient(<CMEActivityList activities={[mockActivities[2]]} />)

    const certificateLink = screen.getByRole('link', { name: /view certificate|certificate/i })
    expect(certificateLink).toHaveAttribute('href', 'https://example.com/cert.pdf')
  })

  it('formats dates correctly', () => {
    renderWithClient(<CMEActivityList activities={[mockActivities[0]]} />)

    // Should format dates in readable format
    expect(screen.getByText('Jan 15, 2024')).toBeInTheDocument()
  })

  it('calls onEdit when edit button is clicked', async () => {
    const handleEdit = vi.fn()
    const user = userEvent.setup()

    renderWithClient(<CMEActivityList activities={mockActivities} onEdit={handleEdit} />)

    const editButton = screen.getAllByRole('button', { name: /edit/i })[0]
    await user.click(editButton)

    expect(handleEdit).toHaveBeenCalledWith(mockActivities[0])
  })

  it('calls onDelete when delete button is clicked', async () => {
    const handleDelete = vi.fn()
    const user = userEvent.setup()

    renderWithClient(<CMEActivityList activities={mockActivities} onDelete={handleDelete} />)

    const deleteButton = screen.getAllByRole('button', { name: /delete/i })[0]
    await user.click(deleteButton)

    expect(handleDelete).toHaveBeenCalledWith(mockActivities[0])
  })

  it('calculates and displays total credits', () => {
    renderWithClient(<CMEActivityList activities={mockActivities} />)

    // Total should be 8 + 4 + 6 = 18
    expect(screen.getByText(/total.*18|18.*credits/i)).toBeInTheDocument()
  })

  it('is accessible with proper ARIA labels', () => {
    renderWithClient(<CMEActivityList activities={mockActivities} />)

    const table = screen.getByRole('table')
    expect(table).toHaveAttribute('aria-label', expect.stringContaining('cme'))
  })

  it('supports keyboard navigation', async () => {
    const handleEdit = vi.fn()
    const user = userEvent.setup()

    renderWithClient(<CMEActivityList activities={mockActivities} onEdit={handleEdit} />)

    const editButton = screen.getAllByRole('button', { name: /edit/i })[0]
    editButton.focus()
    await user.keyboard('{Enter}')

    expect(handleEdit).toHaveBeenCalled()
  })
})

