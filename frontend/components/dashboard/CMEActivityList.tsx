/**
 * Reusable CME Activity List Component
 *
 * Displays a list of CME activities with sorting and filtering.
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import { MockCMEActivity } from '@/lib/mock-data'

export interface CMEActivityListProps {
  activities: MockCMEActivity[]
  showState?: boolean
  maxItems?: number
  onActivityClick?: (activity: MockCMEActivity) => void
}

export function CMEActivityList({
  activities,
  showState = true,
  maxItems,
  onActivityClick,
}: CMEActivityListProps) {
  const displayActivities = maxItems ? activities.slice(0, maxItems) : activities
  const totalCredits = activities.reduce((sum, a) => sum + a.credits, 0)

  return (
    <div>
      {/* Header with total */}
      <div className="flex justify-between items-center mb-4">
        <div className="text-sm text-gray-600">
          {activities.length} {activities.length === 1 ? 'activity' : 'activities'}
        </div>
        <div className="text-xl font-bold text-blue-600">
          {totalCredits.toFixed(1)} total credits
        </div>
      </div>

      {/* Activity List */}
      <div className="space-y-3">
        {displayActivities.length === 0 ? (
          <div className="text-center py-8 text-gray-500">No CME activities to display</div>
        ) : (
          displayActivities.map(activity => (
            <div
              key={activity.id}
              className="border-l-4 border-blue-500 pl-4 py-2 hover:bg-gray-50 rounded transition-colors cursor-pointer"
              onClick={() => onActivityClick?.(activity)}
            >
              <div className="flex justify-between items-start">
                <div className="flex-1">
                  <div className="font-medium">{activity.title}</div>
                  <div className="text-sm text-gray-600 mt-1">
                    {activity.provider} • {activity.category}
                    {showState && activity.state && ` • ${activity.state}`}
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
          ))
        )}
      </div>

      {/* Show more indicator */}
      {maxItems && activities.length > maxItems && (
        <div className="text-center mt-4 text-sm text-gray-600">
          + {activities.length - maxItems} more activities
        </div>
      )}
    </div>
  )
}
