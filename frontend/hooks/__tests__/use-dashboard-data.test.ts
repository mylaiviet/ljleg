/**
 * Dashboard Data Hooks - TDD Test Suite
 *
 * Tests for fetching and processing real data from backend API
 * for Admin and Provider dashboards with filtering and aggregation
 *
 * @session 20251112-DASHBOARD-REAL-DATA
 * @tdd RED-GREEN-REFACTOR
 * @governance CSV-tracked
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'

/**
 * TEST SUITE 1: Admin Dashboard Data Queries
 */
describe('useAdminDashboardData', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('Provider Portfolio Summary', () => {
    it('should fetch total provider count', async () => {
      // RED: Test expects hook to return provider stats
      const { result } = renderHook(() => useAdminDashboardData())

      expect(result.current.loading).toBe(true)

      // Wait for data load
      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.portfolioSummary).toBeDefined()
      expect(result.current.portfolioSummary.totalProviders).toBeGreaterThan(0)
      expect(typeof result.current.portfolioSummary.totalProviders).toBe('number')
    })

    it('should calculate active license count', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.portfolioSummary.activeLicenses).toBeDefined()
      expect(result.current.portfolioSummary.activeLicenses).toBeGreaterThanOrEqual(0)
    })

    it('should identify licenses expiring in 60 days', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      const expiringCount = result.current.portfolioSummary.licensesExpiringIn60Days
      expect(expiringCount).toBeDefined()
      expect(typeof expiringCount).toBe('number')
      expect(expiringCount).toBeGreaterThanOrEqual(0)
    })

    it('should count documents pending review', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.portfolioSummary.documentsPendingReview).toBeDefined()
      expect(result.current.portfolioSummary.documentsPendingReview).toBeGreaterThanOrEqual(0)
    })

    it('should count compliance alerts', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.portfolioSummary.complianceAlerts).toBeDefined()
      expect(result.current.portfolioSummary.complianceAlerts).toBeGreaterThanOrEqual(0)
    })
  })

  describe('Provider List with Filters', () => {
    it('should fetch all providers with key metrics', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(Array.isArray(result.current.providers)).toBe(true)
      expect(result.current.providers.length).toBeGreaterThan(0)

      // Check provider object structure
      const provider = result.current.providers[0]
      expect(provider).toHaveProperty('id')
      expect(provider).toHaveProperty('name')
      expect(provider).toHaveProperty('specialty')
      expect(provider).toHaveProperty('complianceScore')
      expect(provider).toHaveProperty('activeLicenses')
      expect(provider).toHaveProperty('totalCMECredits')
      expect(provider).toHaveProperty('statesLicensed')
    })

    it('should filter providers by compliance status', async () => {
      const { result } = renderHook(() =>
        useAdminDashboardData({
          complianceStatusFilter: 'critical' // < 70%
        })
      )

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      // All filtered providers should have low compliance scores
      result.current.providers.forEach(provider => {
        expect(provider.complianceScore).toBeLessThan(70)
      })
    })

    it('should filter providers by state', async () => {
      const { result } = renderHook(() =>
        useAdminDashboardData({
          stateFilter: ['CA', 'TX']
        })
      )

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      // All providers should have licenses in selected states
      result.current.providers.forEach(provider => {
        const hasStateMatch = provider.statesLicensed.some(s => ['CA', 'TX'].includes(s))
        expect(hasStateMatch).toBe(true)
      })
    })

    it('should sort providers by compliance score', async () => {
      const { result } = renderHook(() =>
        useAdminDashboardData({
          sortBy: 'complianceScore',
          sortOrder: 'desc'
        })
      )

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      // Verify descending order
      for (let i = 0; i < result.current.providers.length - 1; i++) {
        expect(result.current.providers[i].complianceScore).toBeGreaterThanOrEqual(
          result.current.providers[i + 1].complianceScore
        )
      }
    })
  })

  describe('License Distribution', () => {
    it('should aggregate licenses by state', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.licensesByState).toBeDefined()
      expect(typeof result.current.licensesByState).toBe('object')

      // Each state should have count and status breakdown
      Object.entries(result.current.licensesByState).forEach(([state, data]: any) => {
        expect(data.total).toBeGreaterThan(0)
        expect(data.active).toBeGreaterThanOrEqual(0)
        expect(data.expiringSoon).toBeGreaterThanOrEqual(0)
        expect(data.expired).toBeGreaterThanOrEqual(0)
      })
    })

    it('should identify top states by license count', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.topStatesByLicenses).toBeDefined()
      expect(Array.isArray(result.current.topStatesByLicenses)).toBe(true)
      expect(result.current.topStatesByLicenses.length).toBeGreaterThan(0)

      const first = result.current.topStatesByLicenses[0]
      expect(first).toHaveProperty('state')
      expect(first).toHaveProperty('count')
      expect(typeof first.count).toBe('number')
    })
  })

  describe('CME Compliance Metrics', () => {
    it('should calculate CME deficit for providers', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.cmeCompliance).toBeDefined()
      expect(result.current.cmeCompliance.deficitCount).toBeGreaterThanOrEqual(0)
      expect(result.current.cmeCompliance.completeCount).toBeGreaterThanOrEqual(0)
    })

    it('should identify CME requirements by state', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.cmeByState).toBeDefined()
      expect(typeof result.current.cmeByState).toBe('object')
    })
  })

  describe('Error Handling', () => {
    it('should handle API errors gracefully', async () => {
      vi.mock('../api', () => ({
        fetchAdminDashboardData: vi.fn().mockRejectedValue(new Error('API Error'))
      }))

      const { result } = renderHook(() => useAdminDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.error).toBeDefined()
      expect(result.current.error?.message).toContain('API Error')
    })

    it('should provide fallback empty state', async () => {
      const { result } = renderHook(() => useAdminDashboardData())

      // Before loading completes
      expect(result.current.providers).toEqual([])
      expect(result.current.portfolioSummary).toBeDefined()
    })
  })
})

