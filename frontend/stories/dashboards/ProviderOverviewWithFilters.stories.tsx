/**
 * Provider Overview Dashboard with Advanced Filters
 *
 * Enhanced version with filtering capabilities:
 * - Filter CME activities by state, category, date range
 * - Filter licenses by status, expiration timeline
 * - Filter documents by type, status
 * - Search functionality across all content
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateProviderDashboardData } from '@/lib/mock-data'
import { useState, useMemo } from 'react'

const FilterableProviderDashboard = ({ data }: { data: ReturnType<typeof generateProviderDashboardData> }) => {
  const { user, licenses, cmeActivities, documents, requirements } = data

  // Filter states
  const [selectedState, setSelectedState] = useState<string>('all')
  const [selectedCMECategory, setSelectedCMECategory] = useState<string>('all')
  const [selectedLicenseStatus, setSelectedLicenseStatus] = useState<string>('all')
  const [selectedDocumentType, setSelectedDocumentType] = useState<string>('all')
  const [dateRange, setDateRange] = useState<string>('all') // 'all', '30days', '90days', 'thisYear'
  const [searchQuery, setSearchQuery] = useState<string>('')
  const [activeView, setActiveView] = useState<'overview' | 'cme' | 'licenses' | 'documents'>('overview')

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
      if (searchQuery && !license.license_number.toLowerCase().includes(searchQuery.toLowerCase())) return false
      return true
    })
  }, [licenses, selectedState, selectedLicenseStatus, searchQuery])

  const filteredCMEActivities = useMemo(() => {
    return cmeActivities.filter(activity => {
      // State filter
      if (selectedState !== 'all' && activity.state !== selectedState && activity.state !== null) return false

      // Category filter
      if (selectedCMECategory !== 'all' && activity.category !== selectedCMECategory) return false

      // Date range filter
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

      // Search query
      if (searchQuery && !activity.title.toLowerCase().includes(searchQuery.toLowerCase())) return false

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

  // Calculate metrics based on filtered data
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

  // Clear all filters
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
          <p className="text-gray-600 mt-2">Your credential dashboard with advanced filters</p>
        </div>

        {/* Filter Bar */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center space-x-2">
              <h3 className="font-bold text-lg">Filters</h3>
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
              placeholder="🔍 Search licenses, CME activities, documents..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Filter Controls */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            {/* State Filter */}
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

            {/* CME Category Filter */}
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

            {/* License Status Filter */}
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

            {/* Document Type Filter */}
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

            {/* Date Range Filter */}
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
                { id: 'overview', label: 'Overview', count: null },
                { id: 'licenses', label: 'Licenses', count: filteredLicenses.length },
                { id: 'cme', label: 'CME Activities', count: filteredCMEActivities.length },
                { id: 'documents', label: 'Documents', count: filteredDocuments.length },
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
                  {tab.label}
                  {tab.count !== null && (
                    <span className="ml-2 bg-gray-200 text-gray-700 py-0.5 px-2 rounded-full text-xs">
                      {tab.count}
                    </span>
                  )}
                </button>
              ))}
            </nav>
          </div>
        </div>

        {/* Filtered Metrics Cards */}
        {activeView === 'overview' && (
          <>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
              <div className="bg-white rounded-lg shadow p-6">
                <div className="text-sm text-gray-600 mb-1">Active Licenses</div>
                <div className="text-3xl font-bold text-green-600">{metrics.activeLicenses}</div>
                <div className="text-xs text-gray-500 mt-1">
                  {filteredLicenses.length !== licenses.length && `of ${licenses.length} total`}
                </div>
              </div>

              <div className="bg-white rounded-lg shadow p-6">
                <div className="text-sm text-gray-600 mb-1">Expiring Soon</div>
                <div className="text-3xl font-bold text-yellow-600">{metrics.expiringLicenses}</div>
                <div className="text-xs text-gray-500 mt-1">Within 60 days</div>
              </div>

              <div className="bg-white rounded-lg shadow p-6">
                <div className="text-sm text-gray-600 mb-1">CME Credits</div>
                <div className="text-3xl font-bold text-blue-600">{metrics.totalCredits.toFixed(1)}</div>
                <div className="text-xs text-gray-500 mt-1">
                  {filteredCMEActivities.length} activities
                  {filteredCMEActivities.length !== cmeActivities.length && ` (filtered)`}
                </div>
              </div>

              <div className="bg-white rounded-lg shadow p-6">
                <div className="text-sm text-gray-600 mb-1">Pending Review</div>
                <div className="text-3xl font-bold text-purple-600">{metrics.pendingDocs}</div>
                <div className="text-xs text-gray-500 mt-1">
                  {filteredDocuments.length} documents shown
                </div>
              </div>
            </div>

            {/* Quick Stats */}
            {activeFiltersCount > 0 && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
                <div className="flex items-start">
                  <div className="flex-shrink-0">
                    <svg className="h-5 w-5 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                    </svg>
                  </div>
                  <div className="ml-3 flex-1">
                    <h3 className="text-sm font-medium text-blue-800">Active Filters</h3>
                    <div className="mt-2 text-sm text-blue-700">
                      <ul className="list-disc list-inside space-y-1">
                        {selectedState !== 'all' && <li>State: {selectedState}</li>}
                        {selectedCMECategory !== 'all' && <li>CME Category: {selectedCMECategory}</li>}
                        {selectedLicenseStatus !== 'all' && <li>License Status: {selectedLicenseStatus}</li>}
                        {selectedDocumentType !== 'all' && <li>Document Type: {selectedDocumentType.replace('_', ' ')}</li>}
                        {dateRange !== 'all' && <li>Date Range: {dateRange === '30days' ? 'Last 30 Days' : dateRange === '90days' ? 'Last 90 Days' : 'This Year'}</li>}
                        {searchQuery && <li>Search: "{searchQuery}"</li>}
                      </ul>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </>
        )}

        {/* Licenses View */}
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

        {/* CME Activities View */}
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
                      <div key={activity.id} className="border-l-4 border-blue-500 pl-4 py-2 hover:bg-gray-50 rounded">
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

        {/* Documents View */}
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
                    <div key={doc.id} className="flex items-center justify-between border-b pb-3">
                      <div>
                        <div className="font-medium">{doc.original_filename}</div>
                        <div className="text-sm text-gray-600">
                          {doc.document_type.replace('_', ' ')} •
                          {new Date(doc.uploaded_at).toLocaleDateString()} •
                          Confidence: {(doc.confidence_score * 100).toFixed(0)}%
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
    </div>
  )
}

