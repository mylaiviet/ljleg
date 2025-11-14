/**
 * Compliance Dashboard Storybook Story
 *
 * Interactive preview of the Compliance Dashboard with CME tracking.
 * Shows state-specific requirements and progress tracking.
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { generateProviderDashboardData } from '@/lib/mock-data'

const ComplianceDashboard = ({ data }: { data: ReturnType<typeof generateProviderDashboardData> }) => {
  const { user, licenses, cmeActivities, requirements } = data

  // Calculate compliance metrics by state
  const complianceByState = licenses.map(license => {
    const requirement = requirements.find(r => r.state_code === license.state)
    const stateActivities = cmeActivities.filter(a => a.state === license.state || a.state === null)
    const totalCredits = stateActivities.reduce((sum, a) => sum + a.credits, 0)
    const required = requirement?.total_hours_required || 50
    const gap = required - totalCredits
    const percentage = Math.min((totalCredits / required) * 100, 100)
    const status = gap <= 0 ? 'complete' : gap <= 5 ? 'warning' : 'deficit'

    return {
      state: license.state,
      required,
      earned: totalCredits,
      gap,
      percentage,
      status,
      requirement,
    }
  })

  // Overall compliance score
  const overallCompliance = complianceByState.reduce((sum, s) => sum + s.percentage, 0) / complianceByState.length

  // CME by category
  const categoryCounts = cmeActivities.reduce((acc, activity) => {
    acc[activity.category] = (acc[activity.category] || 0) + activity.credits
    return acc
  }, {} as Record<string, number>)

  const topCategories = Object.entries(categoryCounts)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 5)

  // Content-specific requirements (mock)
  const contentRequirements = [
    {
      name: 'Opioid Prescribing (CA)',
      required: 4,
      completed: cmeActivities.filter(a => a.category === 'Opioid Prescribing' && a.state === 'CA').reduce((s, a) => s + a.credits, 0),
      status: 'complete' as const,
    },
    {
      name: 'Medical Ethics (TX)',
      required: 2,
      completed: cmeActivities.filter(a => a.category === 'Medical Ethics' && a.state === 'TX').reduce((s, a) => s + a.credits, 0),
      status: 'complete' as const,
    },
    {
      name: 'Pain Management (NY)',
      required: 3,
      completed: cmeActivities.filter(a => a.category === 'Pain Management' && a.state === 'NY').reduce((s, a) => s + a.credits, 0),
      status: 'deficit' as const,
    },
  ]

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">CME Compliance Dashboard</h1>
          <p className="text-gray-600 mt-2">Track your continuing education requirements across all states</p>
        </div>

        {/* Overall Compliance Score */}
        <div className="bg-white rounded-lg shadow mb-8 p-8">
          <div className="text-center">
            <h2 className="text-xl font-bold text-gray-900 mb-4">Overall Compliance Score</h2>
            <div className="relative inline-flex items-center justify-center w-48 h-48">
              <svg className="transform -rotate-90 w-48 h-48">
                <circle
                  cx="96"
                  cy="96"
                  r="80"
                  stroke="currentColor"
                  strokeWidth="12"
                  fill="transparent"
                  className="text-gray-200"
                />
                <circle
                  cx="96"
                  cy="96"
                  r="80"
                  stroke="currentColor"
                  strokeWidth="12"
                  fill="transparent"
                  strokeDasharray={`${2 * Math.PI * 80}`}
                  strokeDashoffset={`${2 * Math.PI * 80 * (1 - overallCompliance / 100)}`}
                  className={
                    overallCompliance >= 90
                      ? 'text-green-600'
                      : overallCompliance >= 70
                      ? 'text-yellow-600'
                      : 'text-red-600'
                  }
                  strokeLinecap="round"
                />
              </svg>
              <div className="absolute">
                <div className="text-4xl font-bold">{overallCompliance.toFixed(0)}%</div>
                <div className="text-sm text-gray-600">Compliant</div>
              </div>
            </div>
          </div>
        </div>

        {/* State Requirements vs Earned */}
        <div className="bg-white rounded-lg shadow mb-8">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">State Requirements vs Earned</h2>
          </div>
          <div className="p-6">
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">State</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Required</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Earned</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Gap</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {complianceByState.map(comp => (
                    <tr key={comp.state} className="border-b hover:bg-gray-50">
                      <td className="py-3 px-4 font-medium">{comp.state}</td>
                      <td className="py-3 px-4">{comp.required} hrs</td>
                      <td className="py-3 px-4 font-semibold">{comp.earned.toFixed(1)} hrs</td>
                      <td className="py-3 px-4">
                        <span className={comp.gap > 0 ? 'text-red-600 font-bold' : 'text-green-600 font-bold'}>
                          {comp.gap > 0 ? `-${comp.gap.toFixed(1)}` : `+${Math.abs(comp.gap).toFixed(1)}`}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        {comp.status === 'complete' && (
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                            ✓ Complete
                          </span>
                        )}
                        {comp.status === 'warning' && (
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                            ⚠ Almost There
                          </span>
                        )}
                        {comp.status === 'deficit' && (
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                            ✗ Deficit
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Two Column Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          {/* CME Categories Breakdown */}
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b">
              <h2 className="text-xl font-bold text-gray-900">CME by Category</h2>
            </div>
            <div className="p-6">
              <div className="space-y-4">
                {topCategories.map(([category, hours]) => {
                  const totalHours = Object.values(categoryCounts).reduce((a, b) => a + b, 0)
                  const percentage = (hours / totalHours) * 100

                  return (
                    <div key={category}>
                      <div className="flex justify-between mb-2">
                        <span className="font-medium">{category}</span>
                        <span className="text-gray-600">{hours.toFixed(1)} hrs</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-blue-600 h-2 rounded-full transition-all"
                          style={{ width: `${percentage}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>

          {/* Content-Specific Requirements */}
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b">
              <h2 className="text-xl font-bold text-gray-900">Content-Specific Requirements</h2>
              <p className="text-sm text-gray-600 mt-1">Special topic requirements by state</p>
            </div>
            <div className="p-6">
              <div className="space-y-4">
                {contentRequirements.map(req => (
                  <div key={req.name} className="border-l-4 border-blue-600 pl-4">
                    <div className="flex justify-between items-start mb-2">
                      <div className="font-medium">{req.name}</div>
                      {req.completed >= req.required ? (
                        <span className="text-green-600 font-bold">✓</span>
                      ) : (
                        <span className="text-red-600 font-bold">✗</span>
                      )}
                    </div>
                    <div className="text-sm text-gray-600 mb-1">
                      {req.completed.toFixed(1)} / {req.required} hours
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full ${
                          req.completed >= req.required ? 'bg-green-600' : 'bg-yellow-600'
                        }`}
                        style={{ width: `${Math.min((req.completed / req.required) * 100, 100)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Recent CME Activities */}
        <div className="bg-white rounded-lg shadow">
          <div className="p-6 border-b">
            <h2 className="text-xl font-bold text-gray-900">Recent CME Activities</h2>
          </div>
          <div className="p-6">
            <div className="space-y-3">
              {cmeActivities
                .sort((a, b) => new Date(b.completion_date).getTime() - new Date(a.completion_date).getTime())
                .slice(0, 10)
                .map(activity => (
                  <div key={activity.id} className="flex items-center justify-between border-b pb-3">
                    <div className="flex-1">
                      <div className="font-medium">{activity.title}</div>
                      <div className="text-sm text-gray-600">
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
                ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

const meta = {
  title: 'Dashboards/Compliance Dashboard',
  component: ComplianceDashboard,
  parameters: {
    layout: 'fullscreen',
    docs: {
      description: {
        component:
          'Deep dive into CME compliance and requirements. Shows state-specific requirements, category breakdown, and content-specific tracking.',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta<typeof ComplianceDashboard>

export default meta
type Story = StoryObj<typeof meta>

// Default story
export const Default: Story = {
  args: {
    data: generateProviderDashboardData(),
  },
}

// High compliance (>90%)
export const HighCompliance: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      // Boost credits to ensure high compliance
      data.cmeActivities = data.cmeActivities.map(a => ({
        ...a,
        credits: a.credits * 1.5,
      }))
      return data
    })(),
  },
}

// Low compliance with deficits
export const LowCompliance: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      // Reduce credits to show deficits
      data.cmeActivities = data.cmeActivities.slice(0, 15)
      return data
    })(),
  },
}

// Multiple states with mixed compliance
export const MultiStateCompliance: Story = {
  args: {
    data: (() => {
      const data = generateProviderDashboardData()
      // Add more licenses and varied activities
      return data
    })(),
  },
}
