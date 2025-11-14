/**
 * Interactive Provider Overview Dashboard with Drillable Cards
 *
 * Enhanced version with hover tooltips, click handlers, and modal details.
 * Shows CME requirements, license details, and interactive metrics.
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateProviderDashboardData } from '@/lib/mock-data'
import { useState } from 'react'

const InteractiveProviderDashboard = ({ data }: { data: ReturnType<typeof generateProviderDashboardData> }) => {
  const { user, licenses, cmeActivities, documents, requirements } = data
  const [selectedLicense, setSelectedLicense] = useState<string | null>(null)
  const [hoveredCard, setHoveredCard] = useState<string | null>(null)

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

  // CME details by state for tooltips
  const cmeByState = licenses.map(license => {
    const requirement = requirements.find(r => r.state_code === license.state)
    const stateActivities = cmeActivities.filter(a => a.state === license.state || a.state === null)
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

  const getLicenseRequirement = (state: string) => {
    return cmeByState.find(c => c.state === state)
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Welcome back, Dr. {user.last_name}</h1>
          <p className="text-gray-600 mt-2">Your credential dashboard at a glance</p>
        </div>

        {/* Interactive Status Cards with Hover Tooltips */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          {/* Active Licenses Card */}
          <div
            className="bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-all relative"
            onMouseEnter={() => setHoveredCard('active-licenses')}
            onMouseLeave={() => setHoveredCard(null)}
            onClick={() => alert('Drill to: Active Licenses Details')}
          >
            <div className="text-sm text-gray-600 mb-1">Active Licenses</div>
            <div className="text-3xl font-bold text-green-600">{activeLicenses}</div>

            {/* Tooltip */}
            {hoveredCard === 'active-licenses' && (
              <div className="absolute z-10 top-full left-0 mt-2 w-72 bg-gray-900 text-white text-sm rounded-lg shadow-lg p-4">
                <div className="font-bold mb-2">Active License States:</div>
                <ul className="space-y-1">
                  {licenses.filter(l => l.status === 'active').map(l => (
                    <li key={l.id} className="flex justify-between">
                      <span>{l.state} - {l.license_type}</span>
                      <span className="text-green-400">✓ Active</span>
                    </li>
                  ))}
                </ul>
                <div className="text-xs text-gray-400 mt-2">Click to view full details</div>
              </div>
            )}
          </div>

          {/* Expiring Soon Card */}
          <div
            className="bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-all relative"
            onMouseEnter={() => setHoveredCard('expiring')}
            onMouseLeave={() => setHoveredCard(null)}
            onClick={() => alert('Drill to: Expiring Licenses Action Plan')}
          >
            <div className="text-sm text-gray-600 mb-1">Expiring Soon</div>
            <div className="text-3xl font-bold text-yellow-600">{expiringLicenses}</div>
            <div className="text-xs text-gray-500 mt-1">Within 60 days</div>

            {/* Tooltip */}
            {hoveredCard === 'expiring' && expiringLicenses > 0 && (
              <div className="absolute z-10 top-full left-0 mt-2 w-80 bg-gray-900 text-white text-sm rounded-lg shadow-lg p-4">
                <div className="font-bold mb-2">⚠️ Action Required:</div>
                <ul className="space-y-2">
                  {licenses
                    .filter(l => {
                      const expDate = new Date(l.expiration_date)
                      const daysUntil = Math.floor((expDate.getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
                      return daysUntil <= 60 && daysUntil >= 0
                    })
                    .map(l => {
                      const daysUntil = Math.floor(
                        (new Date(l.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
                      )
                      return (
                        <li key={l.id} className="border-l-2 border-yellow-500 pl-2">
                          <div className="font-semibold">{l.state} - {l.license_type}</div>
                          <div className="text-yellow-300">Expires in {daysUntil} days</div>
                          <div className="text-xs text-gray-400">Renewal deadline: {new Date(l.expiration_date).toLocaleDateString()}</div>
                        </li>
                      )
                    })}
                </ul>
                <div className="text-xs text-gray-400 mt-2">Click to start renewal process</div>
              </div>
            )}
          </div>

          {/* CME Credits Card with Requirements */}
          <div
            className="bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-all relative"
            onMouseEnter={() => setHoveredCard('cme')}
            onMouseLeave={() => setHoveredCard(null)}
            onClick={() => alert('Drill to: CME Compliance Details')}
          >
            <div className="text-sm text-gray-600 mb-1">CME Credits ({currentYear})</div>
            <div className="text-3xl font-bold text-blue-600">{cmeCreditsThisYear.toFixed(1)}</div>
            <div className="text-xs text-gray-500 mt-1">hours</div>

            {/* Tooltip with State-by-State Breakdown */}
            {hoveredCard === 'cme' && (
              <div className="absolute z-10 top-full left-0 mt-2 w-96 bg-gray-900 text-white text-sm rounded-lg shadow-lg p-4">
                <div className="font-bold mb-3">CME Requirements by State:</div>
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
                        {state.gap > 0 ? `Need ${state.gap.toFixed(1)} more hours` : `${Math.abs(state.gap).toFixed(1)} hours surplus`}
                        {' • '}{state.renewalPeriod / 12} year renewal cycle
                      </div>
                      {state.categoryRequirements.length > 0 && (
                        <div className="text-xs text-yellow-300 mt-1">
                          Special req: {state.categoryRequirements[0].topic_category} ({state.categoryRequirements[0].hours_required} hrs)
                        </div>
                      )}
                    </div>
                  ))}
                </div>
                <div className="text-xs text-gray-400 mt-3 pt-2 border-t border-gray-700">
                  Click to view detailed compliance report
                </div>
              </div>
            )}
          </div>

          {/* Pending Review Card */}
          <div
            className="bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-all relative"
            onMouseEnter={() => setHoveredCard('pending')}
            onMouseLeave={() => setHoveredCard(null)}
            onClick={() => alert('Drill to: Document Review Queue')}
          >
            <div className="text-sm text-gray-600 mb-1">Pending Review</div>
            <div className="text-3xl font-bold text-purple-600">{documentsPending}</div>
            <div className="text-xs text-gray-500 mt-1">documents</div>

            {/* Tooltip */}
            {hoveredCard === 'pending' && documentsPending > 0 && (
              <div className="absolute z-10 top-full left-0 mt-2 w-80 bg-gray-900 text-white text-sm rounded-lg shadow-lg p-4">
                <div className="font-bold mb-2">📄 Documents Awaiting Review:</div>
                <ul className="space-y-2">
                  {documents
                    .filter(d => d.document_status === 'review')
                    .slice(0, 5)
                    .map(doc => (
                      <li key={doc.id} className="border-l-2 border-purple-500 pl-2">
                        <div className="font-semibold truncate">{doc.original_filename}</div>
                        <div className="text-gray-400 text-xs">
                          {doc.document_type.replace('_', ' ')} • AI Confidence: {(doc.confidence_score * 100).toFixed(0)}%
                        </div>
                      </li>
                    ))}
                </ul>
                {documentsPending > 5 && (
                  <div className="text-xs text-gray-400 mt-2">+ {documentsPending - 5} more documents</div>
                )}
                <div className="text-xs text-gray-400 mt-2">Click to review and approve</div>
              </div>
            )}
          </div>
        </div>

        {/* Clickable License Cards with Modals */}
        <div className="bg-white rounded-lg shadow mb-8">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">Your Licenses</h2>
            <p className="text-sm text-gray-600 mt-1">Click any license to view CME requirements and compliance status</p>
          </div>
          <div className="p-6">
            <div className="space-y-4">
              {licenses.map(license => {
                const expDate = new Date(license.expiration_date)
                const now = new Date()
                const daysUntil = Math.floor((expDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24))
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
                          <div className="text-xs text-gray-600 mt-1">Click for CME details ▼</div>
                        </div>
                      </div>

                      {/* Expanded CME Requirements Section */}
                      {selectedLicense === license.id && cmeReq && (
                        <div className="mt-4 pt-4 border-t border-gray-300 animate-fadeIn">
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            {/* Left Column: CME Status */}
                            <div>
                              <h3 className="font-bold text-base mb-3">CME Compliance Status</h3>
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

                            {/* Right Column: Special Requirements */}
                            <div>
                              <h3 className="font-bold text-base mb-3">Special Requirements</h3>
                              {cmeReq.categoryRequirements.length > 0 ? (
                                <div className="space-y-2">
                                  {cmeReq.categoryRequirements.map((req, idx) => (
                                    <div key={idx} className="text-sm border-l-2 border-blue-600 pl-2">
                                      <div className="font-semibold">{req.topic_category.replace(/_/g, ' ')}</div>
                                      <div className="text-xs text-gray-700">
                                        {req.hours_required} hours required • {req.requirement_type.replace(/_/g, ' ')}
                                      </div>
                                      {req.conditional && (
                                        <div className="text-xs text-orange-700 mt-1">⚠️ Conditional requirement</div>
                                      )}
                                    </div>
                                  ))}
                                </div>
                              ) : (
                                <div className="text-sm text-gray-600">No special topic requirements</div>
                              )}

                              <button className="mt-4 w-full bg-blue-600 text-white px-4 py-2 rounded text-sm font-medium hover:bg-blue-700 transition-colors">
                                View Full Compliance Report →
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
          </div>
        </div>

        {/* CME Progress - Now Clickable */}
        <div className="bg-white rounded-lg shadow mb-8">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">CME Progress by State</h2>
            <p className="text-sm text-gray-600 mt-1">Click any state to filter CME activities</p>
          </div>
          <div className="p-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {licenses.slice(0, 3).map(license => {
                const cmeReq = getLicenseRequirement(license.state)
                if (!cmeReq) return null

                return (
                  <div
                    key={license.state}
                    className="border rounded-lg p-4 cursor-pointer hover:shadow-lg transition-all hover:border-blue-500"
                    onClick={() => alert(`Filter CME activities for ${license.state}`)}
                  >
                    <div className="font-semibold text-lg mb-2">{license.state}</div>
                    <div className="text-3xl font-bold text-blue-600 mb-1">{cmeReq.earned.toFixed(1)}</div>
                    <div className="text-sm text-gray-600 mb-3">of {cmeReq.required} hours required</div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div
                        className="bg-blue-600 h-3 rounded-full transition-all"
                        style={{ width: `${cmeReq.percentage}%` }}
                      />
                    </div>
                    <div className="text-xs text-gray-500 mt-1">{cmeReq.percentage.toFixed(0)}% complete</div>
                    {cmeReq.gap > 0 && (
                      <div className="text-xs text-red-600 font-medium mt-2">⚠️ Need {cmeReq.gap.toFixed(1)} more hours</div>
                    )}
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
                <div
                  key={doc.id}
                  className="flex items-center justify-between border-b pb-3 hover:bg-gray-50 px-2 -mx-2 rounded cursor-pointer"
                  onClick={() => alert(`View document: ${doc.original_filename}`)}
                >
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
  title: 'Dashboards/Provider Overview (Interactive)',
  component: InteractiveProviderDashboard,
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component:
          '🎯 **Interactive Provider Dashboard** - Features hover tooltips, drillable cards, and expandable license details. Hover over metric cards for detailed breakdowns. Click licenses to see CME requirements.',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta<typeof InteractiveProviderDashboard>

export default meta
type Story = StoryObj<typeof meta>

// Default interactive story
export const Default: Story = {
  args: {
    data: generateProviderDashboardData(),
  },
}

// Story with expiring licenses and CME deficits
export const WithUrgentActions: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      // Make licenses expire soon
      data.licenses = data.licenses.map((l, i) => ({
        ...l,
        expiration_date: new Date(Date.now() + (i === 0 ? 25 : 55) * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      }))
      // Reduce CME credits to show deficits
      data.cmeActivities = data.cmeActivities.slice(0, 20)
      return data
    })(),
  },
}

// Story with excellent compliance
export const FullyCompliant: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      // Boost CME credits
      data.cmeActivities = data.cmeActivities.map(a => ({
        ...a,
        credits: a.credits * 1.5,
      }))
      return data
    })(),
  },
}
