/**
 * Alternative Dashboard Layouts
 *
 * Shows different ways to arrange the same components:
 * - Compact Layout (single column, dense)
 * - Wide Layout (horizontal emphasis)
 * - Grid Layout (equal-sized cards)
 * - Sidebar Layout (filters on left)
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateProviderDashboardData } from '@/lib/mock-data'
import { MetricCard } from '@/components/dashboard/MetricCard'
import { LicenseCard } from '@/components/dashboard/LicenseCard'
import { CMEActivityList } from '@/components/dashboard/CMEActivityList'
import { useMemo } from 'react'

// Layout 1: Compact Single Column
function CompactLayout({ data }: { data: ReturnType<typeof generateProviderDashboardData> }) {
  const { user, licenses, cmeActivities, documents } = data

  const metrics = useMemo(() => {
    const activeLicenses = licenses.filter(l => l.status === 'active').length
    const currentYear = new Date().getFullYear()
    const cmeCreditsThisYear = cmeActivities
      .filter(a => new Date(a.completion_date).getFullYear() === currentYear)
      .reduce((sum, a) => sum + a.credits, 0)
    const pendingDocs = documents.filter(d => d.document_status === 'review').length

    return { activeLicenses, cmeCreditsThisYear, pendingDocs }
  }, [licenses, cmeActivities, documents])

  return (
    <div className="min-h-screen bg-gray-50 p-4 max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-4">Dr. {user.last_name}</h1>

      {/* Metrics in 2 columns */}
      <div className="grid grid-cols-2 gap-3 mb-4">
        <MetricCard title="Active Licenses" value={metrics.activeLicenses} color="green" icon="📜" />
        <MetricCard title="CME Credits" value={metrics.cmeCreditsThisYear.toFixed(1)} color="blue" icon="🎓" />
      </div>

      {/* Licenses */}
      <div className="bg-white rounded-lg shadow p-4 mb-4">
        <h2 className="font-bold mb-3">Licenses</h2>
        <div className="space-y-2">
          {licenses.map(license => (
            <LicenseCard
              key={license.id}
              state={license.state}
              licenseType={license.license_type}
              licenseNumber={license.license_number}
              expirationDate={new Date(license.expiration_date)}
              status={license.status}
            />
          ))}
        </div>
      </div>

      {/* Recent CME */}
      <div className="bg-white rounded-lg shadow p-4">
        <h2 className="font-bold mb-3">Recent CME</h2>
        <CMEActivityList activities={cmeActivities} maxItems={5} showState={false} />
      </div>
    </div>
  )
}

