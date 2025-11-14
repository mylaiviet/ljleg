/**
 * Provider Overview Dashboard Storybook Story
 *
 * Interactive preview of the Provider Overview Dashboard with mock data.
 * Allows developers and stakeholders to view and iterate on the design.
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateProviderDashboardData } from '@/lib/mock-data'

// Import the dashboard component (we'll create this next)
// For now, we'll create a placeholder component
const ProviderOverviewDashboard = ({ data }: { data: ReturnType<typeof generateProviderDashboardData> }) => {
  const { user, licenses, cmeActivities, documents } = data

  // Calculate metrics
  const activeLicenses = licenses.filter(l => l.status === 'active').length
  const expiringLicenses = licenses.filter(l => {
    const expDate = new Date(l.expiration_date)
    const now = new Date()
    const daysUntil = Math.floor((expDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24))
    return daysUntil <= 60 && daysUntil >= 0
  }).length

  const currentYear = new Date().getFullYear()
  const cmeCreditsThisYear = cmeActivities
    .filter(a => new Date(a.completion_date).getFullYear() === currentYear)
    .reduce((sum, a) => sum + a.credits, 0)

  const documentsPending = documents.filter(d => d.document_status === 'review').length

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Welcome back, Dr. {user.last_name}</h1>
          <p className="text-gray-600 mt-2">Your credential dashboard at a glance</p>
        </div>

        {/* Status Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-sm text-gray-600 mb-1">Active Licenses</div>
            <div className="text-3xl font-bold text-green-600">{activeLicenses}</div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-sm text-gray-600 mb-1">Expiring Soon</div>
            <div className="text-3xl font-bold text-yellow-600">{expiringLicenses}</div>
            <div className="text-xs text-gray-500 mt-1">Within 60 days</div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-sm text-gray-600 mb-1">CME Credits ({currentYear})</div>
            <div className="text-3xl font-bold text-blue-600">{cmeCreditsThisYear.toFixed(1)}</div>
            <div className="text-xs text-gray-500 mt-1">hours</div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-sm text-gray-600 mb-1">Pending Review</div>
            <div className="text-3xl font-bold text-purple-600">{documentsPending}</div>
            <div className="text-xs text-gray-500 mt-1">documents</div>
          </div>
        </div>

        {/* Licenses */}
        <div className="bg-white rounded-lg shadow mb-8">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">Your Licenses</h2>
          </div>
          <div className="p-6">
            <div className="space-y-4">
              {licenses.map(license => {
                const expDate = new Date(license.expiration_date)
                const now = new Date()
                const daysUntil = Math.floor((expDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24))
                const urgency = daysUntil < 30 ? 'red' : daysUntil < 90 ? 'yellow' : 'green'
                const urgencyColors = {
                  red: 'bg-red-100 text-red-800 border-red-300',
                  yellow: 'bg-yellow-100 text-yellow-800 border-yellow-300',
                  green: 'bg-green-100 text-green-800 border-green-300',
                }

                return (
                  <div key={license.id} className={`border-l-4 p-4 rounded ${urgencyColors[urgency]}`}>
                    <div className="flex justify-between items-start">
                      <div>
                        <div className="font-semibold text-lg">{license.state} - {license.license_type}</div>
                        <div className="text-sm mt-1">License #{license.license_number}</div>
                        <div className="text-sm mt-1">
                          Expires: {expDate.toLocaleDateString()} ({daysUntil} days)
                        </div>
                      </div>
                      <div className="text-sm font-medium uppercase">{license.status}</div>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        </div>

        {/* CME Progress */}
        <div className="bg-white rounded-lg shadow mb-8">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">CME Progress by State</h2>
          </div>
          <div className="p-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {licenses.slice(0, 3).map(license => {
                const stateActivities = cmeActivities.filter(a => a.state === license.state)
                const totalCredits = stateActivities.reduce((sum, a) => sum + a.credits, 0)
                const required = 50 // Mock requirement
                const percentage = Math.min((totalCredits / required) * 100, 100)

                return (
                  <div key={license.state} className="border rounded-lg p-4">
                    <div className="font-semibold text-lg mb-2">{license.state}</div>
                    <div className="text-3xl font-bold text-blue-600 mb-1">{totalCredits.toFixed(1)}</div>
                    <div className="text-sm text-gray-600 mb-3">of {required} hours required</div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div
                        className="bg-blue-600 h-3 rounded-full transition-all"
                        style={{ width: `${percentage}%` }}
                      />
                    </div>
                    <div className="text-xs text-gray-500 mt-1">{percentage.toFixed(0)}% complete</div>
                  </div>
                )
              })}
            </div>
          </div>
        </div>

        {/* Recent Activity */}
        <div className="bg-white rounded-lg shadow">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">Recent Activity</h2>
          </div>
          <div className="p-6">
            <div className="space-y-3">
              {documents.slice(0, 5).map(doc => (
                <div key={doc.id} className="flex items-center justify-between border-b pb-3">
                  <div>
                    <div className="font-medium">{doc.original_filename}</div>
                    <div className="text-sm text-gray-600">
                      {doc.document_type.replace('_', ' ')} • {new Date(doc.uploaded_at).toLocaleDateString()}
                    </div>
                  </div>
                  <div className="text-sm font-medium text-blue-600 uppercase">
                    {doc.document_status}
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

const meta = {
  title: 'Dashboards/Provider Overview',
  component: ProviderOverviewDashboard,
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component: 'Personal credential status dashboard for individual physicians. Shows licenses, CME progress, and upcoming deadlines.',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta<typeof ProviderOverviewDashboard>

export default meta
type Story = StoryObj<typeof meta>

// Default story with mock data
export const Default: Story = {
  args: {
    data: generateProviderDashboardData(),
  },
}

// Story with expiring licenses
export const WithExpiringLicenses: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      // Make all licenses expire soon
      data.licenses = data.licenses.map(l => ({
        ...l,
        expiration_date: new Date(Date.now() + 45 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      }))
      return data
    })(),
  },
}

// Story with high CME credits
export const HighCMECredits: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      // Add more recent CME activities
      data.cmeActivities = data.cmeActivities.map(a => ({
        ...a,
        completion_date: new Date(2025, Math.floor(Math.random() * 11), Math.floor(Math.random() * 28) + 1)
          .toISOString()
          .split('T')[0],
      }))
      return data
    })(),
  },
}

// Story with many pending documents
export const ManyPendingDocuments: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      // Set most documents to review status
      data.documents = data.documents.map((d, i) => ({
        ...d,
        document_status: i < 15 ? 'review' : d.document_status,
      }))
      return data
    })(),
  },
}
