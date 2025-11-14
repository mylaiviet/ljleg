/**
 * Provider Dashboard Data Hook
 *
 * Fetches and aggregates real data from backend API for provider personal dashboard
 * with credential status, CME progress by state, documents, and upcoming deadlines
 *
 * @session 20251112-DASHBOARD-REAL-DATA
 * @governance CSV-tracked
 */

import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'

export interface LicenseInfo {
  id: string
  state: string
  licenseNumber: string
  licenseType: 'MD' | 'DO' | 'NP' | 'PA'
  issueDate: string
  expirationDate: string
  status: 'active' | 'expired' | 'inactive' | 'suspended'
  renewalCycleMonths: number
  daysUntilExpiration?: number
  urgencyLevel?: 'critical' | 'warning' | 'good'
}

export interface CMEActivity {
  id: string
  title: string
  provider: string
  activityType: string
  category: string
  credits: number
  completionDate: string
  state: string | null
  complianceStatus: 'pending' | 'valid' | 'expired' | 'needs_review'
}

export interface CMEProgress {
  required: number
  earned: number
  percentage: number
  deficit: number
  status: 'complete' | 'partial' | 'deficit'
}

export interface DocumentInfo {
  id: string
  documentType: string
  documentStatus: 'uploaded' | 'parsing' | 'parsed' | 'review' | 'approved' | 'rejected' | 'error'
  originalFilename: string
  uploadedAt: string
  parsedAt?: string
  confidenceScore?: number
}

export interface Deadline {
  id: string
  title: string
  type: 'license_expiration' | 'cme_requirement' | 'dea_registration'
  dueDate: string
  daysUntilDue: number
  state: string
  urgencyLevel: 'critical' | 'warning' | 'good'
}

export interface DocumentStatusSummary {
  total: number
  uploaded: number
  parsing: number
  parsed: number
  pendingReview: number
  approved: number
  rejected: number
  error: number
}

export interface ProviderDashboardData {
  licenses: LicenseInfo[]
  cmeActivities: CMEActivity[]
  cmeProgressByState: Record<string, CMEProgress>
  cmeDeficits: Array<{ state: string; hoursNeeded: number }>
  documents: DocumentInfo[]
  documentStatusSummary: DocumentStatusSummary
  upcomingDeadlines: Deadline[]
  totalCMECreditsEarned: number
  activeStates: number
}

interface UseProviderDashboardDataOptions {
  userId?: string
}

/**
 * Hook to fetch provider personal dashboard data
 */
export function useProviderDashboardData(options?: UseProviderDashboardDataOptions) {
  return useQuery({
    queryKey: ['provider-dashboard-data', options?.userId],
    queryFn: async (): Promise<ProviderDashboardData> => {
      // Fetch all required data from backend
      const [licensesRes, cmeRes, documentsRes, deadlinesRes] = await Promise.all([
        api.get('/provider/dashboard/licenses'),
        api.get('/provider/dashboard/cme'),
        api.get('/provider/dashboard/documents'),
        api.get('/provider/dashboard/deadlines')
      ])

      const licenses: LicenseInfo[] = licensesRes.data
      const cmeData = cmeRes.data
      const documents: DocumentInfo[] = documentsRes.data
      const deadlines: Deadline[] = deadlinesRes.data

      // Calculate days until expiration and urgency for each license
      const processedLicenses = licenses.map(license => {
        const daysUntilExpiration = Math.floor(
          (new Date(license.expirationDate).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
        )

        let urgencyLevel: 'critical' | 'warning' | 'good'
        if (daysUntilExpiration < 30) {
          urgencyLevel = 'critical'
        } else if (daysUntilExpiration < 90) {
          urgencyLevel = 'warning'
        } else {
          urgencyLevel = 'good'
        }

        return {
          ...license,
          daysUntilExpiration,
          urgencyLevel
        }
      })

      // Extract CME activities
      const cmeActivities: CMEActivity[] = cmeData.activities || []

      // Calculate CME progress by state
      const cmeProgressByState: Record<string, CMEProgress> = {}
      const stateRequirements = cmeData.stateRequirements || {}

      Object.entries(stateRequirements).forEach(([state, requirement]: [string, any]) => {
        const stateActivities = cmeActivities.filter(a => a.state === state)
        const earnedCredits = stateActivities.reduce((sum, a) => sum + a.credits, 0)
        const requiredCredits = requirement.required || 0
        const deficit = Math.max(0, requiredCredits - earnedCredits)

        cmeProgressByState[state] = {
          required: requiredCredits,
          earned: earnedCredits,
          percentage: requiredCredits > 0 ? Math.round((earnedCredits / requiredCredits) * 100) : 0,
          deficit,
          status: deficit === 0 ? 'complete' : earnedCredits > 0 ? 'partial' : 'deficit'
        }
      })

      // Identify CME deficits
      const cmeDeficits = Object.entries(cmeProgressByState)
        .filter(([_, progress]) => progress.deficit > 0)
        .map(([state, progress]) => ({
          state,
          hoursNeeded: progress.deficit
        }))

      // Process documents
      const documentStatusSummary: DocumentStatusSummary = {
        total: documents.length,
        uploaded: documents.filter(d => d.documentStatus === 'uploaded').length,
        parsing: documents.filter(d => d.documentStatus === 'parsing').length,
        parsed: documents.filter(d => d.documentStatus === 'parsed').length,
        pendingReview: documents.filter(d => d.documentStatus === 'review').length,
        approved: documents.filter(d => d.documentStatus === 'approved').length,
        rejected: documents.filter(d => d.documentStatus === 'rejected').length,
        error: documents.filter(d => d.documentStatus === 'error').length
      }

      // Calculate total CME credits
      const totalCMECreditsEarned = cmeActivities.reduce((sum, a) => sum + a.credits, 0)

      // Get unique active states
      const activeStates = new Set([
        ...processedLicenses.map(l => l.state),
        ...cmeActivities.map(a => a.state).filter(Boolean)
      ]).size

      // Sort deadlines by urgency and due date
      const sortedDeadlines = deadlines.sort((a, b) => {
        // Critical first, then warning, then good
        const urgencyOrder = { critical: 0, warning: 1, good: 2 }
        const urgencyDiff = urgencyOrder[a.urgencyLevel] - urgencyOrder[b.urgencyLevel]
        if (urgencyDiff !== 0) return urgencyDiff

        // Then by due date
        return a.daysUntilDue - b.daysUntilDue
      })

      return {
        licenses: processedLicenses,
        cmeActivities,
        cmeProgressByState,
        cmeDeficits,
        documents,
        documentStatusSummary,
        upcomingDeadlines: sortedDeadlines,
        totalCMECreditsEarned,
        activeStates
      }
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
    retry: 2
  })
}

/**
 * Utility function to get urgency level for a license
 */
export function getUrgencyLevel(daysUntilExpiration: number): 'critical' | 'warning' | 'good' {
  if (daysUntilExpiration < 30) return 'critical'
  if (daysUntilExpiration < 90) return 'warning'
  return 'good'
}

/**
 * Utility function to calculate days until a date
 */
export function calculateDaysUntil(date: string | Date): number {
  const targetDate = typeof date === 'string' ? new Date(date) : date
  const now = new Date()
  return Math.floor((targetDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24))
}

/**
 * Utility function to format expiration date as readable string
 */
export function formatExpirationDate(date: string): string {
  const d = new Date(date)
  return d.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  })
}
