/**
 * Document Upload Hook Authentication Tests (TDD - RED Phase).
 *
 * Tests that useDocumentUpload hook sends httpOnly cookies with fetch requests.
 *
 * Author: Claude Code (Frontend)
 * Session: 20251112-084233
 * Task: UPLOAD-AUTH-001 (TDD - RED Phase)
 * HIPAA Compliance: 45 CFR 164.312(e)(1) - Secure token transmission
 */

import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useDocumentUpload } from '../use-document-upload'
import React from 'react'

// Mock fetch globally
global.fetch = jest.fn()

describe('useDocumentUpload - httpOnly Cookie Authentication', () => {
  let queryClient: QueryClient

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
        mutations: { retry: false },
      },
    })
    jest.clearAllMocks()
  })

  const wrapper = ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  )

  it('TEST 1 (RED): should include credentials: "include" in fetch request', async () => {
    // Arrange
    const mockFile = new File(['test'], 'test.pdf', { type: 'application/pdf' })

    ;(global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        document_type: 'license',
        state: 'CA',
        license_number: '123456',
        license_type: 'MD',
        issue_date: '2020-01-01',
        expiration_date: '2025-01-01',
        status: 'active',
      }),
    })

    // Act
    const { result } = renderHook(() => useDocumentUpload(), { wrapper })

    await result.current.uploadAsync({
      file: mockFile,
      documentType: 'license',
    })

    // Assert - Check that fetch was called with credentials: 'include'
    expect(global.fetch).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        method: 'POST',
        credentials: 'include', // This should be present for httpOnly cookies
      })
    )
  })

  it('TEST 2 (RED): should NOT include Authorization header', async () => {
    // Arrange
    const mockFile = new File(['test'], 'test.pdf', { type: 'application/pdf' })

    ;(global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        document_type: 'license',
        state: 'CA',
        license_number: '123456',
      }),
    })

    // Act
    const { result } = renderHook(() => useDocumentUpload(), { wrapper })

    await result.current.uploadAsync({
      file: mockFile,
      documentType: 'license',
    })

    // Assert - Authorization header should NOT be present (cookies used instead)
    const fetchCall = (global.fetch as jest.Mock).mock.calls[0]
    const fetchOptions = fetchCall[1]
    const headers = fetchOptions?.headers || {}

    expect(headers['Authorization']).toBeUndefined()
  })

  it('TEST 3 (RED): should handle 401 response gracefully', async () => {
    // Arrange
    const mockFile = new File(['test'], 'test.pdf', { type: 'application/pdf' })

    ;(global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: false,
      status: 401,
      statusText: 'Unauthorized',
      json: async () => ({ detail: 'Not authenticated' }),
    })

    // Act
    const { result } = renderHook(() => useDocumentUpload(), { wrapper })

    let error: Error | null = null
    try {
      await result.current.uploadAsync({
        file: mockFile,
        documentType: 'license',
      })
    } catch (e) {
      error = e as Error
    }

    // Assert
    expect(error).toBeTruthy()
    expect(error?.message).toContain('authenticated')
  })
})