/**
 * TEST SUITE 2: Provider Dashboard Data Queries
 */
describe('useProviderDashboardData', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('Provider Credential Status', () => {
    it('should fetch current user license information', async () => {
      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.licenses).toBeDefined()
      expect(Array.isArray(result.current.licenses)).toBe(true)

      result.current.licenses.forEach(license => {
        expect(license).toHaveProperty('id')
        expect(license).toHaveProperty('state')
        expect(license).toHaveProperty('licenseNumber')
        expect(license).toHaveProperty('licenseType')
        expect(license).toHaveProperty('expirationDate')
        expect(license).toHaveProperty('status')
      })
    })

    it('should calculate days until license expiration', async () => {
      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      result.current.licenses.forEach(license => {
        const daysUntilExpiration = result.current.getDaysUntilExpiration(license)
        expect(typeof daysUntilExpiration).toBe('number')
      })
    })

    it('should identify urgency level for each license', async () => {
      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      result.current.licenses.forEach(license => {
        const urgency = result.current.getUrgencyLevel(license)
        expect(['critical', 'warning', 'good']).toContain(urgency)
      })
    })
  })

  describe('CME Progress by State', () => {
    it('should fetch CME activities for current user', async () => {
      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.cmeActivities).toBeDefined()
      expect(Array.isArray(result.current.cmeActivities)).toBe(true)

      result.current.cmeActivities.forEach(activity => {
        expect(activity).toHaveProperty('title')
        expect(activity).toHaveProperty('credits')
        expect(activity).toHaveProperty('completionDate')
        expect(activity).toHaveProperty('state')
      })
    })

    it('should calculate CME progress by state', async () => {
      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.cmeProgressByState).toBeDefined()
      expect(typeof result.current.cmeProgressByState).toBe('object')

      Object.entries(result.current.cmeProgressByState).forEach(([state, progress]: any) => {
        expect(progress).toHaveProperty('required')
        expect(progress).toHaveProperty('earned')
        expect(progress).toHaveProperty('percentage')
        expect(progress.percentage).toBeGreaterThanOrEqual(0)
        expect(progress.percentage).toBeLessThanOrEqual(100)
      })
    })

    it('should identify CME compliance gaps', async () => {
      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.cmeDeficits).toBeDefined()
      expect(Array.isArray(result.current.cmeDeficits)).toBe(true)

      result.current.cmeDeficits.forEach(deficit => {
        expect(deficit).toHaveProperty('state')
        expect(deficit).toHaveProperty('hoursNeeded')
        expect(deficit.hoursNeeded).toBeGreaterThan(0)
      })
    })
  })

  describe('Document Status', () => {
    it('should fetch user documents with status', async () => {
      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.documents).toBeDefined()
      expect(Array.isArray(result.current.documents)).toBe(true)

      result.current.documents.forEach(doc => {
        expect(doc).toHaveProperty('id')
        expect(doc).toHaveProperty('documentType')
        expect(doc).toHaveProperty('documentStatus')
        expect(doc).toHaveProperty('uploadedAt')
      })
    })

    it('should count documents by status', async () => {
      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.documentStatusSummary).toBeDefined()
      expect(result.current.documentStatusSummary.pendingReview).toBeGreaterThanOrEqual(0)
      expect(result.current.documentStatusSummary.approved).toBeGreaterThanOrEqual(0)
      expect(result.current.documentStatusSummary.rejected).toBeGreaterThanOrEqual(0)
    })
  })

  describe('Upcoming Deadlines', () => {
    it('should calculate upcoming license expiration deadlines', async () => {
      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.upcomingDeadlines).toBeDefined()
      expect(Array.isArray(result.current.upcomingDeadlines)).toBe(true)

      // Should be sorted by urgency
      if (result.current.upcomingDeadlines.length > 1) {
        expect(result.current.upcomingDeadlines[0].daysUntilDue)
          .toBeLessThanOrEqual(result.current.upcomingDeadlines[1].daysUntilDue)
      }
    })
  })

  describe('Error Handling', () => {
    it('should handle API errors gracefully', async () => {
      vi.mock('../api', () => ({
        fetchProviderDashboardData: vi.fn().mockRejectedValue(new Error('API Error'))
      }))

      const { result } = renderHook(() => useProviderDashboardData())

      await waitFor(() => {
        expect(result.current.loading).toBe(false)
      })

      expect(result.current.error).toBeDefined()
    })
  })
})

