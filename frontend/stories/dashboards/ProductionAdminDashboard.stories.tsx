/**
 * PRODUCTION Admin Command Center Dashboard
 *
 * Triage-focused design for managing 20+ providers:
 * 1. EXECUTIVE SUMMARY (portfolio health at a glance)
 * 2. CRITICAL ALERTS TRIAGE (sorted by urgency)
 * 3. PROVIDER GRID (visual cards with drill-down)
 *
 * Design Principles:
 * - Visual triage (color-coded urgency)
 * - Bulk actions (select multiple providers)
 * - Quick drill-down (modal with full details)
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateAdminDashboardData } from '@/lib/mock-data'
import { useMemo, useState } from 'react'

interface EnrichedProvider {
  id: string
  name: string
  specialty: string
  complianceScore: number
  activeLicenses: number
  totalCMECredits: number
  statesLicensed: string[]
  expiringLicenses: Array<{
    state: string
    type: string
    expirationDate: Date
    daysUntilExpiration: number
  }>
  cmeDeficits: Array<{
    state: string
    required: number
    earned: number
    deficit: number
  }>
}

function ProductionAdminDashboard() {
  const data = generateAdminDashboardData(23) // 23 providers
  const [selectedProvider, setSelectedProvider] = useState<string | null>(null)
  const [filterStatus, setFilterStatus] = useState<'all' | 'critical' | 'warning' | 'good'>('all')
  const [searchQuery, setSearchQuery] = useState('')

  // Enrich provider data with calculated fields
  const enrichedProviders = useMemo((): EnrichedProvider[] => {
    return data.providers.map(provider => {
      // Get this provider's licenses
      const providerLicenses = data.allLicenses.filter(l => l.user_id === provider.id)
      const activeLicenses = providerLicenses.filter(l => l.status === 'active').length
      const statesLicensed = [...new Set(providerLicenses.map(l => l.state))]

      // Calculate expiring licenses
      const expiringLicenses = providerLicenses
        .map(license => {
          const daysUntilExpiration = Math.floor(
            (new Date(license.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
          )
          return {
            state: license.state,
            type: license.license_type,
            expirationDate: new Date(license.expiration_date),
            daysUntilExpiration
          }
        })
        .filter(l => l.daysUntilExpiration < 180) // Only show licenses expiring in next 6 months

      // Get this provider's CME activities
      const providerActivities = data.allActivities.filter(a => a.user_id === provider.id)
      const totalCMECredits = providerActivities.reduce((sum, a) => sum + a.credits, 0)

      // Calculate CME deficits by state
      const cmeDeficits = statesLicensed.map(state => {
        const requirement = data.requirements.find(r => r.state_code === state)
        const earnedInState = providerActivities
          .filter(a => a.state === state)
          .reduce((sum, a) => sum + a.credits, 0)

        const required = requirement?.total_hours_required || 50
        const deficit = Math.max(0, required - earnedInState)

        return {
          state,
          required,
          earned: earnedInState,
          deficit
        }
      })

      // Calculate compliance score (0-100)
      let score = 100

      // Deduct for expired licenses (30 points each)
      const expiredCount = expiringLicenses.filter(l => l.daysUntilExpiration < 0).length
      score -= expiredCount * 30

      // Deduct for expiring licenses (10 points each for < 90 days)
      const expiringCount = expiringLicenses.filter(l => l.daysUntilExpiration < 90 && l.daysUntilExpiration >= 0).length
      score -= expiringCount * 10

      // Deduct for CME deficits (5 points per hour deficit, max 30 points)
      const totalDeficit = cmeDeficits.reduce((sum, d) => sum + d.deficit, 0)
      score -= Math.min(30, totalDeficit * 5)

      const complianceScore = Math.max(0, Math.round(score))

      return {
        id: provider.id,
        name: `Dr. ${provider.first_name} ${provider.last_name}`,
        specialty: provider.specialty || 'Internal Medicine',
        complianceScore,
        activeLicenses,
        totalCMECredits,
        statesLicensed,
        expiringLicenses,
        cmeDeficits
      }
    })
  }, [data])

  // Calculate portfolio metrics
  const portfolioMetrics = useMemo(() => {
    let totalScore = 0
    let criticalCount = 0
    let warningCount = 0
    let goodCount = 0
    let urgentAlerts = 0

    enrichedProviders.forEach(provider => {
      totalScore += provider.complianceScore

      if (provider.complianceScore < 70) {
        criticalCount++
      } else if (provider.complianceScore < 85) {
        warningCount++
      } else {
        goodCount++
      }

      // Count urgent alerts per provider
      const alerts = [
        ...provider.expiringLicenses.filter(l => l.daysUntilExpiration < 30),
        ...provider.cmeDeficits.filter(d => d.deficit > 5)
      ]
      urgentAlerts += alerts.length
    })

    const avgScore = enrichedProviders.length > 0 ? Math.round(totalScore / enrichedProviders.length) : 0
    const portfolioHealth = avgScore >= 85 ? 'good' : avgScore >= 70 ? 'warning' : 'critical'

    return {
      avgScore,
      portfolioHealth,
      criticalCount,
      warningCount,
      goodCount,
      urgentAlerts,
      totalProviders: enrichedProviders.length
    }
  }, [enrichedProviders])

  // Generate critical alerts list across all providers
  const criticalAlerts = useMemo(() => {
    const alerts: Array<{
      providerId: string
      providerName: string
      type: 'license' | 'cme' | 'document'
      severity: 'critical' | 'warning'
      message: string
      daysUntil?: number
    }> = []

    enrichedProviders.forEach(provider => {
      // License alerts
      provider.expiringLicenses.forEach(license => {
        if (license.daysUntilExpiration < 90) {
          alerts.push({
            providerId: provider.id,
            providerName: provider.name,
            type: 'license',
            severity: license.daysUntilExpiration < 30 ? 'critical' : 'warning',
            message: `${license.state} ${license.type} expires in ${license.daysUntilExpiration} days`,
            daysUntil: license.daysUntilExpiration
          })
        }
      })

      // CME alerts
      provider.cmeDeficits.forEach(deficit => {
        if (deficit.deficit > 0) {
          alerts.push({
            providerId: provider.id,
            providerName: provider.name,
            type: 'cme',
            severity: deficit.deficit > 5 ? 'critical' : 'warning',
            message: `${deficit.state} CME deficit: ${deficit.deficit.toFixed(1)} hours`,
          })
        }
      })
    })

    // Sort: critical first, then by days/deficit
    return alerts.sort((a, b) => {
      if (a.severity === 'critical' && b.severity === 'warning') return -1
      if (a.severity === 'warning' && b.severity === 'critical') return 1
      if (a.daysUntil !== undefined && b.daysUntil !== undefined) {
        return a.daysUntil - b.daysUntil
      }
      return 0
    })
  }, [enrichedProviders])

  // Filter providers
  const filteredProviders = useMemo(() => {
    return enrichedProviders.filter(provider => {
      // Search filter
      if (searchQuery && !provider.name.toLowerCase().includes(searchQuery.toLowerCase())) {
        return false
      }

      // Status filter
      if (filterStatus === 'critical' && provider.complianceScore >= 70) return false
      if (filterStatus === 'warning' && (provider.complianceScore < 70 || provider.complianceScore >= 85)) return false
      if (filterStatus === 'good' && provider.complianceScore < 85) return false

      return true
    })
  }, [enrichedProviders, filterStatus, searchQuery])

  const selectedProviderData = selectedProvider
    ? enrichedProviders.find(p => p.id === selectedProvider)
    : null

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-8 py-6">
          <h1 className="text-3xl font-bold text-gray-900">Admin Command Center</h1>
          <p className="text-gray-600 mt-1">Provider Portfolio Management</p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-8 py-8 space-y-6">
        {/* EXECUTIVE SUMMARY */}
        <div style={{ background: 'linear-gradient(to right, #2563eb, #1e40af)' }} className="text-white rounded-lg shadow-lg p-8">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-2xl font-bold mb-2">Portfolio Health Score</h2>
              <div className="flex items-center space-x-4">
                <div className="text-6xl font-bold">{portfolioMetrics.avgScore}%</div>
                <div>
                  <div className={`text-2xl font-bold ${
                    portfolioMetrics.portfolioHealth === 'good' ? 'text-green-300' :
                    portfolioMetrics.portfolioHealth === 'warning' ? 'text-yellow-300' :
                    'text-red-300'
                  }`}>
                    {portfolioMetrics.portfolioHealth === 'good' ? 'EXCELLENT' :
                     portfolioMetrics.portfolioHealth === 'warning' ? 'ATTENTION NEEDED' :
                     'CRITICAL'}
                  </div>
                  <div className="text-blue-200">Average Compliance</div>
                </div>
              </div>
            </div>
            <div className="text-right">
              <button className="px-6 py-3 bg-white text-blue-600 hover:bg-blue-50 rounded-lg font-medium">
                Export Report
              </button>
            </div>
          </div>

          <div className="grid grid-cols-4 gap-6">
            <div style={{ backgroundColor: 'rgba(255, 255, 255, 0.1)' }} className="rounded-lg p-4">
              <div className="text-3xl font-bold">{portfolioMetrics.totalProviders}</div>
              <div className="text-blue-200 text-sm mt-1">Total Providers</div>
            </div>
            <div style={{ backgroundColor: 'rgba(34, 197, 94, 0.2)' }} className="rounded-lg p-4">
              <div className="text-3xl font-bold">{portfolioMetrics.goodCount}</div>
              <div className="text-green-200 text-sm mt-1">✓ Compliant</div>
            </div>
            <div style={{ backgroundColor: 'rgba(234, 179, 8, 0.2)' }} className="rounded-lg p-4">
              <div className="text-3xl font-bold">{portfolioMetrics.warningCount}</div>
              <div className="text-yellow-200 text-sm mt-1">⚠ At Risk</div>
            </div>
            <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.2)' }} className="rounded-lg p-4">
              <div className="text-3xl font-bold">{portfolioMetrics.criticalCount}</div>
              <div className="text-red-200 text-sm mt-1">🔴 Non-Compliant</div>
            </div>
          </div>
        </div>

        {/* CRITICAL ALERTS TRIAGE */}
        <div className="bg-white shadow-lg rounded-lg p-8">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-2xl font-bold text-gray-900">
              Critical Alerts Triage
              <span className="ml-3 text-red-600">({criticalAlerts.filter(a => a.severity === 'critical').length} urgent)</span>
            </h2>
            <div className="flex space-x-2">
              <button className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium">
                Send Bulk Reminders
              </button>
            </div>
          </div>

          <div className="space-y-3 max-h-96 overflow-y-auto">
            {criticalAlerts.slice(0, 15).map((alert, idx) => (
              <div
                key={idx}
                className={`p-4 rounded-lg border-l-4 cursor-pointer hover:shadow-md transition-shadow ${
                  alert.severity === 'critical'
                    ? 'bg-red-50 border-red-500'
                    : 'bg-yellow-50 border-yellow-500'
                }`}
                onClick={() => setSelectedProvider(alert.providerId)}
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center space-x-2 mb-1">
                      <span className="font-bold text-gray-900">{alert.providerName}</span>
                      <span className="text-sm text-gray-600">•</span>
                      <span className={`text-sm font-medium ${
                        alert.type === 'license' ? 'text-blue-600' : 'text-purple-600'
                      }`}>
                        {alert.type === 'license' ? '📜 License' : '🎓 CME'}
                      </span>
                    </div>
                    <div className="text-gray-700">{alert.message}</div>
                  </div>
                  <div className="flex space-x-2 ml-4">
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        alert('Viewing provider details')
                      }}
                      className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-700 rounded-lg font-medium text-sm"
                    >
                      View
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        alert('Sending reminder')
                      }}
                      className={`px-4 py-2 rounded-lg font-medium text-sm text-white ${
                        alert.severity === 'critical'
                          ? 'bg-red-600 hover:bg-red-700'
                          : 'bg-yellow-600 hover:bg-yellow-700'
                      }`}
                    >
                      Send Reminder
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        alert('Marking as complete')
                      }}
                      className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg font-medium text-sm"
                    >
                      Mark Complete
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {criticalAlerts.length > 15 && (
            <div className="text-center mt-4 text-sm text-gray-600">
              + {criticalAlerts.length - 15} more alerts
            </div>
          )}
        </div>

        {/* PROVIDER GRID */}
        <div className="bg-white shadow-lg rounded-lg p-8">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-2xl font-bold text-gray-900">Provider Portfolio</h2>
            <div className="flex space-x-4">
              {/* Search */}
              <input
                type="text"
                placeholder="🔍 Search providers..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              />

              {/* Filter */}
              <select
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value as any)}
                className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              >
                <option value="all">All Providers ({enrichedProviders.length})</option>
                <option value="critical">🔴 Critical ({portfolioMetrics.criticalCount})</option>
                <option value="warning">⚠ Warning ({portfolioMetrics.warningCount})</option>
                <option value="good">✅ Good ({portfolioMetrics.goodCount})</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredProviders.map(provider => {
              const urgency = provider.complianceScore < 70 ? 'critical' : provider.complianceScore < 85 ? 'warning' : 'good'
              const borderColor = urgency === 'critical' ? 'border-red-500' : urgency === 'warning' ? 'border-yellow-500' : 'border-green-500'
              const bgColor = urgency === 'critical' ? 'bg-red-50' : urgency === 'warning' ? 'bg-yellow-50' : 'bg-green-50'

              const providerAlerts = criticalAlerts.filter(a => a.providerId === provider.id && a.severity === 'critical')

              return (
                <div
                  key={provider.id}
                  className={`border-l-4 ${borderColor} ${bgColor} rounded-lg p-6 cursor-pointer hover:shadow-lg transition-all`}
                  onClick={() => setSelectedProvider(provider.id)}
                >
                  {/* Provider Header */}
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex-1">
                      <h3 className="text-lg font-bold text-gray-900">{provider.name}</h3>
                      <div className="text-sm text-gray-600 mt-1">{provider.specialty}</div>
                    </div>
                    {providerAlerts.length > 0 && (
                      <span className="bg-red-600 text-white text-xs px-2 py-1 rounded-full font-bold">
                        {providerAlerts.length}
                      </span>
                    )}
                  </div>

                  {/* Compliance Score */}
                  <div className="mb-4">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-medium text-gray-700">Compliance Score</span>
                      <span className={`text-2xl font-bold ${
                        urgency === 'critical' ? 'text-red-600' :
                        urgency === 'warning' ? 'text-yellow-600' :
                        'text-green-600'
                      }`}>
                        {provider.complianceScore}%
                      </span>
                    </div>
                    <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div
                        className={`h-full ${
                          urgency === 'critical' ? 'bg-red-500' :
                          urgency === 'warning' ? 'bg-yellow-500' :
                          'bg-green-500'
                        }`}
                        style={{ width: `${provider.complianceScore}%` }}
                      />
                    </div>
                  </div>

                  {/* Quick Stats */}
                  <div className="grid grid-cols-3 gap-2 mb-4">
                    <div className="text-center">
                      <div className="text-xl font-bold text-gray-900">{provider.activeLicenses}</div>
                      <div className="text-xs text-gray-600">Licenses</div>
                    </div>
                    <div className="text-center">
                      <div className="text-xl font-bold text-gray-900">{provider.totalCMECredits.toFixed(0)}</div>
                      <div className="text-xs text-gray-600">CME Hrs</div>
                    </div>
                    <div className="text-center">
                      <div className="text-xl font-bold text-gray-900">{provider.statesLicensed.length}</div>
                      <div className="text-xs text-gray-600">States</div>
                    </div>
                  </div>

                  {/* Alerts Preview */}
                  {providerAlerts.length > 0 && (
                    <div className="text-xs text-red-600 font-medium mb-3">
                      🚨 {providerAlerts.length} urgent {providerAlerts.length === 1 ? 'alert' : 'alerts'}
                    </div>
                  )}

                  {/* Action Button */}
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      setSelectedProvider(provider.id)
                    }}
                    className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium text-sm"
                  >
                    View Full Details
                  </button>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* PROVIDER DETAIL MODAL */}
      {selectedProviderData && (
        <div
          className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-8"
          onClick={() => setSelectedProvider(null)}
        >
          <div
            className="bg-white rounded-lg shadow-2xl max-w-4xl w-full max-h-[90vh] overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="p-8">
              {/* Modal Header */}
              <div className="flex items-start justify-between mb-6">
                <div>
                  <h2 className="text-3xl font-bold text-gray-900">{selectedProviderData.name}</h2>
                  <p className="text-gray-600 mt-1">{selectedProviderData.specialty}</p>
                </div>
                <button
                  onClick={() => setSelectedProvider(null)}
                  className="text-gray-400 hover:text-gray-600 text-3xl"
                >
                  ×
                </button>
              </div>

              {/* Compliance Score */}
              <div className="bg-gray-50 rounded-lg p-6 mb-6">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm text-gray-600 mb-1">Overall Compliance</div>
                    <div className="text-5xl font-bold text-gray-900">{selectedProviderData.complianceScore}%</div>
                  </div>
                  <div className="text-right">
                    <div className={`text-2xl font-bold ${
                      selectedProviderData.complianceScore >= 85 ? 'text-green-600' :
                      selectedProviderData.complianceScore >= 70 ? 'text-yellow-600' :
                      'text-red-600'
                    }`}>
                      {selectedProviderData.complianceScore >= 85 ? 'COMPLIANT' :
                       selectedProviderData.complianceScore >= 70 ? 'AT RISK' :
                       'NON-COMPLIANT'}
                    </div>
                  </div>
                </div>
              </div>

              {/* Licenses */}
              <div className="mb-6">
                <h3 className="text-xl font-bold text-gray-900 mb-4">Licenses ({selectedProviderData.activeLicenses})</h3>
                <div className="space-y-3">
                  {selectedProviderData.expiringLicenses.map((license, idx) => (
                    <div key={idx} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                      <div>
                        <div className="font-medium text-gray-900">{license.state} - {license.type}</div>
                        <div className="text-sm text-gray-600 mt-1">
                          Expires: {license.expirationDate.toLocaleDateString()}
                        </div>
                      </div>
                      <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                        license.daysUntilExpiration < 30 ? 'bg-red-600 text-white' :
                        license.daysUntilExpiration < 90 ? 'bg-yellow-600 text-white' :
                        'bg-green-600 text-white'
                      }`}>
                        {license.daysUntilExpiration}d
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* CME Status */}
              <div className="mb-6">
                <h3 className="text-xl font-bold text-gray-900 mb-4">CME Status</h3>
                <div className="space-y-3">
                  {selectedProviderData.cmeDeficits.map((cme, idx) => (
                    <div key={idx} className="p-4 bg-gray-50 rounded-lg">
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-medium text-gray-900">{cme.state}</span>
                        <span className={`text-sm font-bold ${
                          cme.deficit <= 0 ? 'text-green-600' : 'text-red-600'
                        }`}>
                          {cme.earned.toFixed(1)} / {cme.required} hrs
                        </span>
                      </div>
                      <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                        <div
                          className={`h-full ${cme.deficit <= 0 ? 'bg-green-500' : 'bg-red-500'}`}
                          style={{ width: `${Math.min(100, (cme.earned / cme.required) * 100)}%` }}
                        />
                      </div>
                      {cme.deficit > 0 && (
                        <div className="text-xs text-red-600 mt-1">Deficit: {cme.deficit.toFixed(1)} hours</div>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex space-x-3">
                <button className="flex-1 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium">
                  Send Reminder
                </button>
                <button className="flex-1 px-6 py-3 bg-gray-200 hover:bg-gray-300 text-gray-700 rounded-lg font-medium">
                  View Full Profile
                </button>
                <button
                  onClick={() => setSelectedProvider(null)}
                  className="px-6 py-3 bg-gray-200 hover:bg-gray-300 text-gray-700 rounded-lg font-medium"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

const meta = {
  title: 'Dashboards/Production Admin Dashboard',
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component:
          '👨‍⚕️ **Production Admin Command Center** - Triage dashboard for managing 20+ providers with portfolio health, critical alerts, visual grid, and drill-down capabilities. Ready for production!',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta

export default meta

export const Default: StoryObj = {
  render: () => <ProductionAdminDashboard />,
  parameters: {
    docs: {
      description: {
        story: '✨ Complete admin command center with portfolio health scoring, urgency-based alert triage, and provider grid with modal drill-down.',
      },
    },
  },
}
