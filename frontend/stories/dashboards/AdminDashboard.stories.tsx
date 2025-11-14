/**
 * Admin Dashboard Storybook Story
 *
 * Interactive preview of the Admin/Delegate Dashboard with portfolio-level metrics.
 * Shows oversight for 20-50 providers with compliance tracking.
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateAdminDashboardData } from '@/lib/mock-data'

const AdminDashboard = ({ data }: { data: ReturnType<typeof generateAdminDashboardData> }) => {
  const { providers, allLicenses, allActivities, allDocuments } = data

  // Calculate metrics
  const activeLicenses = allLicenses.filter(l => l.status === 'active').length
  const expiringLicenses = allLicenses.filter(l => {
    const expDate = new Date(l.expiration_date)
    const now = new Date()
    const daysUntil = Math.floor((expDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24))
    return daysUntil <= 60 && daysUntil >= 0
  }).length

  const documentsPending = allDocuments.filter(d =>
    ['review', 'parsing', 'uploaded'].includes(d.document_status)
  ).length

  const complianceAlerts = Math.floor(providers.length * 0.15) // ~15% with issues

  // License distribution by state
  const licensesByState = allLicenses.reduce((acc, license) => {
    acc[license.state] = (acc[license.state] || 0) + 1
    return acc
  }, {} as Record<string, number>)

  const topStates = Object.entries(licensesByState)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 5)

  // Document processing stats
  const docsByStatus = allDocuments.reduce((acc, doc) => {
    acc[doc.document_status] = (acc[doc.document_status] || 0) + 1
    return acc
  }, {} as Record<string, number>)

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Admin Dashboard</h1>
          <p className="text-gray-600 mt-2">Portfolio overview for {providers.length} providers</p>
        </div>

        {/* Portfolio Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-6 mb-8">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-sm text-gray-600 mb-1">Total Providers</div>
            <div className="text-3xl font-bold text-gray-900">{providers.length}</div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-sm text-gray-600 mb-1">Active Licenses</div>
            <div className="text-3xl font-bold text-green-600">{activeLicenses}</div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-sm text-gray-600 mb-1">Expiring (60d)</div>
            <div className="text-3xl font-bold text-yellow-600">{expiringLicenses}</div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-sm text-gray-600 mb-1">Pending Docs</div>
            <div className="text-3xl font-bold text-blue-600">{documentsPending}</div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-sm text-gray-600 mb-1">Compliance Alerts</div>
            <div className="text-3xl font-bold text-red-600">{complianceAlerts}</div>
          </div>
        </div>

        {/* Two Column Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          {/* License Distribution Map */}
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b">
              <h2 className="text-xl font-bold text-gray-900">Top States by License Count</h2>
            </div>
            <div className="p-6">
              <div className="space-y-4">
                {topStates.map(([state, count]) => {
                  const percentage = (count / allLicenses.length) * 100
                  return (
                    <div key={state}>
                      <div className="flex justify-between mb-2">
                        <span className="font-semibold">{state}</span>
                        <span className="text-gray-600">{count} licenses</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-3">
                        <div
                          className="bg-blue-600 h-3 rounded-full transition-all"
                          style={{ width: `${percentage}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>

          {/* Document Processing Pipeline */}
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b">
              <h2 className="text-xl font-bold text-gray-900">Document Processing Pipeline</h2>
            </div>
            <div className="p-6">
              <div className="space-y-3">
                {Object.entries(docsByStatus).map(([status, count]) => {
                  const statusColors: Record<string, string> = {
                    uploaded: 'bg-gray-500',
                    parsing: 'bg-yellow-500',
                    parsed: 'bg-blue-500',
                    review: 'bg-purple-500',
                    approved: 'bg-green-500',
                    rejected: 'bg-red-500',
                    error: 'bg-red-700',
                  }
                  const color = statusColors[status] || 'bg-gray-400'

                  return (
                    <div key={status} className="flex items-center justify-between">
                      <div className="flex items-center">
                        <div className={`w-3 h-3 rounded-full ${color} mr-3`} />
                        <span className="font-medium capitalize">{status.replace('_', ' ')}</span>
                      </div>
                      <span className="font-bold text-lg">{count}</span>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>
        </div>

        {/* Compliance Risk Matrix */}
        <div className="bg-white rounded-lg shadow mb-8">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">Compliance Alerts</h2>
            <p className="text-sm text-gray-600 mt-1">Providers requiring immediate attention</p>
          </div>
          <div className="p-6">
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Provider</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">State</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Issue</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Days Until Expiration</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {providers.slice(0, 5).map((provider, idx) => {
                    const providerLicenses = allLicenses.filter(l => l.user_id === provider.id)
                    const expiringLicense = providerLicenses.find(l => {
                      const days = Math.floor(
                        (new Date(l.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
                      )
                      return days < 90 && days >= 0
                    })

                    if (!expiringLicense) return null

                    const daysUntil = Math.floor(
                      (new Date(expiringLicense.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
                    )

                    return (
                      <tr key={provider.id} className="border-b hover:bg-gray-50">
                        <td className="py-3 px-4">
                          Dr. {provider.first_name} {provider.last_name}
                        </td>
                        <td className="py-3 px-4">{expiringLicense.state}</td>
                        <td className="py-3 px-4">
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                            License Expiring
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          <span className={daysUntil < 30 ? 'text-red-600 font-bold' : 'text-yellow-600'}>
                            {daysUntil} days
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          <button className="text-blue-600 hover:text-blue-800 font-medium text-sm">
                            View Details →
                          </button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* CME Trends */}
        <div className="bg-white rounded-lg shadow">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">CME Activity Trends</h2>
            <p className="text-sm text-gray-600 mt-1">Total credits earned over time</p>
          </div>
          <div className="p-6">
            <div className="h-64 flex items-end justify-around">
              {['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'].map((month, idx) => {
                const height = Math.random() * 100 // Mock data
                return (
                  <div key={month} className="flex flex-col items-center flex-1">
                    <div className="w-full mx-1 bg-blue-600 rounded-t" style={{ height: `${height}%` }} />
                    <span className="text-xs text-gray-600 mt-2">{month}</span>
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

const meta = {
  title: 'Dashboards/Admin Dashboard',
  component: AdminDashboard,
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component: 'Portfolio-level dashboard for admins and delegates managing multiple providers. Shows compliance alerts, license distribution, and document processing.',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta<typeof AdminDashboard>

export default meta
type Story = StoryObj<typeof meta>

// Default story with 25 providers
export const Default: Story = {
  args: {
    data: generateAdminDashboardData(25),
  },
}

// Small portfolio (10 providers)
export const SmallPortfolio: Story = {
  args: {
    data: generateAdminDashboardData(10),
  },
}

// Large portfolio (50 providers)
export const LargePortfolio: Story = {
  args: {
    data: generateAdminDashboardData(50),
  },
}

// High compliance alerts
export const HighComplianceAlerts: Story = {
  args: {
    data: (() => {
      const data = generateAdminDashboardData(30)
      // Make many licenses expire soon
      data.allLicenses = data.allLicenses.map((l, i) => ({
        ...l,
        expiration_date:
          i < 15
            ? new Date(Date.now() + Math.random() * 60 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
            : l.expiration_date,
      }))
      return data
    })(),
  },
}
