/**
 * Admin Dashboard Data Hook
 *
 * Fetches and aggregates real data from backend API for admin dashboard
 * with provider portfolio metrics, license distribution, CME compliance status
 *
 * @session 20251112-DASHBOARD-REAL-DATA
 * @governance CSV-tracked
 */

import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'

export interface PortfolioSummary {
  totalProviders: number
  activeLicenses: number
  licensesExpiringIn60Days: number
  documentsPendingReview: number
  complianceAlerts: number
}

export interface ProviderMetrics {
  id: string
  name: string
  email: string
  specialty: string
  complianceScore: number
  activeLicenses: number
  totalCMECredits: number
  statesLicensed: string[]
  licensesByStatus: {
    active: number
    expiringSoon: number
    expired: number
  }
  cmeDeficitCount: number
  lastLogin: string | null
}

export interface LicenseDistribution {
  total: number
  active: number
  expiringSoon: number
  expired: number
}

export interface CMEComplianceMetrics {
  deficitCount: number
  completeCount: number
  partialCount: number
  avgCMECredits: number
}

export interface AdminDashboardData {
  portfolioSummary: PortfolioSummary
  providers: ProviderMetrics[]
  licensesByState: Record<string, LicenseDistribution>
  topStatesByLicenses: Array<{ state: string; count: number }>
  cmeCompliance: CMEComplianceMetrics
  cmeByState: Record<string, { required: number; earned: number; percentage: number }>
}

interface UseAdminDashboardDataOptions {
  complianceStatusFilter?: 'all' | 'critical' | 'warning' | 'good'
  stateFilter?: string[]
  sortBy?: 'complianceScore' | 'name' | 'activeLicenses' | 'totalCMECredits'
  sortOrder?: 'asc' | 'desc'
}

/**
 * Hook to fetch admin dashboard data with filtering and sorting
 */
export function useAdminDashboardData(options?: UseAdminDashboardDataOptions) {
  return useQuery({
    queryKey: ['admin-dashboard-data', options],
    queryFn: async (): Promise<AdminDashboardData> => {
      // Fetch all required data from backend
      const [providersRes, licensesRes, cmeRes, documentsRes] = await Promise.all([
        api.get('/admin/dashboard/providers'),
        api.get('/admin/dashboard/licenses'),
        api.get('/admin/dashboard/cme'),
        api.get('/admin/dashboard/documents')
      ])

      const providers: ProviderMetrics[] = providersRes.data
      const licenses = licensesRes.data
      const cmeData = cmeRes.data
      const documents = documentsRes.data

      // Apply filters
      let filtered = [...providers]

      if (options?.complianceStatusFilter && options.complianceStatusFilter !== 'all') {
        filtered = filtered.filter(p => {
          switch (options.complianceStatusFilter) {
            case 'critical':
              return p.complianceScore < 70
            case 'warning':
              return p.complianceScore >= 70 && p.complianceScore < 85
            case 'good':
              return p.complianceScore >= 85
            default:
              return true
          }
        })
      }

      if (options?.stateFilter && options.stateFilter.length > 0) {
        filtered = filtered.filter(p =>
          p.statesLicensed.some(s => options.stateFilter!.includes(s))
        )
      }

      // Apply sorting
      if (options?.sortBy) {
        filtered.sort((a, b) => {
          let aVal: any = a[options.sortBy as keyof ProviderMetrics]
          let bVal: any = b[options.sortBy as keyof ProviderMetrics]

          if (typeof aVal === 'string') {
            aVal = aVal.toLowerCase()
            bVal = (bVal as string).toLowerCase()
          }

          const comparison = aVal < bVal ? -1 : aVal > bVal ? 1 : 0
          return options.sortOrder === 'desc' ? -comparison : comparison
        })
      }

      // Aggregate portfolio summary
      const portfolioSummary: PortfolioSummary = {
        totalProviders: providers.length,
        activeLicenses: licenses.filter((l: any) => l.status === 'active').length,
        licensesExpiringIn60Days: licenses.filter((l: any) => {
          const daysUntil = Math.floor(
            (new Date(l.expirationDate).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
          )
          return daysUntil > 0 && daysUntil <= 60
        }).length,
        documentsPendingReview: documents.filter((d: any) => d.documentStatus === 'review').length,
        complianceAlerts: filtered.filter(p => p.complianceScore < 85).length
      }

      // Aggregate licenses by state
      const licensesByState: Record<string, LicenseDistribution> = {}
      licenses.forEach((license: any) => {
        if (!licensesByState[license.state]) {
          licensesByState[license.state] = {
            total: 0,
            active: 0,
            expiringSoon: 0,
            expired: 0
          }
        }

        licensesByState[license.state].total++

        const daysUntil = Math.floor(
          (new Date(license.expirationDate).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
        )

        if (license.status === 'expired' || daysUntil < 0) {
          licensesByState[license.state].expired++
        } else if (daysUntil <= 60) {
          licensesByState[license.state].expiringSoon++
        } else if (license.status === 'active') {
          licensesByState[license.state].active++
        }
      })

      // Top states by license count
      const topStatesByLicenses = Object.entries(licensesByState)
        .map(([state, data]) => ({ state, count: data.total }))
        .sort((a, b) => b.count - a.count)
        .slice(0, 10)

      // CME compliance metrics
      const cmeCompliance: CMEComplianceMetrics = {
        deficitCount: filtered.filter(p => p.cmeDeficitCount > 0).length,
        completeCount: filtered.filter(p => p.cmeDeficitCount === 0).length,
        partialCount: filtered.length - filtered.filter(p => p.cmeDeficitCount === 0).length,
        avgCMECredits:
          filtered.reduce((sum, p) => sum + p.totalCMECredits, 0) / (filtered.length || 1)
      }

      // CME by state
      const cmeByState: Record<string, { required: number; earned: number; percentage: number }> = {}
      cmeData.forEach((state: any) => {
        cmeByState[state.state] = {
          required: state.required,
          earned: state.earned,
          percentage: Math.round((state.earned / state.required) * 100)
        }
      })

      return {
        portfolioSummary,
        providers: filtered,
        licensesByState,
        topStatesByLicenses,
        cmeCompliance,
        cmeByState
      }
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
    retry: 2
  })
}
