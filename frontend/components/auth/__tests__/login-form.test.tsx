import { describe, it, expect, vi, beforeEach } from 'vitest'
import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { LoginForm } from '../login-form'
import { useAuth } from '@/hooks/use-auth'

// Mock the useAuth hook
vi.mock('@/hooks/use-auth', () => ({
  useAuth: vi.fn(),
}))

// Mock next/navigation
const mockGet = vi.fn(() => null)
const mockUseSearchParams = vi.fn(() => ({
  get: mockGet,
}))

vi.mock('next/navigation', () => ({
  useSearchParams: () => mockUseSearchParams(),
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

describe('LoginForm', () => {
  const mockLogin = vi.fn()
  const mockUseAuth = useAuth as ReturnType<typeof vi.fn>

  beforeEach(() => {
    vi.clearAllMocks()
    mockGet.mockReturnValue(null)
    mockUseAuth.mockReturnValue({
      login: mockLogin,
      isLoggingIn: false,
      loginError: null,
    })
  })

  it('renders login form with email and password fields', () => {
    render(<LoginForm />, { wrapper: createWrapper() })

    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument()
  })

  it('submits form with email and password', async () => {
    const user = userEvent.setup()
    render(<LoginForm />, { wrapper: createWrapper() })

    const emailInput = screen.getByLabelText(/email/i)
    const passwordInput = screen.getByLabelText(/password/i)
    const submitButton = screen.getByRole('button', { name: /login/i })

    await user.type(emailInput, 'test@example.com')
    await user.type(passwordInput, 'password123')
    await user.click(submitButton)

    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith({
        email: 'test@example.com',
        password: 'password123',
      })
    })
  })

  it('shows loading state when logging in', () => {
    mockUseAuth.mockReturnValue({
      login: mockLogin,
      isLoggingIn: true,
      loginError: null,
    })

    render(<LoginForm />, { wrapper: createWrapper() })

    expect(screen.getByRole('button', { name: /logging in/i })).toBeDisabled()
    expect(screen.getByLabelText(/email/i)).toBeDisabled()
    expect(screen.getByLabelText(/password/i)).toBeDisabled()
  })

  it('displays error message when login fails', () => {
    const error = new Error('Invalid credentials')
    mockUseAuth.mockReturnValue({
      login: mockLogin,
      isLoggingIn: false,
      loginError: error,
    })

    render(<LoginForm />, { wrapper: createWrapper() })

    expect(screen.getByText(/invalid credentials/i)).toBeInTheDocument()
  })

  it('displays success message when registered param is present', () => {
    mockGet.mockImplementation((key: string) => key === 'registered' ? 'true' : null)

    render(<LoginForm />, { wrapper: createWrapper() })

    expect(screen.getByText(/registration successful/i)).toBeInTheDocument()
    
    // Reset mock
    mockGet.mockReturnValue(null)
  })

  it('requires email and password fields', () => {
    render(<LoginForm />, { wrapper: createWrapper() })

    const emailInput = screen.getByLabelText(/email/i)
    const passwordInput = screen.getByLabelText(/password/i)

    expect(emailInput).toBeRequired()
    expect(passwordInput).toBeRequired()
  })
})