// Layout 2: Wide Horizontal Layout
function WideLayout({ data }: { data: ReturnType<typeof generateProviderDashboardData> }) {
  const { user, licenses, cmeActivities, documents } = data

  const metrics = useMemo(() => {
    const activeLicenses = licenses.filter(l => l.status === 'active').length
    const expiringLicenses = licenses.filter(l => {
      const daysUntil = Math.floor(
        (new Date(l.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
      )
      return daysUntil <= 60 && daysUntil >= 0
    }).length
    const currentYear = new Date().getFullYear()
    const cmeCreditsThisYear = cmeActivities
      .filter(a => new Date(a.completion_date).getFullYear() === currentYear)
      .reduce((sum, a) => sum + a.credits, 0)

    return { activeLicenses, expiringLicenses, cmeCreditsThisYear }
  }, [licenses, cmeActivities])

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Top Bar */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-8 py-4">
          <h1 className="text-2xl font-bold text-gray-900">Dr. {user.last_name}'s Dashboard</h1>
        </div>
      </div>

      {/* Horizontal Metrics Strip */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-800 text-white">
        <div className="max-w-7xl mx-auto px-8 py-8">
          <div className="grid grid-cols-3 gap-8">
            <div>
              <div className="text-sm opacity-80 mb-1">Active Licenses</div>
              <div className="text-4xl font-bold">{metrics.activeLicenses}</div>
            </div>
            <div>
              <div className="text-sm opacity-80 mb-1">Expiring Soon</div>
              <div className="text-4xl font-bold">{metrics.expiringLicenses}</div>
            </div>
            <div>
              <div className="text-sm opacity-80 mb-1">CME Credits ({new Date().getFullYear()})</div>
              <div className="text-4xl font-bold">{metrics.cmeCreditsThisYear.toFixed(1)}</div>
            </div>
          </div>
        </div>
      </div>

      {/* Content Area */}
      <div className="max-w-7xl mx-auto px-8 py-8">
        <div className="grid grid-cols-2 gap-8">
          {/* Left: Licenses */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-bold mb-4">Your Licenses</h2>
            <div className="space-y-3">
              {licenses.map(license => (
                <LicenseCard
                  key={license.id}
                  state={license.state}
                  licenseType={license.license_type}
                  licenseNumber={license.license_number}
                  expirationDate={new Date(license.expiration_date)}
                  status={license.status}
                />
              ))}
            </div>
          </div>

          {/* Right: CME Activities */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-bold mb-4">CME Activities</h2>
            <CMEActivityList activities={cmeActivities} maxItems={8} />
          </div>
        </div>
      </div>
    </div>
  )
}

// Layout 3: Grid Layout (Equal Cards)
function GridLayout({ data }: { data: ReturnType<typeof generateProviderDashboardData> }) {
  const { user, licenses, cmeActivities, documents } = data

  const metrics = useMemo(() => {
    const activeLicenses = licenses.filter(l => l.status === 'active').length
    const expiringLicenses = licenses.filter(l => {
      const daysUntil = Math.floor(
        (new Date(l.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
      )
      return daysUntil <= 60 && daysUntil >= 0
    }).length
    const currentYear = new Date().getFullYear()
    const cmeCreditsThisYear = cmeActivities
      .filter(a => new Date(a.completion_date).getFullYear() === currentYear)
      .reduce((sum, a) => sum + a.credits, 0)
    const pendingDocs = documents.filter(d => d.document_status === 'review').length

    return { activeLicenses, expiringLicenses, cmeCreditsThisYear, pendingDocs }
  }, [licenses, cmeActivities, documents])

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-3xl font-bold text-gray-900 mb-8">Dr. {user.last_name}'s Credentials</h1>

        {/* All equal-sized grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {/* Metric Cards */}
          <MetricCard
            title="Active Licenses"
            value={metrics.activeLicenses}
            color="green"
            icon="📜"
            className="h-full"
          />
          <MetricCard
            title="Expiring Soon"
            value={metrics.expiringLicenses}
            color="yellow"
            subtitle="Within 60 days"
            icon="⚠️"
            className="h-full"
          />
          <MetricCard
            title="CME Credits"
            value={metrics.cmeCreditsThisYear.toFixed(1)}
            color="blue"
            subtitle={`${new Date().getFullYear()}`}
            icon="🎓"
            className="h-full"
          />
          <MetricCard
            title="Pending Review"
            value={metrics.pendingDocs}
            color="purple"
            subtitle="documents"
            icon="📄"
            className="h-full"
          />

          {/* License Cards - each in own grid cell */}
          {licenses.map(license => (
            <div key={license.id} className="bg-white rounded-lg shadow p-4">
              <div className="text-lg font-bold mb-2">
                {license.state} License
              </div>
              <div className="text-sm text-gray-600 mb-1">{license.license_type}</div>
              <div className="text-sm text-gray-600 mb-2">#{license.license_number}</div>
              <div className="text-xs text-gray-500">
                Expires: {new Date(license.expiration_date).toLocaleDateString()}
              </div>
              <div className="mt-2">
                <span className={`inline-block px-2 py-1 text-xs font-medium rounded ${
                  license.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
                }`}>
                  {license.status.toUpperCase()}
                </span>
              </div>
            </div>
          ))}

          {/* CME Summary Card */}
          <div className="bg-white rounded-lg shadow p-4 md:col-span-2">
            <h3 className="font-bold mb-3">Recent CME Activities</h3>
            <CMEActivityList activities={cmeActivities} maxItems={3} showState={false} />
          </div>

          {/* Documents Card */}
          <div className="bg-white rounded-lg shadow p-4 md:col-span-2">
            <h3 className="font-bold mb-3">Recent Documents</h3>
            <div className="space-y-2">
              {documents.slice(0, 3).map(doc => (
                <div key={doc.id} className="text-sm border-l-2 border-blue-500 pl-2">
                  <div className="font-medium truncate">{doc.original_filename}</div>
                  <div className="text-xs text-gray-600">
                    {doc.document_type.replace('_', ' ')} • {doc.document_status}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

// Layout 4: Sidebar Layout
function SidebarLayout({ data }: { data: ReturnType<typeof generateProviderDashboardData> }) {
  const { user, licenses, cmeActivities } = data

  const licensesByState = useMemo(() => {
    return licenses.reduce((acc, license) => {
      if (!acc[license.state]) acc[license.state] = []
      acc[license.state].push(license)
      return acc
    }, {} as Record<string, typeof licenses>)
  }, [licenses])

  const cmeByCategory = useMemo(() => {
    return cmeActivities.reduce((acc, activity) => {
      if (!acc[activity.category]) acc[activity.category] = { count: 0, credits: 0 }
      acc[activity.category].count++
      acc[activity.category].credits += activity.credits
      return acc
    }, {} as Record<string, { count: number; credits: number }>)
  }, [cmeActivities])

  return (
    <div className="min-h-screen bg-gray-50 flex">
      {/* Sidebar */}
      <div className="w-80 bg-white shadow-lg p-6 overflow-y-auto">
        <div className="mb-6">
          <h2 className="text-xl font-bold text-gray-900">Dr. {user.last_name}</h2>
          <p className="text-sm text-gray-600 mt-1">Quick Navigation</p>
        </div>

        {/* State Navigation */}
        <div className="mb-6">
          <h3 className="font-bold text-sm text-gray-700 mb-2">📍 BY STATE</h3>
          <div className="space-y-2">
            {Object.entries(licensesByState).map(([state, stateLicenses]) => (
              <button
                key={state}
                className="w-full text-left px-3 py-2 rounded hover:bg-gray-100 transition-colors"
              >
                <div className="font-medium">{state}</div>
                <div className="text-xs text-gray-600">
                  {stateLicenses.length} {stateLicenses.length === 1 ? 'license' : 'licenses'}
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* CME Categories */}
        <div>
          <h3 className="font-bold text-sm text-gray-700 mb-2">🎓 BY CATEGORY</h3>
          <div className="space-y-2">
            {Object.entries(cmeByCategory).slice(0, 5).map(([category, data]) => (
              <button
                key={category}
                className="w-full text-left px-3 py-2 rounded hover:bg-gray-100 transition-colors"
              >
                <div className="font-medium text-sm">{category}</div>
                <div className="text-xs text-gray-600">
                  {data.count} activities • {data.credits.toFixed(1)} credits
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 p-8 overflow-y-auto">
        <h1 className="text-3xl font-bold text-gray-900 mb-8">Dashboard Overview</h1>

        {/* Metrics */}
        <div className="grid grid-cols-3 gap-6 mb-8">
          <MetricCard
            title="Active Licenses"
            value={licenses.filter(l => l.status === 'active').length}
            color="green"
          />
          <MetricCard
            title="Total CME Credits"
            value={cmeActivities.reduce((sum, a) => sum + a.credits, 0).toFixed(1)}
            color="blue"
          />
          <MetricCard
            title="States"
            value={Object.keys(licensesByState).length}
            color="purple"
          />
        </div>

        {/* Licenses */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h2 className="text-xl font-bold mb-4">All Licenses</h2>
          <div className="space-y-3">
            {licenses.map(license => (
              <LicenseCard
                key={license.id}
                state={license.state}
                licenseType={license.license_type}
                licenseNumber={license.license_number}
                expirationDate={new Date(license.expiration_date)}
                status={license.status}
              />
            ))}
          </div>
        </div>

        {/* CME Activities */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-bold mb-4">CME Activities</h2>
          <CMEActivityList activities={cmeActivities} maxItems={10} />
        </div>
      </div>
    </div>
  )
}

const meta = {
  title: 'Dashboards/Alternative Layouts',
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component:
          '🎨 **Alternative Dashboard Layouts** - Shows different ways to arrange the same reusable components. All layouts use the same MetricCard, LicenseCard, and CMEActivityList components, just arranged differently!',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta

export default meta

// Stories for each layout
export const CompactSingleColumn: StoryObj = {
  render: () => <CompactLayout data={generateProviderDashboardData()} />,
  parameters: {
    docs: {
      description: {
        story: '📱 Compact single-column layout - Perfect for mobile or narrow screens. Emphasizes vertical scrolling.',
      },
    },
  },
}

export const WideHorizontal: StoryObj = {
  render: () => <WideLayout data={generateProviderDashboardData()} />,
  parameters: {
    docs: {
      description: {
        story: '📺 Wide horizontal layout - Full-width header with side-by-side content. Great for large monitors.',
      },
    },
  },
}

export const EqualGridCards: StoryObj = {
  render: () => <GridLayout data={generateProviderDashboardData()} />,
  parameters: {
    docs: {
      description: {
        story: '🔲 Equal-sized grid layout - All cards have the same size. Modern, Pinterest-style layout.',
      },
    },
  },
}

export const SidebarNavigation: StoryObj = {
  render: () => <SidebarLayout data={generateProviderDashboardData()} />,
  parameters: {
    docs: {
      description: {
        story: '📂 Sidebar layout - Quick navigation on the left, main content on the right. Great for filtering.',
      },
    },
  },
}
