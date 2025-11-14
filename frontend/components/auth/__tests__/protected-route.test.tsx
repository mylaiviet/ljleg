import { describe, it, expect, vi, beforeEach } from 'vitest'
import React from 'react'
import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { ProtectedRoute } from '../protected-route'
import { useAuth } from '@/hooks/use-auth'
import type { UserDetailResponse } from '@/lib/types'

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: vi.fn(),
}))

// Mock the useAuth hook
vi.mock('@/hooks/use-auth', () => ({
  useAuth: vi.fn(),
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

describe('ProtectedRoute', () => {
  const mockPush = vi.fn()
  const mockUseAuth = useAuth as ReturnType<typeof vi.fn>

  beforeEach(() => {
    vi.clearAllMocks()
    ;(useRouter as ReturnType<typeof vi.fn>).mockReturnValue({
      push: mockPush,
    })
  })

  it('renders children when user is authenticated', () => {
    const mockUser: UserDetailResponse = {
      id: '1',
      email: 'test@example.com',
      first_name: 'John',
      last_name: 'Doe',
      npi: '1234567890',
      role: 'provider',
      is_active: true,
      is_verified: false,
      created_at: '2025-01-01T00:00:00Z',
      updated_at: '2025-01-01T00:00:00Z',
      last_login: null,
      metadata: null,
    }

    mockUseAuth.mockReturnValue({
      user: mockUser,
      isLoading: false,
    })

    render(
      <ProtectedRoute>
        <div>Protected Content</div>
      </ProtectedRoute>,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('Protected Content')).toBeInTheDocument()
    expect(mockPush).not.toHaveBeenCalled()
  })

  it('shows loading spinner when checking authentication', () => {
    mockUseAuth.mockReturnValue({
      user: null,
      isLoading: true,
    })

    render(
      <ProtectedRoute>
        <div>Protected Content</div>
      </ProtectedRoute>,
      { wrapper: createWrapper() }
    )

    expect(screen.queryByText('Protected Content')).not.toBeInTheDocument()
    expect(mockPush).not.toHaveBeenCalled()
  })

  it('redirects to login when user is not authenticated', () => {
    mockUseAuth.mockReturnValue({
      user: null,
      isLoading: false,
    })

    render(
      <ProtectedRoute>
        <div>Protected Content</div>
      </ProtectedRoute>,
      { wrapper: createWrapper() }
    )

    expect(screen.queryByText('Protected Content')).not.toBeInTheDocument()
    expect(mockPush).toHaveBeenCalledWith('/login')
  })

  it('does not redirect while loading', () => {
    mockUseAuth.mockReturnValue({
      user: null,
      isLoading: true,
    })

    render(
      <ProtectedRoute>
        <div>Protected Content</div>
      </ProtectedRoute>,
      { wrapper: createWrapper() }
    )

    expect(mockPush).not.toHaveBeenCalled()
  })
})

