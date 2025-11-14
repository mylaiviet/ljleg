/**
 * PRODUCTION Admin Command Center V2
 *
 * Enhanced features:
 * - List/Card view toggle (default: list view)
 * - Advanced multi-column filtering (horizontal sidebar)
 * - Sortable columns
 * - Responsive layout with left navigation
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

type ViewMode = 'list' | 'card'
type SortField = 'name' | 'complianceScore' | 'activeLicenses' | 'totalCMECredits' | 'specialty'
type SortOrder = 'asc' | 'desc'

function ProductionAdminDashboardV2() {
  const data = generateAdminDashboardData(23)
  const [selectedProvider, setSelectedProvider] = useState<string | null>(null)
  const [viewMode, setViewMode] = useState<ViewMode>('list')
  const [sortField, setSortField] = useState<SortField>('complianceScore')
  const [sortOrder, setSortOrder] = useState<SortOrder>('asc')

  // Advanced filters
  const [filters, setFilters] = useState({
    searchQuery: '',
    complianceStatus: 'all', // all, critical, warning, good
    specialty: 'all',
    minLicenses: 0,
    maxLicenses: 10,
    minCME: 0,
    maxCME: 200,
    states: [] as string[]
  })

  // Collapsible filter state
  const [statesExpanded, setStatesExpanded] = useState(false)

  // Enrich provider data
  const enrichedProviders = useMemo((): EnrichedProvider[] => {
    return data.providers.map(provider => {
      const providerLicenses = data.allLicenses.filter(l => l.user_id === provider.id)
      const activeLicenses = providerLicenses.filter(l => l.status === 'active').length
      const statesLicensed = [...new Set(providerLicenses.map(l => l.state))]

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
        .filter(l => l.daysUntilExpiration < 180)

      const providerActivities = data.allActivities.filter(a => a.user_id === provider.id)
      const totalCMECredits = providerActivities.reduce((sum, a) => sum + a.credits, 0)

      const cmeDeficits = statesLicensed.map(state => {
        const requirement = data.requirements.find(r => r.state_code === state)
        const earnedInState = providerActivities
          .filter(a => a.state === state)
          .reduce((sum, a) => sum + a.credits, 0)

        const required = requirement?.total_hours_required || 50
        const deficit = Math.max(0, required - earnedInState)

        return { state, required, earned: earnedInState, deficit }
      })

      let score = 100
      const expiredCount = expiringLicenses.filter(l => l.daysUntilExpiration < 0).length
      score -= expiredCount * 30
      const expiringCount = expiringLicenses.filter(l => l.daysUntilExpiration < 90 && l.daysUntilExpiration >= 0).length
      score -= expiringCount * 10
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

  // Get unique specialties and states for filters
  const uniqueSpecialties = useMemo(() =>
    [...new Set(enrichedProviders.map(p => p.specialty))].sort()
  , [enrichedProviders])

  const uniqueStates = useMemo(() =>
    [...new Set(enrichedProviders.flatMap(p => p.statesLicensed))].sort()
  , [enrichedProviders])

  // Filter and sort providers
  const filteredProviders = useMemo(() => {
    let filtered = enrichedProviders.filter(provider => {
      // Search filter
      if (filters.searchQuery && !provider.name.toLowerCase().includes(filters.searchQuery.toLowerCase())) {
        return false
      }

      // Compliance status filter
      if (filters.complianceStatus === 'critical' && provider.complianceScore >= 70) return false
      if (filters.complianceStatus === 'warning' && (provider.complianceScore < 70 || provider.complianceScore >= 85)) return false
      if (filters.complianceStatus === 'good' && provider.complianceScore < 85) return false

      // Specialty filter
      if (filters.specialty !== 'all' && provider.specialty !== filters.specialty) return false

      // License count filter
      if (provider.activeLicenses < filters.minLicenses || provider.activeLicenses > filters.maxLicenses) return false

      // CME credits filter
      if (provider.totalCMECredits < filters.minCME || provider.totalCMECredits > filters.maxCME) return false

      // States filter
      if (filters.states.length > 0 && !filters.states.some(s => provider.statesLicensed.includes(s))) return false

      return true
    })

    // Sort
    filtered.sort((a, b) => {
      let aVal: any = a[sortField]
      let bVal: any = b[sortField]

      if (typeof aVal === 'string') {
        aVal = aVal.toLowerCase()
        bVal = bVal.toLowerCase()
      }

      if (sortOrder === 'asc') {
        return aVal > bVal ? 1 : -1
      } else {
        return aVal < bVal ? 1 : -1
      }
    })

    return filtered
  }, [enrichedProviders, filters, sortField, sortOrder])

  // Calculate portfolio metrics
  const portfolioMetrics = useMemo(() => {
    const criticalCount = enrichedProviders.filter(p => p.complianceScore < 70).length
    const warningCount = enrichedProviders.filter(p => p.complianceScore >= 70 && p.complianceScore < 85).length
    const goodCount = enrichedProviders.filter(p => p.complianceScore >= 85).length
    const avgScore = enrichedProviders.length > 0
      ? Math.round(enrichedProviders.reduce((sum, p) => sum + p.complianceScore, 0) / enrichedProviders.length)
      : 0
    const portfolioHealth = avgScore >= 85 ? 'good' : avgScore >= 70 ? 'warning' : 'critical'

    return {
      avgScore,
      portfolioHealth,
      criticalCount,
      warningCount,
      goodCount,
      totalProviders: enrichedProviders.length
    }
  }, [enrichedProviders])

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')
    } else {
      setSortField(field)
      setSortOrder('asc')
    }
  }

  const SortIcon = ({ field }: { field: SortField }) => {
    if (sortField !== field) return <span className="text-gray-400">⇅</span>
    return sortOrder === 'asc' ? <span>↑</span> : <span>↓</span>
  }

  return (
    <div className="flex min-h-screen bg-gray-50">
      {/* Filter Sidebar */}
      <div className="w-80 bg-white border-r border-gray-200 p-6 overflow-y-auto">
        <h3 className="text-lg font-bold text-gray-900 mb-4">Filters</h3>

        {/* Search */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">Search Provider</label>
          <input
            type="text"
            placeholder="Search by name..."
            value={filters.searchQuery}
            onChange={(e) => setFilters({ ...filters, searchQuery: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* Compliance Status */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">Compliance Status</label>
          <select
            value={filters.complianceStatus}
            onChange={(e) => setFilters({ ...filters, complianceStatus: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
          >
            <option value="all">All ({enrichedProviders.length})</option>
            <option value="critical">🔴 Critical ({portfolioMetrics.criticalCount})</option>
            <option value="warning">⚠ Warning ({portfolioMetrics.warningCount})</option>
            <option value="good">✅ Good ({portfolioMetrics.goodCount})</option>
          </select>
        </div>

        {/* Specialty */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">Specialty</label>
          <select
            value={filters.specialty}
            onChange={(e) => setFilters({ ...filters, specialty: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
          >
            <option value="all">All Specialties</option>
            {uniqueSpecialties.map(spec => (
              <option key={spec} value={spec}>{spec}</option>
            ))}
          </select>
        </div>

        {/* License Count Range */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Active Licenses ({filters.minLicenses} - {filters.maxLicenses})
          </label>
          <div className="flex items-center space-x-2">
            <input
              type="range"
              min="0"
              max="10"
              value={filters.minLicenses}
              onChange={(e) => setFilters({ ...filters, minLicenses: parseInt(e.target.value) })}
              className="flex-1"
            />
            <input
              type="range"
              min="0"
              max="10"
              value={filters.maxLicenses}
              onChange={(e) => setFilters({ ...filters, maxLicenses: parseInt(e.target.value) })}
              className="flex-1"
            />
          </div>
        </div>

        {/* CME Credits Range */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            CME Credits ({filters.minCME} - {filters.maxCME})
          </label>
          <div className="flex items-center space-x-2">
            <input
              type="range"
              min="0"
              max="200"
              step="10"
              value={filters.minCME}
              onChange={(e) => setFilters({ ...filters, minCME: parseInt(e.target.value) })}
              className="flex-1"
            />
            <input
              type="range"
              min="0"
              max="200"
              step="10"
              value={filters.maxCME}
              onChange={(e) => setFilters({ ...filters, maxCME: parseInt(e.target.value) })}
              className="flex-1"
            />
          </div>
        </div>

        {/* States Multi-select - Collapsible */}
        <div className="mb-4">
          <button
            onClick={() => setStatesExpanded(!statesExpanded)}
            className="w-full px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-left text-sm font-medium text-gray-700 transition-colors"
          >
            <span>Filter by State {filters.states.length > 0 && `(${filters.states.length})`}</span>
          </button>
          {statesExpanded && (
            <div className="mt-2 max-h-48 overflow-y-auto border border-gray-200 rounded-lg p-3 space-y-2">
              {uniqueStates.map(state => (
                <label key={state} className="flex items-center space-x-2 cursor-pointer hover:bg-gray-50 p-1 rounded">
                  <input
                    type="checkbox"
                    checked={filters.states.includes(state)}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setFilters({ ...filters, states: [...filters.states, state] })
                      } else {
                        setFilters({ ...filters, states: filters.states.filter(s => s !== state) })
                      }
                    }}
                    className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                  />
                  <span className="text-sm text-gray-700">{state}</span>
                </label>
              ))}
            </div>
          )}
        </div>

        {/* Clear Filters */}
        <button
          onClick={() => setFilters({
            searchQuery: '',
            complianceStatus: 'all',
            specialty: 'all',
            minLicenses: 0,
            maxLicenses: 10,
            minCME: 0,
            maxCME: 200,
            states: []
          })}
          className="w-full px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-700 rounded-lg font-medium"
        >
          Clear All Filters
        </button>

        {/* Active Filters Count */}
        <div className="mt-4 text-sm text-gray-600">
          Showing {filteredProviders.length} of {enrichedProviders.length} providers
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 overflow-y-auto">
        {/* Header - Baby Blue with Dark Teal Highlights */}
        <div className="bg-sky-100 shadow-md border-b-4 border-teal-700 sticky top-0 z-10">
          <div className="px-8 py-6">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-3xl font-bold text-teal-900">Admin Command Center</h1>
                <p className="text-teal-700 mt-1">Provider Portfolio Management</p>
              </div>

              {/* View Toggle */}
              <div className="flex items-center space-x-4">
                <div className="flex bg-gray-100 rounded-lg p-1">
                  <button
                    onClick={() => setViewMode('list')}
                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                      viewMode === 'list'
                        ? 'bg-white text-blue-600 shadow'
                        : 'text-gray-600 hover:text-gray-900'
                    }`}
                  >
                    ☰ List
                  </button>
                  <button
                    onClick={() => setViewMode('card')}
                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                      viewMode === 'card'
                        ? 'bg-white text-blue-600 shadow'
                        : 'text-gray-600 hover:text-gray-900'
                    }`}
                  >
                    ⊞ Cards
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="px-8 py-8">
          {/* Portfolio Health Summary */}
          <div style={{ background: 'linear-gradient(to right, #2563eb, #1e40af)' }} className="text-white rounded-lg shadow-lg p-8 mb-6">
            <div className="grid grid-cols-4 gap-6">
              <div style={{ backgroundColor: 'rgba(255, 255, 255, 0.1)' }} className="rounded-lg p-4 text-center">
                <div className="text-3xl font-bold">{portfolioMetrics.avgScore}%</div>
                <div className="text-blue-200 text-sm mt-1">Portfolio Health</div>
              </div>
              <div style={{ backgroundColor: 'rgba(34, 197, 94, 0.2)' }} className="rounded-lg p-4 text-center">
                <div className="text-3xl font-bold">{portfolioMetrics.goodCount}</div>
                <div className="text-green-200 text-sm mt-1">✓ Compliant</div>
              </div>
              <div style={{ backgroundColor: 'rgba(234, 179, 8, 0.2)' }} className="rounded-lg p-4 text-center">
                <div className="text-3xl font-bold">{portfolioMetrics.warningCount}</div>
                <div className="text-yellow-200 text-sm mt-1">⚠ At Risk</div>
              </div>
              <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.2)' }} className="rounded-lg p-4 text-center">
                <div className="text-3xl font-bold">{portfolioMetrics.criticalCount}</div>
                <div className="text-red-200 text-sm mt-1">🔴 Non-Compliant</div>
              </div>
            </div>
          </div>

          {/* List View */}
          {viewMode === 'list' && (
            <div className="bg-white shadow-lg rounded-lg overflow-hidden">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th
                      onClick={() => handleSort('name')}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                    >
                      <div className="flex items-center space-x-1">
                        <span>Provider</span>
                        <SortIcon field="name" />
                      </div>
                    </th>
                    <th
                      onClick={() => handleSort('specialty')}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                    >
                      <div className="flex items-center space-x-1">
                        <span>Specialty</span>
                        <SortIcon field="specialty" />
                      </div>
                    </th>
                    <th
                      onClick={() => handleSort('complianceScore')}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                    >
                      <div className="flex items-center space-x-1">
                        <span>Compliance</span>
                        <SortIcon field="complianceScore" />
                      </div>
                    </th>
                    <th
                      onClick={() => handleSort('activeLicenses')}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                    >
                      <div className="flex items-center space-x-1">
                        <span>Licenses</span>
                        <SortIcon field="activeLicenses" />
                      </div>
                    </th>
                    <th
                      onClick={() => handleSort('totalCMECredits')}
                      className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                    >
                      <div className="flex items-center space-x-1">
                        <span>CME Credits</span>
                        <SortIcon field="totalCMECredits" />
                      </div>
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      States
                    </th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {filteredProviders.map(provider => {
                    const urgency = provider.complianceScore < 70 ? 'critical' : provider.complianceScore < 85 ? 'warning' : 'good'
                    const urgentAlerts = [
                      ...provider.expiringLicenses.filter(l => l.daysUntilExpiration < 30),
                      ...provider.cmeDeficits.filter(d => d.deficit > 5)
                    ].length

                    return (
                      <tr key={provider.id} className="hover:bg-gray-50">
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="flex items-center">
                            <div>
                              <div className="text-sm font-medium text-gray-900">{provider.name}</div>
                              {urgentAlerts > 0 && (
                                <div className="text-xs text-red-600 font-medium">
                                  {urgentAlerts} urgent {urgentAlerts === 1 ? 'alert' : 'alerts'}
                                </div>
                              )}
                            </div>
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {provider.specialty}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="flex items-center">
                            <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                              urgency === 'critical' ? 'bg-red-100 text-red-800' :
                              urgency === 'warning' ? 'bg-yellow-100 text-yellow-800' :
                              'bg-green-100 text-green-800'
                            }`}>
                              {provider.complianceScore}%
                            </span>
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {provider.activeLicenses}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {provider.totalCMECredits.toFixed(1)}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {provider.statesLicensed.slice(0, 3).join(', ')}
                          {provider.statesLicensed.length > 3 && ` +${provider.statesLicensed.length - 3}`}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                          <button
                            onClick={() => setSelectedProvider(provider.id)}
                            className="text-blue-600 hover:text-blue-900"
                          >
                            View Details
                          </button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}

          {/* Card View */}
          {viewMode === 'card' && (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredProviders.map(provider => {
                const urgency = provider.complianceScore < 70 ? 'critical' : provider.complianceScore < 85 ? 'warning' : 'good'
                const borderColor = urgency === 'critical' ? 'border-red-500' : urgency === 'warning' ? 'border-yellow-500' : 'border-green-500'
                const bgColor = urgency === 'critical' ? 'bg-red-50' : urgency === 'warning' ? 'bg-yellow-50' : 'bg-green-50'

                return (
                  <div
                    key={provider.id}
                    className={`border-l-4 ${borderColor} ${bgColor} rounded-lg p-6 hover:shadow-lg transition-shadow`}
                  >
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex-1">
                        <h3 className="text-lg font-bold text-gray-900">{provider.name}</h3>
                        <div className="text-sm text-gray-600 mt-1">{provider.specialty}</div>
                      </div>
                      <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                        urgency === 'critical' ? 'bg-red-600 text-white' :
                        urgency === 'warning' ? 'bg-yellow-600 text-white' :
                        'bg-green-600 text-white'
                      }`}>
                        {provider.complianceScore}%
                      </span>
                    </div>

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

                    <button
                      onClick={() => setSelectedProvider(provider.id)}
                      className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium text-sm"
                    >
                      View Full Details
                    </button>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

const meta = {
  title: 'Dashboards/Production Admin Dashboard V2',
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component:
          '👨‍⚕️ **Enhanced Admin Dashboard** - Features list/card view toggle (default: list), advanced multi-column filtering sidebar, sortable columns, and responsive layout.',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta

export default meta

export const Default: StoryObj = {
  render: () => <ProductionAdminDashboardV2 />,
  parameters: {
    docs: {
      description: {
        story: '✨ Enhanced admin dashboard with list view (default), advanced filters in sidebar, and sortable columns.',
      },
    },
  },
}