/**
 * TEST SUITE 3: Shared Dashboard Utilities
 */
describe('Dashboard Utility Functions', () => {
  describe('Date Calculations', () => {
    it('should calculate days until date', () => {
      const today = new Date()
      const futureDate = new Date(today.getTime() + 30 * 24 * 60 * 60 * 1000)

      const days = calculateDaysUntil(futureDate)
      expect(days).toBeCloseTo(30, 0)
    })

    it('should handle past dates', () => {
      const today = new Date()
      const pastDate = new Date(today.getTime() - 10 * 24 * 60 * 60 * 1000)

      const days = calculateDaysUntil(pastDate)
      expect(days).toBeLessThan(0)
    })
  })

  describe('Urgency Calculations', () => {
    it('should classify critical urgency (< 30 days)', () => {
      const urgency = getUrgencyLevel(15)
      expect(urgency).toBe('critical')
    })

    it('should classify warning urgency (30-90 days)', () => {
      const urgency = getUrgencyLevel(60)
      expect(urgency).toBe('warning')
    })

    it('should classify good urgency (> 90 days)', () => {
      const urgency = getUrgencyLevel(120)
      expect(urgency).toBe('good')
    })
  })

  describe('Percentage Calculations', () => {
    it('should calculate CME progress percentage', () => {
      const percentage = calculatePercentage(25, 50)
      expect(percentage).toBe(50)
    })

    it('should handle zero required', () => {
      const percentage = calculatePercentage(0, 0)
      expect(percentage).toBe(0)
    })
  })
})
