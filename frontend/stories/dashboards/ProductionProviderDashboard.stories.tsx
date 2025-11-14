/**
 * PRODUCTION Provider Priority Dashboard
 *
 * Priority-first design showing:
 * 1. CRITICAL ALERTS at top (immediate action required)
 * 2. COMPLIANCE HEALTH SCORE (overall status at a glance)
 * 3. STATE-BY-STATE SNAPSHOT (expandable cards with quick actions)
 *
 * Design Principles:
 * - Urgency-based hierarchy (red/yellow/green)
 * - Action-oriented (every alert has button)
 * - Progressive disclosure (expand for details)
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateProviderDashboardData } from '@/lib/mock-data'
import { useMemo, useState } from 'react'

function ProductionProviderDashboard() {
  const data = generateProviderDashboardData()
  const { user, licenses, cmeActivities, documents, requirements } = data
  const [expandedState, setExpandedState] = useState<string | null>(null)

  // Calculate critical alerts
  const criticalAlerts = useMemo(() => {
    const alerts: Array<{
      type: 'license' | 'cme' | 'dea' | 'document'
      severity: 'critical' | 'warning'
      message: string
      state?: string
      action: string
      actionLabel: string
    }> = []

    // Check licenses expiring soon
    licenses.forEach(license => {
      const daysUntilExpiration = Math.floor(
        (new Date(license.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
      )

      if (daysUntilExpiration < 30 && daysUntilExpiration >= 0) {
        alerts.push({
          type: 'license',
          severity: 'critical',
          message: `${license.state} ${license.license_type} License expires in ${daysUntilExpiration} days`,
          state: license.state,
          action: 'renew',
          actionLabel: 'Renew Now'
        })
      } else if (daysUntilExpiration < 90 && daysUntilExpiration >= 30) {
        alerts.push({
          type: 'license',
          severity: 'warning',
          message: `${license.state} ${license.license_type} License expires in ${daysUntilExpiration} days`,
          state: license.state,
          action: 'remind',
          actionLabel: 'Set Reminder'
        })
      }
    })

    // Check CME deficits
    requirements.forEach(req => {
      const deficit = req.required - req.earned
      if (deficit > 5) {
        alerts.push({
          type: 'cme',
          severity: 'critical',
          message: `${req.state} CME Deficit: Need ${deficit.toFixed(1)} more hours`,
          state: req.state,
          action: 'add-cme',
          actionLabel: 'Add CME'
        })
      } else if (deficit > 0) {
        alerts.push({
          type: 'cme',
          severity: 'warning',
          message: `${req.state} CME: ${deficit.toFixed(1)} hours remaining`,
          state: req.state,
          action: 'view-requirements',
          actionLabel: 'View Requirements'
        })
      }
    })

    // Sort by severity (critical first)
    return alerts.sort((a, b) => {
      if (a.severity === 'critical' && b.severity === 'warning') return -1
      if (a.severity === 'warning' && b.severity === 'critical') return 1
      return 0
    })
  }, [licenses, requirements])

  // Calculate overall health score (0-100)
  const healthScore = useMemo(() => {
    let score = 100
    let breakdown = {
      licenses: 100,
      cme: 100,
      documents: 100,
      overall: 100
    }

    // License scoring (40% of total)
    const expiredLicenses = licenses.filter(l => new Date(l.expiration_date) < new Date()).length
    const expiringLicenses = licenses.filter(l => {
      const days = Math.floor((new Date(l.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
      return days < 90 && days >= 0
    }).length
    breakdown.licenses = Math.max(0, 100 - (expiredLicenses * 30) - (expiringLicenses * 10))
    score -= (40 * (100 - breakdown.licenses) / 100)

    // CME scoring (40% of total)
    const totalDeficit = requirements.reduce((sum, req) => {
      return sum + Math.max(0, req.required - req.earned)
    }, 0)
    const avgDeficit = totalDeficit / requirements.length
    breakdown.cme = Math.max(0, 100 - (avgDeficit * 5))
    score -= (40 * (100 - breakdown.cme) / 100)

    // Document scoring (20% of total)
    const pendingDocs = documents.filter(d => d.document_status === 'review').length
    breakdown.documents = Math.max(0, 100 - (pendingDocs * 5))
    score -= (20 * (100 - breakdown.documents) / 100)

    breakdown.overall = Math.round(score)
    return breakdown
  }, [licenses, requirements, documents])

  const healthColor = healthScore.overall >= 85 ? 'green' : healthScore.overall >= 70 ? 'yellow' : 'red'
  const healthLabel = healthScore.overall >= 85 ? 'EXCELLENT' : healthScore.overall >= 70 ? 'GOOD' : 'NEEDS ATTENTION'

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-8 py-6">
          <h1 className="text-3xl font-bold text-gray-900">Welcome, Dr. {user.last_name}</h1>
          <p className="text-gray-600 mt-1">Your Credential Dashboard</p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-8 py-8 space-y-6">
        {/* CRITICAL ALERTS SECTION */}
        {criticalAlerts.length > 0 ? (
          <div className="bg-white border-l-4 border-red-500 shadow-lg rounded-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold text-red-700 flex items-center">
                <span className="text-2xl mr-2">🚨</span>
                URGENT ACTIONS REQUIRED ({criticalAlerts.filter(a => a.severity === 'critical').length})
              </h2>
            </div>
            <div className="space-y-3">
              {criticalAlerts.map((alert, idx) => (
                <div
                  key={idx}
                  className={`p-4 rounded-lg border-l-4 ${
                    alert.severity === 'critical'
                      ? 'bg-red-50 border-red-500'
                      : 'bg-yellow-50 border-yellow-500'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center space-x-2 mb-2">
                        <span className="text-lg">
                          {alert.severity === 'critical' ? '⚠️' : '⏰'}
                        </span>
                        <span className="font-semibold text-gray-900">{alert.message}</span>
                      </div>
                    </div>
                    <div className="flex space-x-2 ml-4">
                      <button
                        className={`px-4 py-2 rounded-lg font-medium ${
                          alert.severity === 'critical'
                            ? 'bg-red-600 hover:bg-red-700 text-white'
                            : 'bg-yellow-600 hover:bg-yellow-700 text-white'
                        }`}
                      >
                        {alert.actionLabel}
                      </button>
                      <button className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-700 rounded-lg font-medium">
                        Remind Me
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="bg-green-50 border-l-4 border-green-500 shadow rounded-lg p-6">
            <div className="flex items-center">
              <span className="text-3xl mr-3">✅</span>
              <div>
                <h2 className="text-xl font-bold text-green-700">All Credentials Current</h2>
                <p className="text-green-600 mt-1">No urgent actions required at this time</p>
              </div>
            </div>
          </div>
        )}

        {/* COMPLIANCE HEALTH SCORE */}
        <div className="bg-white shadow-lg rounded-lg p-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-6">Overall Credential Health</h2>

          <div className="flex items-center justify-between mb-8">
            <div>
              <div className="flex items-center space-x-4">
                <div className="text-6xl font-bold text-gray-900">{healthScore.overall}%</div>
                <div>
                  <div className={`text-2xl font-bold ${
                    healthColor === 'green' ? 'text-green-600' :
                    healthColor === 'yellow' ? 'text-yellow-600' :
                    'text-red-600'
                  }`}>
                    {healthLabel}
                  </div>
                  <div className="text-gray-600">Credential Status</div>
                </div>
              </div>
            </div>
            <div className="text-right">
              <button className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium">
                View Full Report
              </button>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="mb-8">
            <div className="h-4 bg-gray-200 rounded-full overflow-hidden">
              <div
                className={`h-full transition-all duration-500 ${
                  healthColor === 'green' ? 'bg-green-500' :
                  healthColor === 'yellow' ? 'bg-yellow-500' :
                  'bg-red-500'
                }`}
                style={{ width: `${healthScore.overall}%` }}
              />
            </div>
            <div className="flex justify-between text-xs text-gray-500 mt-1">
              <span>0%</span>
              <span>50%</span>
              <span>100%</span>
            </div>
          </div>

          {/* Breakdown */}
          <div className="grid grid-cols-3 gap-6">
            <div className="text-center p-4 bg-gray-50 rounded-lg">
              <div className="text-3xl font-bold text-gray-900">{healthScore.licenses}%</div>
              <div className="text-sm text-gray-600 mt-1">License Status</div>
              <div className="text-xs text-gray-500 mt-1">
                {licenses.filter(l => l.status === 'active').length} active
              </div>
            </div>
            <div className="text-center p-4 bg-gray-50 rounded-lg">
              <div className="text-3xl font-bold text-gray-900">{healthScore.cme}%</div>
              <div className="text-sm text-gray-600 mt-1">CME Compliance</div>
              <div className="text-xs text-gray-500 mt-1">
                {cmeActivities.reduce((sum, a) => sum + a.credits, 0).toFixed(1)} credits earned
              </div>
            </div>
            <div className="text-center p-4 bg-gray-50 rounded-lg">
              <div className="text-3xl font-bold text-gray-900">{healthScore.documents}%</div>
              <div className="text-sm text-gray-600 mt-1">Documents</div>
              <div className="text-xs text-gray-500 mt-1">
                {documents.filter(d => d.document_status === 'approved').length} approved
              </div>
            </div>
          </div>
        </div>

        {/* STATE-BY-STATE SNAPSHOT */}
        <div className="bg-white shadow-lg rounded-lg p-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-6">State-by-State Credential Status</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {licenses.map(license => {
              const cmeReq = requirements.find(r => r.state === license.state)
              const daysUntilExpiration = Math.floor(
                (new Date(license.expiration_date).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)
              )

              const urgency = daysUntilExpiration < 30 ? 'critical' : daysUntilExpiration < 90 ? 'warning' : 'good'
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
          </div>
        </div>
      </div>
    </div>
  )
}

const meta = {
  title: 'Dashboards/Production Provider Dashboard',
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component:
          '🏥 **Production Provider Dashboard** - Priority-first design showing critical alerts, overall health score, and state-by-state credential status. Ready for production implementation!',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta

export default meta

export const Default: StoryObj = {
  render: () => <ProductionProviderDashboard />,
  parameters: {
    docs: {
      description: {
        story: '✨ Complete production-ready provider dashboard with urgency-based alerts, health scoring, and actionable state cards.',
      },
    },
  },
}