const meta = {
  title: 'Dashboards/Provider Overview (With Filters)',
  component: FilterableProviderDashboard,
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component:
          '🔍 **Filterable Provider Dashboard** - Advanced filtering system with search, state selection, category filters, date ranges, and tabbed views. Filter across licenses, CME activities, and documents.',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta<typeof FilterableProviderDashboard>

export default meta
type Story = StoryObj<typeof meta>

// Default story
export const Default: Story = {
  args: {
    data: generateProviderDashboardData(),
  },
}

// Story with pre-applied filters
export const FilteredByState: Story = {
  args: {
    data: generateProviderDashboardData(),
  },
  play: async ({ canvasElement }) => {
    // This would auto-select a state filter in an interactive environment
    console.log('Try selecting a state from the State dropdown!')
  },
}

// Large dataset for filter testing
export const LargeDataset: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      // Generate more CME activities for better filtering
      const extraActivities = Array.from({ length: 50 }, (_, i) => ({
        ...data.cmeActivities[i % data.cmeActivities.length],
        id: `extra-${i}`,
        completion_date: new Date(2025, Math.floor(Math.random() * 11), Math.floor(Math.random() * 28) + 1)
          .toISOString()
          .split('T')[0],
      }))
      data.cmeActivities = [...data.cmeActivities, ...extraActivities]
      return data
    })(),
  },
}
