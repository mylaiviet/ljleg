/**
 * Complete Provider Overview Dashboard
 *
 * Combines all features:
 * - Interactive hover tooltips with detailed CME requirements
 * - Advanced filtering (state, category, date range, status)
 * - Drillable/expandable license cards
 * - Tabbed views with filtered counts
 * - Search functionality
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateProviderDashboardData } from '@/lib/mock-data'
import { useState, useMemo } from 'react'

const CompleteProviderDashboard = ({ data }: { data: ReturnType<typeof generateProviderDashboardData> }) => {
  const { user, licenses, cmeActivities, documents, requirements } = data

  // Filter states
  const [selectedState, setSelectedState] = useState<string>('all')
  const [selectedCMECategory, setSelectedCMECategory] = useState<string>('all')
  const [selectedLicenseStatus, setSelectedLicenseStatus] = useState<string>('all')
  const [selectedDocumentType, setSelectedDocumentType] = useState<string>('all')
  const [dateRange, setDateRange] = useState<string>('all')
  const [searchQuery, setSearchQuery] = useState<string>('')
  const [activeView, setActiveView] = useState<'overview' | 'cme' | 'licenses' | 'documents'>('overview')

  // Interactive states
  const [selectedLicense, setSelectedLicense] = useState<string | null>(null)
  const [hoveredCard, setHoveredCard] = useState<string | null>(null)

  // Get unique values for filters
  const states = useMemo(() => ['all', ...new Set(licenses.map(l => l.state))], [licenses])
  const cmeCategories = useMemo(() => ['all', ...new Set(cmeActivities.map(a => a.category))], [cmeActivities])
  const licenseStatuses = useMemo(() => ['all', ...new Set(licenses.map(l => l.status))], [licenses])
  const documentTypes = useMemo(() => ['all', ...new Set(documents.map(d => d.document_type))], [documents])

  // Filtered data
  const filteredLicenses = useMemo(() => {
    return licenses.filter(license => {
      if (selectedState !== 'all' && license.state !== selectedState) return false
      if (selectedLicenseStatus !== 'all' && license.status !== selectedLicenseStatus) return false
      if (searchQuery && !license.license_number.toLowerCase().includes(searchQuery.toLowerCase()) &&
          !license.state.toLowerCase().includes(searchQuery.toLowerCase())) return false
      return true
    })
  }, [licenses, selectedState, selectedLicenseStatus, searchQuery])

  const filteredCMEActivities = useMemo(() => {
    return cmeActivities.filter(activity => {
      if (selectedState !== 'all' && activity.state !== selectedState && activity.state !== null) return false
      if (selectedCMECategory !== 'all' && activity.category !== selectedCMECategory) return false

      const activityDate = new Date(activity.completion_date)
      const now = new Date()
      if (dateRange === '30days') {
        const thirtyDaysAgo = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000)
        if (activityDate < thirtyDaysAgo) return false
      } else if (dateRange === '90days') {
        const ninetyDaysAgo = new Date(now.getTime() - 90 * 24 * 60 * 60 * 1000)
        if (activityDate < ninetyDaysAgo) return false
      } else if (dateRange === 'thisYear') {
        if (activityDate.getFullYear() !== now.getFullYear()) return false
      }

      if (searchQuery && !activity.title.toLowerCase().includes(searchQuery.toLowerCase()) &&
          !activity.category.toLowerCase().includes(searchQuery.toLowerCase())) return false

      return true
    })
  }, [cmeActivities, selectedState, selectedCMECategory, dateRange, searchQuery])

  const filteredDocuments = useMemo(() => {
    return documents.filter(doc => {
      if (selectedDocumentType !== 'all' && doc.document_type !== selectedDocumentType) return false
      if (searchQuery && !doc.original_filename.toLowerCase().includes(searchQuery.toLowerCase())) return false
      return true
    })
  }, [documents, selectedDocumentType, searchQuery])

  // Calculate metrics
  const metrics = useMemo(() => {
    const activeLicenses = filteredLicenses.filter(l => l.status === 'active').length
    const expiringLicenses = filteredLicenses.filter(l => {
      const expDate = new Date(l.expiration_date)
      const daysUntil = Math.floor((expDate.getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
      return daysUntil <= 60 && daysUntil >= 0
    }).length
    const totalCredits = filteredCMEActivities.reduce((sum, a) => sum + a.credits, 0)
    const pendingDocs = filteredDocuments.filter(d => d.document_status === 'review').length

    return { activeLicenses, expiringLicenses, totalCredits, pendingDocs }
  }, [filteredLicenses, filteredCMEActivities, filteredDocuments])

  // CME details by state for tooltips
  const cmeByState = useMemo(() => {
    return filteredLicenses.map(license => {
      const requirement = requirements.find(r => r.state_code === license.state)
      const stateActivities = filteredCMEActivities.filter(a => a.state === license.state || a.state === null)
      const totalCredits = stateActivities.reduce((sum, a) => sum + a.credits, 0)
      const required = requirement?.total_hours_required || 50
      const gap = required - totalCredits

      return {
        state: license.state,
        required,
        earned: totalCredits,
        gap,
        percentage: Math.min((totalCredits / required) * 100, 100),
        renewalPeriod: requirement?.renewal_period_months || 24,
        categoryRequirements: requirement?.content_requirements || [],
      }
    })
  }, [filteredLicenses, filteredCMEActivities, requirements])

  const getLicenseRequirement = (state: string) => {
    return cmeByState.find(c => c.state === state)
  }

  const clearFilters = () => {
    setSelectedState('all')
    setSelectedCMECategory('all')
    setSelectedLicenseStatus('all')
    setSelectedDocumentType('all')
    setDateRange('all')
    setSearchQuery('')
  }

  const activeFiltersCount = [
    selectedState !== 'all',
    selectedCMECategory !== 'all',
    selectedLicenseStatus !== 'all',
    selectedDocumentType !== 'all',
    dateRange !== 'all',
    searchQuery !== '',
  ].filter(Boolean).length

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Welcome back, Dr. {user.last_name}</h1>
          <p className="text-gray-600 mt-2">Interactive credential dashboard with advanced filters</p>
        </div>

        {/* Filter Bar */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center space-x-2">
              <h3 className="font-bold text-lg">🔍 Filters & Search</h3>
              {activeFiltersCount > 0 && (
                <span className="bg-blue-600 text-white text-xs px-2 py-1 rounded-full">
                  {activeFiltersCount} active
                </span>
              )}
            </div>
            {activeFiltersCount > 0 && (
              <button
                onClick={clearFilters}
                className="text-sm text-blue-600 hover:text-blue-800 font-medium"
              >
                Clear all filters
              </button>
            )}
          </div>

          {/* Search Bar */}
          <div className="mb-4">
            <input
              type="text"
              placeholder="🔍 Search across licenses, CME activities, and documents..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Filter Controls */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">State</label>
              <select
                value={selectedState}
                onChange={(e) => setSelectedState(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              >
                {states.map(state => (
                  <option key={state} value={state}>
                    {state === 'all' ? 'All States' : state}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">CME Category</label>
              <select
                value={selectedCMECategory}
                onChange={(e) => setSelectedCMECategory(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              >
                {cmeCategories.map(cat => (
                  <option key={cat} value={cat}>
                    {cat === 'all' ? 'All Categories' : cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">License Status</label>
              <select
                value={selectedLicenseStatus}
                onChange={(e) => setSelectedLicenseStatus(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              >
                {licenseStatuses.map(status => (
                  <option key={status} value={status}>
                    {status === 'all' ? 'All Statuses' : status.toUpperCase()}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Document Type</label>
              <select
                value={selectedDocumentType}
                onChange={(e) => setSelectedDocumentType(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              >
                {documentTypes.map(type => (
                  <option key={type} value={type}>
                    {type === 'all' ? 'All Types' : type.replace('_', ' ')}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Date Range</label>
              <select
                value={dateRange}
                onChange={(e) => setDateRange(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
              >
                <option value="all">All Time</option>
                <option value="30days">Last 30 Days</option>
                <option value="90days">Last 90 Days</option>
                <option value="thisYear">This Year</option>
              </select>
            </div>
          </div>
        </div>

        {/* View Tabs */}
        <div className="bg-white rounded-lg shadow mb-6">
          <div className="border-b border-gray-200">
            <nav className="flex space-x-8 px-6" aria-label="Tabs">
              {[
                { id: 'overview', label: 'Overview', icon: '📊' },
                { id: 'licenses', label: 'Licenses', icon: '📜', count: filteredLicenses.length },
                { id: 'cme', label: 'CME Activities', icon: '🎓', count: filteredCMEActivities.length },
                { id: 'documents', label: 'Documents', icon: '📄', count: filteredDocuments.length },
              ].map(tab => (
                <button
                  key={tab.id}
                  onClick={() => setActiveView(tab.id as any)}
                  className={`py-4 px-1 border-b-2 font-medium text-sm ${
                    activeView === tab.id
                      ? 'border-blue-600 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <span className="mr-2">{tab.icon}</span>
                  {tab.label}
                  {tab.count !== undefined && (
                    <span className={`ml-2 py-0.5 px-2 rounded-full text-xs ${
                      activeView === tab.id ? 'bg-blue-100 text-blue-700' : 'bg-gray-200 text-gray-700'
                    }`}>
                      {tab.count}
                    </span>
                  )}
                </button>
              ))}
            </nav>
          </div>
        </div>

        {activeView === 'overview' && (
          <>
            {/* Interactive Metric Cards with Hover Tooltips */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
              {/* Active Licenses Card */}
              <div
                className="bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-all relative"
                onMouseEnter={() => setHoveredCard('active-licenses')}
                onMouseLeave={() => setHoveredCard(null)}
              >
                <div className="text-sm text-gray-600 mb-1">Active Licenses</div>
                <div className="text-3xl font-bold text-green-600">{metrics.activeLicenses}</div>
                {filteredLicenses.length !== licenses.length && (
                  <div className="text-xs text-gray-500 mt-1">of {licenses.length} total</div>
                )}

                {hoveredCard === 'active-licenses' && metrics.activeLicenses > 0 && (
                  <div className="absolute z-10 top-full left-0 mt-2 w-72 bg-gray-900 text-white text-sm rounded-lg shadow-lg p-4">
                    <div className="font-bold mb-2">Active License States:</div>
                    <ul className="space-y-1">
                      {filteredLicenses.filter(l => l.status === 'active').map(l => (
                        <li key={l.id} className="flex justify-between">
                          <span>{l.state} - {l.license_type}</span>
                          <span className="text-green-400">✓ Active</span>
                        </li>
                      ))}
                    </ul>
                    <div className="text-xs text-gray-400 mt-2">💡 Hover for details • Click cards to drill down</div>
                  </div>
                )}
              </div>

              {/* Expiring Soon Card */}
              <div
                className="bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-all relative"
                onMouseEnter={() => setHoveredCard('expiring')}
                onMouseLeave={() => setHoveredCard(null)}
              >
                <div className="text-sm text-gray-600 mb-1">Expiring Soon</div>
                <div className="text-3xl font-bold text-yellow-600">{metrics.expiringLicenses}</div>
                <div className="text-xs text-gray-500 mt-1">Within 60 days</div>

                {hoveredCard === 'expiring' && metrics.expiringLicenses > 0 && (
                  <div className="absolute z-10 top-full left-0 mt-2 w-80 bg-gray-900 text-white text-sm rounded-lg shadow-lg p-4">
                    <div className="font-bold mb-2">⚠️ Action Required:</div>
                    <ul className="space-y-2">
                      {filteredLicenses
                        .filter(l => {
                          const daysUntil = Math.floor((new Date(l.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
                          return daysUntil <= 60 && daysUntil >= 0
                        })
                        .map(l => {
                          const daysUntil = Math.floor((new Date(l.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
                          return (
                            <li key={l.id} className="border-l-2 border-yellow-500 pl-2">
                              <div className="font-semibold">{l.state} - {l.license_type}</div>
                              <div className="text-yellow-300">Expires in {daysUntil} days</div>
                            </li>
                          )
                        })}
                    </ul>
                  </div>
                )}
              </div>

              {/* CME Credits Card with State-by-State Breakdown */}
              <div
                className="bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-all relative"
                onMouseEnter={() => setHoveredCard('cme')}
                onMouseLeave={() => setHoveredCard(null)}
              >
                <div className="text-sm text-gray-600 mb-1">CME Credits</div>
                <div className="text-3xl font-bold text-blue-600">{metrics.totalCredits.toFixed(1)}</div>
                <div className="text-xs text-gray-500 mt-1">
                  {filteredCMEActivities.length} activities
                  {filteredCMEActivities.length !== cmeActivities.length && ' (filtered)'}
                </div>

                {hoveredCard === 'cme' && cmeByState.length > 0 && (
                  <div className="absolute z-10 top-full left-0 mt-2 w-96 bg-gray-900 text-white text-sm rounded-lg shadow-lg p-4 max-h-96 overflow-y-auto">
                    <div className="font-bold mb-3">📊 CME Requirements by State:</div>
                    <div className="space-y-3">
                      {cmeByState.map(state => (
                        <div key={state.state} className="border-l-2 border-blue-500 pl-3">
                          <div className="flex justify-between items-start mb-1">
                            <span className="font-semibold">{state.state}</span>
                            <span className={state.gap <= 0 ? 'text-green-400' : 'text-yellow-400'}>
                              {state.earned.toFixed(1)} / {state.required} hrs
                            </span>
                          </div>
                          <div className="w-full bg-gray-700 rounded-full h-1.5 mb-1">
                            <div
                              className={`h-1.5 rounded-full ${state.gap <= 0 ? 'bg-green-500' : 'bg-yellow-500'}`}
                              style={{ width: `${state.percentage}%` }}
                            />
                          </div>
                          <div className="text-xs text-gray-400">
                            {state.gap > 0 ? `Need ${state.gap.toFixed(1)} more` : `${Math.abs(state.gap).toFixed(1)} surplus`}
                            {' • '}{state.renewalPeriod / 12} yr cycle
                          </div>
                          {state.categoryRequirements.length > 0 && (
                            <div className="text-xs text-yellow-300 mt-1">
                              ⚠️ {state.categoryRequirements[0].topic_category.replace(/_/g, ' ')}: {state.categoryRequirements[0].hours_required} hrs
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                    <div className="text-xs text-gray-400 mt-3 pt-2 border-t border-gray-700">
                      💡 Filter by state to see specific requirements
                    </div>
                  </div>
                )}
              </div>

              {/* Pending Review Card */}
              <div
                className="bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-all relative"
                onMouseEnter={() => setHoveredCard('pending')}
                onMouseLeave={() => setHoveredCard(null)}
              >
                <div className="text-sm text-gray-600 mb-1">Pending Review</div>
                <div className="text-3xl font-bold text-purple-600">{metrics.pendingDocs}</div>
                <div className="text-xs text-gray-500 mt-1">documents</div>

                {hoveredCard === 'pending' && metrics.pendingDocs > 0 && (
                  <div className="absolute z-10 top-full left-0 mt-2 w-80 bg-gray-900 text-white text-sm rounded-lg shadow-lg p-4">
                    <div className="font-bold mb-2">📄 Documents Awaiting Review:</div>
                    <ul className="space-y-2">
                      {filteredDocuments
                        .filter(d => d.document_status === 'review')
                        .slice(0, 5)
                        .map(doc => (
                          <li key={doc.id} className="border-l-2 border-purple-500 pl-2">
                            <div className="font-semibold truncate">{doc.original_filename}</div>
                            <div className="text-gray-400 text-xs">
                              {doc.document_type.replace('_', ' ')} • AI: {(doc.confidence_score * 100).toFixed(0)}%
                            </div>
                          </li>
                        ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>

            {/* Active Filters Info Box */}
            {activeFiltersCount > 0 && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
                <div className="flex items-start">
                  <svg className="h-5 w-5 text-blue-600 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                  </svg>
                  <div className="ml-3 flex-1">
                    <h3 className="text-sm font-medium text-blue-800">🔍 Active Filters Applied</h3>
                    <div className="mt-2 text-sm text-blue-700 flex flex-wrap gap-2">
                      {selectedState !== 'all' && (
                        <span className="bg-blue-200 px-2 py-1 rounded">State: {selectedState}</span>
                      )}
                      {selectedCMECategory !== 'all' && (
                        <span className="bg-blue-200 px-2 py-1 rounded">Category: {selectedCMECategory}</span>
                      )}
                      {selectedLicenseStatus !== 'all' && (
                        <span className="bg-blue-200 px-2 py-1 rounded">Status: {selectedLicenseStatus}</span>
                      )}
                      {selectedDocumentType !== 'all' && (
                        <span className="bg-blue-200 px-2 py-1 rounded">Doc Type: {selectedDocumentType.replace('_', ' ')}</span>
                      )}
                      {dateRange !== 'all' && (
                        <span className="bg-blue-200 px-2 py-1 rounded">
                          Date: {dateRange === '30days' ? 'Last 30 Days' : dateRange === '90days' ? 'Last 90 Days' : 'This Year'}
                        </span>
                      )}
                      {searchQuery && (
                        <span className="bg-blue-200 px-2 py-1 rounded">Search: "{searchQuery}"</span>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Clickable/Expandable License Cards */}
            <div className="bg-white rounded-lg shadow mb-8">
              <div className="p-6 border-b">
                <h2 className="text-xl font-bold text-gray-900">
                  Your Licenses
                  {filteredLicenses.length !== licenses.length && ` (${filteredLicenses.length} of ${licenses.length})`}
                </h2>
                <p className="text-sm text-gray-600 mt-1">Click any license to view CME requirements and compliance status</p>
              </div>
              <div className="p-6">
                {filteredLicenses.length === 0 ? (
                  <div className="text-center py-12 text-gray-500">
                    No licenses match your filters. Try adjusting the filters above.
                  </div>
                ) : (
                  <div className="space-y-4">
                    {filteredLicenses.map(license => {
                      const expDate = new Date(license.expiration_date)
                      const daysUntil = Math.floor((expDate.getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
                      const urgency = daysUntil < 30 ? 'red' : daysUntil < 90 ? 'yellow' : 'green'
                      const urgencyColors = {
                        red: 'bg-red-100 text-red-800 border-red-300 hover:bg-red-200',
                        yellow: 'bg-yellow-100 text-yellow-800 border-yellow-300 hover:bg-yellow-200',
                        green: 'bg-green-100 text-green-800 border-green-300 hover:bg-green-200',
                      }

                      const cmeReq = getLicenseRequirement(license.state)

                      return (
                        <div key={license.id} className="relative">
                          <div
                            className={`border-l-4 p-4 rounded cursor-pointer transition-all ${urgencyColors[urgency]}`}
                            onClick={() => setSelectedLicense(selectedLicense === license.id ? null : license.id)}
                          >
                            <div className="flex justify-between items-start">
                              <div className="flex-1">
                                <div className="font-semibold text-lg">{license.state} - {license.license_type}</div>
                                <div className="text-sm mt-1">License #{license.license_number}</div>
                                <div className="text-sm mt-1">
                                  Expires: {expDate.toLocaleDateString()} ({daysUntil} days)
                                </div>
                              </div>
                              <div className="flex flex-col items-end">
                                <div className="text-sm font-medium uppercase">{license.status}</div>
                                <div className="text-xs text-gray-600 mt-1">
                                  {selectedLicense === license.id ? '▲ Collapse' : '▼ Expand for CME details'}
                                </div>
                              </div>
                            </div>

                            {/* Expanded CME Requirements Section */}
                            {selectedLicense === license.id && cmeReq && (
                              <div className="mt-4 pt-4 border-t border-gray-300 animate-fadeIn">
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                  {/* Left: CME Status */}
                                  <div>
                                    <h3 className="font-bold text-base mb-3">📊 CME Compliance Status</h3>
                                    <div className="space-y-2">
                                      <div className="flex justify-between">
                                        <span className="text-sm">Required:</span>
                                        <span className="font-semibold">{cmeReq.required} hours</span>
                                      </div>
                                      <div className="flex justify-between">
                                        <span className="text-sm">Earned:</span>
                                        <span className="font-semibold">{cmeReq.earned.toFixed(1)} hours</span>
                                      </div>
                                      <div className="flex justify-between">
                                        <span className="text-sm">Gap:</span>
                                        <span className={`font-bold ${cmeReq.gap > 0 ? 'text-red-700' : 'text-green-700'}`}>
                                          {cmeReq.gap > 0 ? `-${cmeReq.gap.toFixed(1)}` : `+${Math.abs(cmeReq.gap).toFixed(1)}`} hours
                                        </span>
                                      </div>
                                      <div className="w-full bg-gray-300 rounded-full h-3 mt-2">
                                        <div
                                          className={`h-3 rounded-full ${cmeReq.gap <= 0 ? 'bg-green-600' : 'bg-yellow-600'}`}
                                          style={{ width: `${cmeReq.percentage}%` }}
                                        />
                                      </div>
                                      <div className="text-xs text-gray-700 mt-1">
                                        {cmeReq.percentage.toFixed(0)}% complete • {cmeReq.renewalPeriod / 12} year cycle
                                      </div>
                                    </div>
                                  </div>

                                  {/* Right: Special Requirements */}
                                  <div>
                                    <h3 className="font-bold text-base mb-3">⚠️ Special Requirements</h3>
                                    {cmeReq.categoryRequirements.length > 0 ? (
                                      <div className="space-y-2">
                                        {cmeReq.categoryRequirements.map((req, idx) => (
                                          <div key={idx} className="text-sm border-l-2 border-blue-600 pl-2">
                                            <div className="font-semibold">{req.topic_category.replace(/_/g, ' ')}</div>
                                            <div className="text-xs text-gray-700">
                                              {req.hours_required} hours • {req.requirement_type.replace(/_/g, ' ')}
                                            </div>
                                          </div>
                                        ))}
                                      </div>
                                    ) : (
                                      <div className="text-sm text-gray-600">✓ No special topic requirements</div>
                                    )}

                                    <button
                                      onClick={(e) => {
                                        e.stopPropagation()
                                        alert(`Filter CME activities for ${license.state}`)
                                      }}
                                      className="mt-4 w-full bg-blue-600 text-white px-4 py-2 rounded text-sm font-medium hover:bg-blue-700 transition-colors"
                                    >
                                      View {license.state} CME Activities →
                                    </button>
                                  </div>
                                </div>
                              </div>
                            )}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>
            </div>
          </>
        )}

        {/* Licenses Tab */}
        {activeView === 'licenses' && (
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b">
              <h2 className="text-xl font-bold text-gray-900">
                Licenses {filteredLicenses.length !== licenses.length && `(${filteredLicenses.length} of ${licenses.length})`}
              </h2>
            </div>
            <div className="p-6">
              {filteredLicenses.length === 0 ? (
                <div className="text-center py-12 text-gray-500">
                  No licenses match your filters
                </div>
              ) : (
                <div className="space-y-4">
                  {filteredLicenses.map(license => {
                    const expDate = new Date(license.expiration_date)
                    const daysUntil = Math.floor((expDate.getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
                    const urgency = daysUntil < 30 ? 'red' : daysUntil < 90 ? 'yellow' : 'green'
                    const colors = {
                      red: 'bg-red-100 border-red-300 text-red-800',
                      yellow: 'bg-yellow-100 border-yellow-300 text-yellow-800',
                      green: 'bg-green-100 border-green-300 text-green-800',
                    }

                    return (
                      <div key={license.id} className={`border-l-4 p-4 rounded ${colors[urgency]}`}>
                        <div className="flex justify-between">
                          <div>
                            <div className="font-semibold text-lg">{license.state} - {license.license_type}</div>
                            <div className="text-sm mt-1">License #{license.license_number}</div>
                            <div className="text-sm mt-1">Expires: {expDate.toLocaleDateString()} ({daysUntil} days)</div>
                          </div>
                          <div className="text-sm font-medium uppercase">{license.status}</div>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          </div>
        )}

        {/* CME Activities Tab */}
        {activeView === 'cme' && (
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b">
              <div className="flex justify-between items-center">
                <h2 className="text-xl font-bold text-gray-900">
                  CME Activities {filteredCMEActivities.length !== cmeActivities.length && `(${filteredCMEActivities.length} of ${cmeActivities.length})`}
                </h2>
                <div className="text-2xl font-bold text-blue-600">
                  {metrics.totalCredits.toFixed(1)} credits
                </div>
              </div>
            </div>
            <div className="p-6">
              {filteredCMEActivities.length === 0 ? (
                <div className="text-center py-12 text-gray-500">
                  No CME activities match your filters
                </div>
              ) : (
                <div className="space-y-3">
                  {filteredCMEActivities
                    .sort((a, b) => new Date(b.completion_date).getTime() - new Date(a.completion_date).getTime())
                    .map(activity => (
                      <div key={activity.id} className="border-l-4 border-blue-500 pl-4 py-2 hover:bg-gray-50 rounded transition-colors">
                        <div className="flex justify-between items-start">
                          <div className="flex-1">
                            <div className="font-medium">{activity.title}</div>
                            <div className="text-sm text-gray-600 mt-1">
                              {activity.provider} • {activity.category}
                              {activity.state && ` • ${activity.state}`}
                            </div>
                            <div className="text-xs text-gray-500 mt-1">
                              {new Date(activity.completion_date).toLocaleDateString()}
                            </div>
                          </div>
                          <div className="text-right ml-4">
                            <div className="text-xl font-bold text-blue-600">{activity.credits.toFixed(1)}</div>
                            <div className="text-xs text-gray-500">credits</div>
                          </div>
                        </div>
                      </div>
                    ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Documents Tab */}
        {activeView === 'documents' && (
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b">
              <h2 className="text-xl font-bold text-gray-900">
                Documents {filteredDocuments.length !== documents.length && `(${filteredDocuments.length} of ${documents.length})`}
              </h2>
            </div>
            <div className="p-6">
              {filteredDocuments.length === 0 ? (
                <div className="text-center py-12 text-gray-500">
                  No documents match your filters
                </div>
              ) : (
                <div className="space-y-3">
                  {filteredDocuments.map(doc => (
                    <div key={doc.id} className="flex items-center justify-between border-b pb-3 hover:bg-gray-50 px-2 -mx-2 rounded transition-colors">
                      <div>
                        <div className="font-medium">{doc.original_filename}</div>
                        <div className="text-sm text-gray-600">
                          {doc.document_type.replace('_', ' ')} •
                          {new Date(doc.uploaded_at).toLocaleDateString()} •
                          AI Confidence: {(doc.confidence_score * 100).toFixed(0)}%
                        </div>
                      </div>
                      <div className="text-sm font-medium text-blue-600 uppercase">
                        {doc.document_status}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      <style jsx>{`
        @keyframes fadeIn {
          from {
            opacity: 0;
            transform: translateY(-10px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        .animate-fadeIn {
          animation: fadeIn 0.3s ease-in-out;
        }
      `}</style>
    </div>
  )
}

const meta = {
  title: 'Dashboards/Provider Overview (Complete)',
  component: CompleteProviderDashboard,
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component:
          '🎯 **Complete Interactive Dashboard** - Combines ALL features: hover tooltips with detailed CME breakdowns, advanced filtering (state, category, date, status), drillable/expandable license cards, tabbed views, and real-time search. The ultimate credential management experience!',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta<typeof CompleteProviderDashboard>

export default meta
type Story = StoryObj<typeof meta>

// Default story
export const Default: Story = {
  args: {
    data: generateProviderDashboardData(),
  },
}

// Urgent actions scenario
export const WithUrgentActions: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      data.licenses = data.licenses.map((l, i) => ({
        ...l,
        expiration_date: new Date(Date.now() + (i === 0 ? 25 : 55) * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      }))
      data.cmeActivities = data.cmeActivities.slice(0, 20)
      return data
    })(),
  },
}

// Fully compliant
export const FullyCompliant: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      data.cmeActivities = data.cmeActivities.map(a => ({
        ...a,
        credits: a.credits * 1.5,
      }))
      return data
    })(),
  },
}
