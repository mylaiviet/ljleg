/**
 * PRODUCTION Provider Priority Dashboard V2
 *
 * Enhanced with:
 * - LIST VIEW AS DEFAULT (sortable table with all data visible)
 * - CARD VIEW TOGGLE (original beautiful card design)
 * - HORIZONTAL FILTER SIDEBAR (300px, multi-column filtering)
 * - ADVANCED FILTERING:
 *   - Search by state name
 *   - License status (expired, expiring, good)
 *   - CME compliance (deficit, partial, complete)
 *   - License type multi-select
 *   - Days until expiration range
 *   - CME progress percentage range
 *
 * Design Principles:
 * - List view for efficiency (see all states at once)
 * - Card view for visual scanning (urgency colors)
 * - Powerful filtering (find specific states quickly)
 * - Sortable columns (click to sort)
 *
 * @author Claude Code
 * @session Continuation from MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateProviderDashboardData } from '@/lib/mock-data'
import { useMemo, useState } from 'react'

type ViewMode = 'list' | 'card'
type SortField = 'state' | 'licenseExpiration' | 'cmeProgress' | 'urgency'
type SortOrder = 'asc' | 'desc'

interface Filters {
  searchQuery: string
  selectedStates: string[] // NEW: Multi-select state filter
  licenseStatus: 'all' | 'expired' | 'expiring' | 'good' // expiring = < 90 days
  cmeCompliance: 'all' | 'deficit' | 'partial' | 'complete' // deficit = < 75%, partial = 75-99%, complete = 100%+
  licenseTypes: string[] // MD, DO, NP, PA
  minDaysUntilExpiration: number
  maxDaysUntilExpiration: number
  minCMEProgress: number // 0-100 percentage
  maxCMEProgress: number // 0-100 percentage
}

function ProductionProviderDashboardV2() {
  const data = generateProviderDashboardData()
  const { user, licenses, cmeActivities, documents, requirements } = data

  // View and sort state
  const [viewMode, setViewMode] = useState<ViewMode>('list') // LIST AS DEFAULT
  const [sortField, setSortField] = useState<SortField>('urgency')
  const [sortOrder, setSortOrder] = useState<SortOrder>('asc')
  const [expandedState, setExpandedState] = useState<string | null>(null)

  // Collapsible filter sections state
  const [expandedFilters, setExpandedFilters] = useState({
    states: false,
    licenseStatus: false,
    cmeCompliance: false,
    licenseTypes: false,
    daysUntilExpiration: false,
    cmeProgress: false
  })

  // Filter state
  const [filters, setFilters] = useState<Filters>({
    searchQuery: '',
    selectedStates: [],
    licenseStatus: 'all',
    cmeCompliance: 'all',
    licenseTypes: [],
    minDaysUntilExpiration: 0,
    maxDaysUntilExpiration: 365,
    minCMEProgress: 0,
    maxCMEProgress: 100
  })

  // Get unique states for filter
  const uniqueStates = useMemo(() => {
    return Array.from(new Set(licenses.map(l => l.state))).sort()
  }, [licenses])

  // Get unique license types for filter
  const uniqueLicenseTypes = useMemo(() => {
    return Array.from(new Set(licenses.map(l => l.license_type))).sort()
  }, [licenses])

  // Calculate state data with urgency and CME info
  const stateData = useMemo(() => {
    return licenses.map(license => {
      const cmeReq = requirements.find(r => r.state === license.state)
      const daysUntilExpiration = Math.floor(
        (new Date(license.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
      )

      const cmeProgress = cmeReq ? (cmeReq.earned / cmeReq.required) * 100 : 0
      const urgencyScore =
        daysUntilExpiration < 30 ? 3 : // critical
        daysUntilExpiration < 90 ? 2 : // warning
        1 // good

      const licenseStatus =
        daysUntilExpiration < 0 ? 'expired' :
        daysUntilExpiration < 90 ? 'expiring' :
        'good'

      const cmeCompliance =
        cmeProgress < 75 ? 'deficit' :
        cmeProgress < 100 ? 'partial' :
        'complete'

      return {
        license,
        cmeReq,
        daysUntilExpiration,
        cmeProgress,
        urgencyScore,
        licenseStatus,
        cmeCompliance
      }
    })
  }, [licenses, requirements])

  // Apply filters
  const filteredStates = useMemo(() => {
    let filtered = [...stateData]

    // Search by state name
    if (filters.searchQuery) {
      const query = filters.searchQuery.toLowerCase()
      filtered = filtered.filter(s => s.license.state.toLowerCase().includes(query))
    }

    // State multi-select filter
    if (filters.selectedStates.length > 0) {
      filtered = filtered.filter(s => filters.selectedStates.includes(s.license.state))
    }

    // License status filter
    if (filters.licenseStatus !== 'all') {
      filtered = filtered.filter(s => s.licenseStatus === filters.licenseStatus)
    }

    // CME compliance filter
    if (filters.cmeCompliance !== 'all') {
      filtered = filtered.filter(s => s.cmeCompliance === filters.cmeCompliance)
    }

    // License type filter
    if (filters.licenseTypes.length > 0) {
      filtered = filtered.filter(s => filters.licenseTypes.includes(s.license.license_type))
    }

    // Days until expiration range
    filtered = filtered.filter(s =>
      s.daysUntilExpiration >= filters.minDaysUntilExpiration &&
      s.daysUntilExpiration <= filters.maxDaysUntilExpiration
    )

    // CME progress range
    filtered = filtered.filter(s =>
      s.cmeProgress >= filters.minCMEProgress &&
      s.cmeProgress <= filters.maxCMEProgress
    )

    return filtered
  }, [stateData, filters])

  // Apply sorting
  const sortedStates = useMemo(() => {
    const sorted = [...filteredStates]
    sorted.sort((a, b) => {
      let compareA: any, compareB: any

      switch (sortField) {
        case 'state':
          compareA = a.license.state
          compareB = b.license.state
          break
        case 'licenseExpiration':
          compareA = a.daysUntilExpiration
          compareB = b.daysUntilExpiration
          break
        case 'cmeProgress':
          compareA = a.cmeProgress
          compareB = b.cmeProgress
          break
        case 'urgency':
          compareA = a.urgencyScore
          compareB = b.urgencyScore
          break
      }

      if (typeof compareA === 'string') {
        return sortOrder === 'asc'
          ? compareA.localeCompare(compareB)
          : compareB.localeCompare(compareA)
      }

      return sortOrder === 'asc' ? compareA - compareB : compareB - compareA
    })

    return sorted
  }, [filteredStates, sortField, sortOrder])

  // Calculate summary stats
  const summaryStats = useMemo(() => {
    const critical = stateData.filter(s => s.urgencyScore === 3).length
    const warning = stateData.filter(s => s.urgencyScore === 2).length
    const good = stateData.filter(s => s.urgencyScore === 1).length
    const avgCMEProgress = stateData.reduce((sum, s) => sum + s.cmeProgress, 0) / stateData.length

    return { critical, warning, good, avgCMEProgress }
  }, [stateData])

  // Calculate active filter count
  const activeFilterCount = useMemo(() => {
    let count = 0
    if (filters.searchQuery) count++
    if (filters.selectedStates.length > 0) count++
    if (filters.licenseStatus !== 'all') count++
    if (filters.cmeCompliance !== 'all') count++
    if (filters.licenseTypes.length > 0) count++
    if (filters.minDaysUntilExpiration > 0 || filters.maxDaysUntilExpiration < 365) count++
    if (filters.minCMEProgress > 0 || filters.maxCMEProgress < 100) count++
    return count
  }, [filters])

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')
    } else {
      setSortField(field)
      setSortOrder('asc')
    }
  }

  const clearFilters = () => {
    setFilters({
      searchQuery: '',
      selectedStates: [],
      licenseStatus: 'all',
      cmeCompliance: 'all',
      licenseTypes: [],
      minDaysUntilExpiration: 0,
      maxDaysUntilExpiration: 365,
      minCMEProgress: 0,
      maxCMEProgress: 100
    })
  }

  const toggleState = (state: string) => {
    setFilters(prev => ({
      ...prev,
      selectedStates: prev.selectedStates.includes(state)
        ? prev.selectedStates.filter(s => s !== state)
        : [...prev.selectedStates, state]
    }))
  }

  const toggleLicenseType = (type: string) => {
    setFilters(prev => ({
      ...prev,
      licenseTypes: prev.licenseTypes.includes(type)
        ? prev.licenseTypes.filter(t => t !== type)
        : [...prev.licenseTypes, type]
    }))
  }

  const toggleFilterSection = (section: keyof typeof expandedFilters) => {
    setExpandedFilters(prev => ({
      ...prev,
      [section]: !prev[section]
    }))
  }

  const handleSearchChange = (value: string) => {
    setFilters({ ...filters, searchQuery: value })

    // Auto-expand all filter sections when user starts typing
    if (value.length > 0 && !Object.values(expandedFilters).some(v => v)) {
      setExpandedFilters({
        states: true,
        licenseStatus: true,
        cmeCompliance: true,
        licenseTypes: true,
        daysUntilExpiration: true,
        cmeProgress: true
      })
    }
  }

  const SortIcon = ({ field }: { field: SortField }) => {
    if (sortField !== field) {
      return <span className="text-gray-400">⇅</span>
    }
    return <span className="text-blue-600">{sortOrder === 'asc' ? '↑' : '↓'}</span>
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header - Baby Blue with Dark Teal Highlights */}
      <div className="bg-sky-100 shadow-md border-b-4 border-teal-700">
        <div className="max-w-7xl mx-auto px-8 py-6">
          <h1 className="text-3xl font-bold text-teal-900">Welcome, Dr. {user.last_name}</h1>
          <p className="text-teal-700 mt-1">Your Credential Dashboard</p>
        </div>
      </div>

      <div className="flex">
        {/* HORIZONTAL FILTER SIDEBAR */}
        <div className="w-80 bg-white border-r border-gray-200 p-6 overflow-y-auto h-screen sticky top-0">
          <div className="mb-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-gray-900">Filters</h2>
              {activeFilterCount > 0 && (
                <button
                  onClick={clearFilters}
                  className="text-sm text-blue-600 hover:text-blue-700 font-medium"
                >
                  Clear All ({activeFilterCount})
                </button>
              )}
            </div>

            {/* Search */}
            <div className="mb-6">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Search State
              </label>
              <input
                type="text"
                placeholder="Search by state name..."
                value={filters.searchQuery}
                onChange={(e) => handleSearchChange(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            {/* State Filter - Collapsible Multi-Select */}
            <div className="mb-4">
              <button
                onClick={() => toggleFilterSection('states')}
                className="w-full px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-left text-sm font-medium text-gray-700 transition-colors flex items-center justify-between"
              >
                <span>Filter by State {filters.selectedStates.length > 0 && `(${filters.selectedStates.length})`}</span>
              </button>
              {expandedFilters.states && (
                <div className="mt-2 space-y-2 max-h-48 overflow-y-auto border border-gray-200 rounded-lg p-3">
                  {uniqueStates.map(state => (
                    <label key={state} className="flex items-center space-x-2 cursor-pointer hover:bg-gray-50 p-1 rounded">
                      <input
                        type="checkbox"
                        checked={filters.selectedStates.includes(state)}
                        onChange={() => toggleState(state)}
                        className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                      />
                      <span className="text-sm text-gray-700">{state}</span>
                    </label>
                  ))}
                </div>
              )}
            </div>

            {/* License Status Filter - Collapsible */}
            <div className="mb-4">
              <button
                onClick={() => toggleFilterSection('licenseStatus')}
                className="w-full px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-left text-sm font-medium text-gray-700 transition-colors"
              >
                <span>License Status</span>
              </button>
              {expandedFilters.licenseStatus && (
                <select
                  value={filters.licenseStatus}
                  onChange={(e) => setFilters({ ...filters, licenseStatus: e.target.value as any })}
                  className="w-full mt-2 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                >
                  <option value="all">All Licenses</option>
                  <option value="expired">🔴 Expired</option>
                  <option value="expiring">⚠️ Expiring Soon (&lt; 90d)</option>
                  <option value="good">✅ Good (&gt; 90d)</option>
                </select>
              )}
            </div>

            {/* CME Compliance Filter - Collapsible */}
            <div className="mb-4">
              <button
                onClick={() => toggleFilterSection('cmeCompliance')}
                className="w-full px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-left text-sm font-medium text-gray-700 transition-colors"
              >
                <span>CME Compliance</span>
              </button>
              {expandedFilters.cmeCompliance && (
                <select
                  value={filters.cmeCompliance}
                  onChange={(e) => setFilters({ ...filters, cmeCompliance: e.target.value as any })}
                  className="w-full mt-2 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                >
                  <option value="all">All CME Status</option>
                  <option value="deficit">🔴 Deficit (&lt; 75%)</option>
                  <option value="partial">⚠️ Partial (75-99%)</option>
                  <option value="complete">✅ Complete (100%+)</option>
                </select>
              )}
            </div>

            {/* License Type Multi-Select - Collapsible */}
            <div className="mb-4">
              <button
                onClick={() => toggleFilterSection('licenseTypes')}
                className="w-full px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-left text-sm font-medium text-gray-700 transition-colors"
              >
                <span>License Type {filters.licenseTypes.length > 0 && `(${filters.licenseTypes.length})`}</span>
              </button>
              {expandedFilters.licenseTypes && (
                <div className="mt-2 space-y-2 border border-gray-200 rounded-lg p-3">
                  {uniqueLicenseTypes.map(type => (
                    <label key={type} className="flex items-center space-x-2 cursor-pointer hover:bg-gray-50 p-1 rounded">
                      <input
                        type="checkbox"
                        checked={filters.licenseTypes.includes(type)}
                        onChange={() => toggleLicenseType(type)}
                        className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                      />
                      <span className="text-sm text-gray-700">{type}</span>
                    </label>
                  ))}
                </div>
              )}
            </div>

            {/* Days Until Expiration Range - Collapsible */}
            <div className="mb-4">
              <button
                onClick={() => toggleFilterSection('daysUntilExpiration')}
                className="w-full px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-left text-sm font-medium text-gray-700 transition-colors"
              >
                <span>Days Until Expiration</span>
              </button>
              {expandedFilters.daysUntilExpiration && (
                <div className="mt-2 space-y-3 border border-gray-200 rounded-lg p-3">
                  <div className="flex items-center space-x-2">
                    <span className="text-xs text-gray-600">Min:</span>
                    <input
                      type="range"
                      min="0"
                      max="365"
                      value={filters.minDaysUntilExpiration}
                      onChange={(e) => setFilters({ ...filters, minDaysUntilExpiration: parseInt(e.target.value) })}
                      className="flex-1"
                    />
                    <span className="text-xs font-medium text-gray-900 w-8">{filters.minDaysUntilExpiration}</span>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className="text-xs text-gray-600">Max:</span>
                    <input
                      type="range"
                      min="0"
                      max="365"
                      value={filters.maxDaysUntilExpiration}
                      onChange={(e) => setFilters({ ...filters, maxDaysUntilExpiration: parseInt(e.target.value) })}
                      className="flex-1"
                    />
                    <span className="text-xs font-medium text-gray-900 w-8">{filters.maxDaysUntilExpiration}</span>
                  </div>
                </div>
              )}
            </div>

            {/* CME Progress Range - Collapsible */}
            <div className="mb-6">
              <button
                onClick={() => toggleFilterSection('cmeProgress')}
                className="w-full px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-left text-sm font-medium text-gray-700 transition-colors"
              >
                <span>CME Progress (%)</span>
              </button>
              {expandedFilters.cmeProgress && (
                <div className="mt-2 space-y-3 border border-gray-200 rounded-lg p-3">
                  <div className="flex items-center space-x-2">
                    <span className="text-xs text-gray-600">Min:</span>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={filters.minCMEProgress}
                      onChange={(e) => setFilters({ ...filters, minCMEProgress: parseInt(e.target.value) })}
                      className="flex-1"
                    />
                    <span className="text-xs font-medium text-gray-900 w-8">{filters.minCMEProgress}%</span>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className="text-xs text-gray-600">Max:</span>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={filters.maxCMEProgress}
                      onChange={(e) => setFilters({ ...filters, maxCMEProgress: parseInt(e.target.value) })}
                      className="flex-1"
                    />
                    <span className="text-xs font-medium text-gray-900 w-8">{filters.maxCMEProgress}%</span>
                  </div>
                </div>
              )}
            </div>

            {/* Summary Stats */}
            <div className="pt-6 border-t border-gray-200">
              <h3 className="text-sm font-medium text-gray-700 mb-3">Quick Summary</h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600">🔴 Critical:</span>
                  <span className="font-medium text-red-600">{summaryStats.critical}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">⚠️ Warning:</span>
                  <span className="font-medium text-yellow-600">{summaryStats.warning}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">✅ Good:</span>
                  <span className="font-medium text-green-600">{summaryStats.good}</span>
                </div>
                <div className="flex justify-between pt-2 border-t border-gray-200">
                  <span className="text-gray-600">Avg CME:</span>
                  <span className="font-medium text-blue-600">{summaryStats.avgCMEProgress.toFixed(0)}%</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* MAIN CONTENT AREA */}
        <div className="flex-1 p-8">
          {/* View Toggle & Results Count */}
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center space-x-4">
              <h2 className="text-2xl font-bold text-gray-900">
                State Credentials ({sortedStates.length})
              </h2>
              {activeFilterCount > 0 && (
                <span className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-medium">
                  {activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active
                </span>
              )}
            </div>

            {/* View Toggle */}
            <div className="flex items-center space-x-2 bg-gray-100 rounded-lg p-1">
              <button
                onClick={() => setViewMode('list')}
                className={`px-4 py-2 rounded-md font-medium text-sm transition-colors ${
                  viewMode === 'list'
                    ? 'bg-white text-gray-900 shadow'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                📋 List
              </button>
              <button
                onClick={() => setViewMode('card')}
                className={`px-4 py-2 rounded-md font-medium text-sm transition-colors ${
                  viewMode === 'card'
                    ? 'bg-white text-gray-900 shadow'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                🎴 Card
              </button>
            </div>
          </div>

          {/* LIST VIEW - SORTABLE TABLE */}
          {viewMode === 'list' && (
            <div className="bg-white rounded-lg shadow overflow-hidden">
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th
                        onClick={() => handleSort('urgency')}
                        className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                      >
                        <div className="flex items-center space-x-1">
                          <span>Status</span>
                          <SortIcon field="urgency" />
                        </div>
                      </th>
                      <th
                        onClick={() => handleSort('state')}
                        className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                      >
                        <div className="flex items-center space-x-1">
                          <span>State</span>
                          <SortIcon field="state" />
                        </div>
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        License Info
                      </th>
                      <th
                        onClick={() => handleSort('licenseExpiration')}
                        className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                      >
                        <div className="flex items-center space-x-1">
                          <span>Expiration</span>
                          <SortIcon field="licenseExpiration" />
                        </div>
                      </th>
                      <th
                        onClick={() => handleSort('cmeProgress')}
                        className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                      >
                        <div className="flex items-center space-x-1">
                          <span>CME Progress</span>
                          <SortIcon field="cmeProgress" />
                        </div>
                      </th>
                      <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Actions
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {sortedStates.map(({ license, cmeReq, daysUntilExpiration, cmeProgress, urgencyScore }) => {
                      const urgency = urgencyScore === 3 ? 'critical' : urgencyScore === 2 ? 'warning' : 'good'

                      return (
                        <tr key={license.id} className="hover:bg-gray-50">
                          <td className="px-6 py-4 whitespace-nowrap">
                            <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                              urgency === 'critical' ? 'bg-red-100 text-red-800' :
                              urgency === 'warning' ? 'bg-yellow-100 text-yellow-800' :
                              'bg-green-100 text-green-800'
                            }`}>
                              {urgency === 'critical' ? '🔴 URGENT' : urgency === 'warning' ? '⚠️ WARNING' : '✅ GOOD'}
                            </span>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            <div className="text-sm font-bold text-gray-900">{license.state}</div>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            <div className="text-sm text-gray-900">{license.license_type}</div>
                            <div className="text-xs text-gray-500">{license.license_number}</div>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            <div className="text-sm text-gray-900">
                              {new Date(license.expiration_date).toLocaleDateString()}
                            </div>
                            <div className={`text-xs ${daysUntilExpiration < 30 ? 'text-red-600' : 'text-gray-500'}`}>
                              {daysUntilExpiration > 0 ? `${daysUntilExpiration} days left` : 'EXPIRED'}
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            {cmeReq ? (
                              <div className="w-full">
                                <div className="flex justify-between items-center mb-1">
                                  <span className="text-xs font-medium text-gray-700">
                                    {cmeReq.earned.toFixed(1)} / {cmeReq.required} hrs
                                  </span>
                                  <span className={`text-xs font-bold ${
                                    cmeProgress >= 100 ? 'text-green-600' :
                                    cmeProgress >= 75 ? 'text-yellow-600' :
                                    'text-red-600'
                                  }`}>
                                    {cmeProgress.toFixed(0)}%
                                  </span>
                                </div>
                                <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                                  <div
                                    className={`h-full ${
                                      cmeProgress >= 100 ? 'bg-green-500' :
                                      cmeProgress >= 75 ? 'bg-yellow-500' :
                                      'bg-red-500'
                                    }`}
                                    style={{ width: `${Math.min(100, cmeProgress)}%` }}
                                  />
                                </div>
                              </div>
                            ) : (
                              <span className="text-xs text-gray-400">No CME data</span>
                            )}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-right text-sm">
                            <button className="text-blue-600 hover:text-blue-700 font-medium">
                              View Details
                            </button>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>

              {sortedStates.length === 0 && (
                <div className="text-center py-12">
                  <p className="text-gray-500">No states match your filters</p>
                  <button
                    onClick={clearFilters}
                    className="mt-4 text-blue-600 hover:text-blue-700 font-medium"
                  >
                    Clear all filters
                  </button>
                </div>
              )}
            </div>
          )}

          {/* CARD VIEW - ORIGINAL BEAUTIFUL DESIGN */}
          {viewMode === 'card' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {sortedStates.map(({ license, cmeReq, daysUntilExpiration, cmeProgress, urgencyScore }) => {
                const urgency = urgencyScore === 3 ? 'critical' : urgencyScore === 2 ? 'warning' : 'good'
                const borderColor = urgency === 'critical' ? 'border-red-500' : urgency === 'warning' ? 'border-yellow-500' : 'border-green-500'
                const bgColor = urgency === 'critical' ? 'bg-red-50' : urgency === 'warning' ? 'bg-yellow-50' : 'bg-green-50'

                const isExpanded = expandedState === license.state

                return (
                  <div
                    key={license.id}
                    className={`border-l-4 ${borderColor} ${bgColor} rounded-lg p-6 cursor-pointer hover:shadow-md transition-shadow`}
                    onClick={() => setExpandedState(isExpanded ? null : license.state)}
                  >
                    {/* Header */}
                    <div className="flex items-start justify-between mb-4">
                      <div>
                        <h3 className="text-2xl font-bold text-gray-900">{license.state}</h3>
                        <div className="text-sm text-gray-600 mt-1">
                          {license.license_type} License • {license.license_number}
                        </div>
                      </div>
                      <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                        urgency === 'critical' ? 'bg-red-600 text-white' :
                        urgency === 'warning' ? 'bg-yellow-600 text-white' :
                        'bg-green-600 text-white'
                      }`}>
                        {urgency === 'critical' ? '🔴 URGENT' : urgency === 'warning' ? '⚠️ WARNING' : '✅ GOOD'}
                      </span>
                    </div>

                    {/* License Status */}
                    <div className="mb-4">
                      <div className="flex justify-between items-center mb-2">
                        <span className="text-sm font-medium text-gray-700">License Expiration</span>
                        <span className="text-sm text-gray-600">
                          {new Date(license.expiration_date).toLocaleDateString()}
                        </span>
                      </div>
                      <div className="text-sm text-gray-600">
                        {daysUntilExpiration > 0 ? `${daysUntilExpiration} days remaining` : 'EXPIRED'}
                      </div>
                    </div>

                    {/* CME Status */}
                    {cmeReq && (
                      <div className="mb-4">
                        <div className="flex justify-between items-center mb-2">
                          <span className="text-sm font-medium text-gray-700">CME Progress</span>
                          <span className="text-sm font-bold text-gray-900">
                            {cmeReq.earned.toFixed(1)} / {cmeReq.required} hrs
                          </span>
                        </div>
                        <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                          <div
                            className={`h-full ${
                              cmeReq.earned >= cmeReq.required ? 'bg-green-500' :
                              cmeReq.earned >= cmeReq.required * 0.75 ? 'bg-yellow-500' :
                              'bg-red-500'
                            }`}
                            style={{ width: `${Math.min(100, (cmeReq.earned / cmeReq.required) * 100)}%` }}
                          />
                        </div>
                        {cmeReq.earned < cmeReq.required && (
                          <div className="text-xs text-red-600 mt-1">
                            {(cmeReq.required - cmeReq.earned).toFixed(1)} hours needed
                          </div>
                        )}
                      </div>
                    )}

                    {/* Expanded Details */}
                    {isExpanded && cmeReq && (
                      <div className="mt-4 pt-4 border-t border-gray-200 space-y-3 animate-fadeIn">
                        <div className="text-sm font-medium text-gray-700 mb-2">Special Requirements:</div>
                        {cmeReq.categoryRequirements.map((cat, idx) => (
                          <div key={idx} className="flex justify-between items-center text-sm">
                            <span className="text-gray-600">{cat.category}</span>
                            <span className={`font-medium ${
                              cat.earned >= cat.required ? 'text-green-600' : 'text-red-600'
                            }`}>
                              {cat.earned.toFixed(1)} / {cat.required} hrs
                            </span>
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Quick Actions */}
                    <div className="mt-4 flex space-x-2">
                      {urgency === 'critical' && (
                        <button className="flex-1 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg font-medium text-sm">
                          Renew Now
                        </button>
                      )}
                      {cmeReq && cmeReq.earned < cmeReq.required && (
                        <button className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium text-sm">
                          Add CME
                        </button>
                      )}
                      <button className="flex-1 px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-700 rounded-lg font-medium text-sm">
                        {isExpanded ? 'Hide Details' : 'View Details'}
                      </button>
                    </div>
                  </div>
                )
              })}

              {sortedStates.length === 0 && (
                <div className="col-span-2 text-center py-12 bg-white rounded-lg shadow">
                  <p className="text-gray-500">No states match your filters</p>
                  <button
                    onClick={clearFilters}
                    className="mt-4 text-blue-600 hover:text-blue-700 font-medium"
                  >
                    Clear all filters
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

const meta = {
  title: 'Dashboards/Production Provider Dashboard V2',
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component:
          '🏥 **Production Provider Dashboard V2** - Enhanced with LIST VIEW (default), CARD VIEW toggle, and HORIZONTAL FILTER SIDEBAR with advanced multi-column filtering. Efficiently manage all your state credentials!',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta

export default meta

export const Default: StoryObj = {
  render: () => <ProductionProviderDashboardV2 />,
  parameters: {
    docs: {
      description: {
        story: '✨ Complete V2 provider dashboard with list/card toggle, sortable columns, and powerful multi-column filtering.',
      },
    },
  },
}
