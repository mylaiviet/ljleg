import { describe, it, expect, vi, beforeEach } from 'vitest'
import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RegisterForm } from '../register-form'
import { useAuth } from '@/hooks/use-auth'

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

describe('RegisterForm', () => {
  const mockRegister = vi.fn()
  const mockUseAuth = useAuth as ReturnType<typeof vi.fn>

  beforeEach(() => {
    vi.clearAllMocks()
    mockUseAuth.mockReturnValue({
      register: mockRegister,
      isRegistering: false,
      registerError: null,
    })
  })

  it('renders registration form with all required fields', () => {
    render(<RegisterForm />, { wrapper: createWrapper() })

    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/^password$/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/confirm password/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/npi/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/first name/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/last name/i)).toBeInTheDocument()
  })

  it('submits form with all required data', async () => {
    const user = userEvent.setup()
    render(<RegisterForm />, { wrapper: createWrapper() })

    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.type(screen.getByLabelText(/^password$/i), 'Password123')
    await user.type(screen.getByLabelText(/confirm password/i), 'Password123')
    await user.type(screen.getByLabelText(/npi/i), '1234567890')
    await user.type(screen.getByLabelText(/first name/i), 'John')
    await user.type(screen.getByLabelText(/last name/i), 'Doe')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(
      () => {
        expect(mockRegister).toHaveBeenCalledWith({
          email: 'test@example.com',
          password: 'Password123',
          npi: '1234567890',
          first_name: 'John',
          last_name: 'Doe',
          role: 'provider',
        })
      },
      { timeout: 3000 }
    )
  })

  it('validates NPI must be exactly 10 digits', async () => {
    const user = userEvent.setup()
    render(<RegisterForm />, { wrapper: createWrapper() })

    await user.type(screen.getByLabelText(/npi/i), '12345')
    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.type(screen.getByLabelText(/password/i), 'Password123')
    await user.type(screen.getByLabelText(/confirm password/i), 'Password123')
    await user.type(screen.getByLabelText(/first name/i), 'John')
    await user.type(screen.getByLabelText(/last name/i), 'Doe')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(
      () => {
        expect(screen.getByText(/npi must be exactly 10 digits/i)).toBeInTheDocument()
        expect(mockRegister).not.toHaveBeenCalled()
      },
      { timeout: 3000 }
    )
  })

  it('validates password strength', async () => {
    const user = userEvent.setup()
    render(<RegisterForm />, { wrapper: createWrapper() })

    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.type(screen.getByLabelText(/^password$/i), 'weak')
    await user.type(screen.getByLabelText(/confirm password/i), 'weak')
    await user.type(screen.getByLabelText(/npi/i), '1234567890')
    await user.type(screen.getByLabelText(/first name/i), 'John')
    await user.type(screen.getByLabelText(/last name/i), 'Doe')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(
      () => {
        expect(screen.getByText(/password must be at least 8 characters/i)).toBeInTheDocument()
        expect(mockRegister).not.toHaveBeenCalled()
      },
      { timeout: 3000 }
    )
  })

  it('validates passwords match', async () => {
    const user = userEvent.setup()
    render(<RegisterForm />, { wrapper: createWrapper() })

    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.type(screen.getByLabelText(/^password$/i), 'Password123')
    await user.type(screen.getByLabelText(/confirm password/i), 'Password456')
    await user.type(screen.getByLabelText(/npi/i), '1234567890')
    await user.type(screen.getByLabelText(/first name/i), 'John')
    await user.type(screen.getByLabelText(/last name/i), 'Doe')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(
      () => {
        expect(screen.getByText(/passwords do not match/i)).toBeInTheDocument()
        expect(mockRegister).not.toHaveBeenCalled()
      },
      { timeout: 3000 }
    )
  })

  it('only allows digits in NPI field', async () => {
    const user = userEvent.setup()
    render(<RegisterForm />, { wrapper: createWrapper() })

    const npiInput = screen.getByLabelText(/npi/i)
    await user.type(npiInput, 'abc123def456')

    expect(npiInput).toHaveValue('123456')
  })

  it('shows loading state when registering', () => {
    mockUseAuth.mockReturnValue({
      register: mockRegister,
      isRegistering: true,
      registerError: null,
    })

    render(<RegisterForm />, { wrapper: createWrapper() })

    expect(screen.getByRole('button', { name: /creating account/i })).toBeDisabled()
  })

  it('displays error message when registration fails', () => {
    const error = new Error('Email already registered')
    mockUseAuth.mockReturnValue({
      register: mockRegister,
      isRegistering: false,
      registerError: error,
    })

    render(<RegisterForm />, { wrapper: createWrapper() })

    expect(screen.getByText(/email already registered/i)).toBeInTheDocument()
  })

  it('requires all fields', () => {
    render(<RegisterForm />, { wrapper: createWrapper() })

    expect(screen.getByLabelText(/email/i)).toBeRequired()
    expect(screen.getByLabelText(/^password$/i)).toBeRequired()
    expect(screen.getByLabelText(/confirm password/i)).toBeRequired()
    expect(screen.getByLabelText(/npi/i)).toBeRequired()
    expect(screen.getByLabelText(/first name/i)).toBeRequired()
    expect(screen.getByLabelText(/last name/i)).toBeRequired()
  })
})

