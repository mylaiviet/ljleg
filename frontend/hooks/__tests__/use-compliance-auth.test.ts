/**
 * Compliance Hook Authentication Tests (TDD - RED Phase).
 *
 * Tests that useComplianceStatus, downloadActivitiesCSV, and related functions
 * use httpOnly cookies (credentials: 'include') instead of Bearer tokens.
 *
 * Author: Claude Code (Frontend)
 * Session: 20251112-120000
 * Task: UPLOAD-AUTH-002 (TDD - RED Phase - Compliance)
 * HIPAA Compliance: 45 CFR 164.312(e)(1) - Secure token transmission via cookies
 */

import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useComplianceStatus, downloadActivitiesCSV } from '../use-compliance'
import React from 'react'

// Mock fetch globally
global.fetch = jest.fn()

describe('useComplianceStatus & downloadActivitiesCSV - httpOnly Cookie Authentication', () => {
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

  describe('useComplianceStatus', () => {
    it('TEST 1 (RED): should include credentials: "include" in fetch request', async () => {
      // Arrange
      ;(global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'compliant',
          compliant_count: 1,
          at_risk_count: 0,
          non_compliant_count: 0,
        }),
      })

      // Act
      const { result } = renderHook(() => useComplianceStatus(), { wrapper })

      // Wait for query to resolve
      await waitFor(() => {
        expect(result.current.isLoading).toBe(false)
      })

      // Assert - Check that fetch was called with credentials: 'include'
      expect(global.fetch).toHaveBeenCalledWith(
        expect.any(String),
        expect.objectContaining({
          credentials: 'include', // This should be present for httpOnly cookies
        })
      )
    })

    it('TEST 2 (RED): should NOT include Authorization header with Bearer token', async () => {
      // Arrange
      ;(global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          status: 'compliant',
        }),
      })

      // Act
      const { result } = renderHook(() => useComplianceStatus(), { wrapper })

      // Wait for query to resolve
      await waitFor(() => {
        expect(result.current.isLoading).toBe(false)
      })

      // Assert - Authorization header should NOT be present (cookies used instead)
      const fetchCall = (global.fetch as jest.Mock).mock.calls[0]
      const fetchOptions = fetchCall[1]
      const headers = fetchOptions?.headers || {}

      expect(headers['Authorization']).toBeUndefined()
    })
  })

  describe('downloadActivitiesCSV', () => {
    it('TEST 3 (RED): should include credentials: "include" in CSV download fetch', async () => {
      // Arrange
      ;(global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        headers: new Map([['Content-Disposition', 'attachment; filename="activities.csv"']]),
        blob: async () => new Blob(['activity,date'], { type: 'text/csv' }),
      })

      // Mock window.URL
      global.URL.createObjectURL = jest.fn(() => 'blob:mock-url')
      global.URL.revokeObjectURL = jest.fn()

      // Mock document methods
      const mockElement = { click: jest.fn(), href: '', download: '' }
      jest.spyOn(document, 'createElement').mockReturnValueOnce(mockElement as any)
      jest.spyOn(document, 'appendChild').mockImplementationOnce(() => mockElement as any)
      jest.spyOn(document, 'removeChild').mockImplementationOnce(() => mockElement as any)

      // Act
      await downloadActivitiesCSV()

      // Assert - Check that fetch was called with credentials: 'include'
      expect(global.fetch).toHaveBeenCalledWith(
        expect.any(String),
        expect.objectContaining({
          method: 'GET',
          credentials: 'include', // This should be present for httpOnly cookies
        })
      )
    })

    it('TEST 4 (RED): should throw error with helpful message on 401', async () => {
      // Arrange
      ;(global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: false,
        status: 401,
        statusText: 'Unauthorized',
      })

      // Act & Assert
      await expect(downloadActivitiesCSV()).rejects.toThrow('Not authenticated')
    })

    it('TEST 5 (RED): should throw error with helpful message on 404', async () => {
      // Arrange
      ;(global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: false,
        status: 404,
        statusText: 'Not Found',
      })

      // Act & Assert
      await expect(downloadActivitiesCSV()).rejects.toThrow('CSV export endpoint not available')
    })
  })
})
