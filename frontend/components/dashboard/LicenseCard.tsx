/**
 * Reusable License Card Component
 *
 * Displays a single license with status, expiration, and expandable details.
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import { ReactNode, useState } from 'react'

export interface LicenseCardProps {
  state: string
  licenseType: string
  licenseNumber: string
  expirationDate: Date
  status: 'active' | 'expired' | 'inactive' | 'suspended'
  expandedContent?: ReactNode
  onClick?: () => void
}

export function LicenseCard({
  state,
  licenseType,
  licenseNumber,
  expirationDate,
  status,
  expandedContent,
  onClick,
}: LicenseCardProps) {
  const [isExpanded, setIsExpanded] = useState(false)

  const daysUntil = Math.floor((expirationDate.getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24))
  const urgency = daysUntil < 30 ? 'red' : daysUntil < 90 ? 'yellow' : 'green'

  const urgencyColors = {
    red: 'bg-red-100 text-red-800 border-red-300 hover:bg-red-200',
    yellow: 'bg-yellow-100 text-yellow-800 border-yellow-300 hover:bg-yellow-200',
    green: 'bg-green-100 text-green-800 border-green-300 hover:bg-green-200',
  }

  const handleClick = () => {
    if (expandedContent) {
      setIsExpanded(!isExpanded)
    }
    onClick?.()
  }

  return (
    <div
      className={`border-l-4 p-4 rounded cursor-pointer transition-all ${urgencyColors[urgency]}`}
      onClick={handleClick}
    >
      <div className="flex justify-between items-start">
        <div className="flex-1">
          <div className="font-semibold text-lg">
            {state} - {licenseType}
          </div>
          <div className="text-sm mt-1">License #{licenseNumber}</div>
          <div className="text-sm mt-1">
            Expires: {expirationDate.toLocaleDateString()} ({daysUntil} days)
          </div>
        </div>
        <div className="flex flex-col items-end">
          <div className="text-sm font-medium uppercase">{status}</div>
          {expandedContent && (
            <div className="text-xs text-gray-600 mt-1">
              {isExpanded ? '▲ Collapse' : '▼ Expand'}
            </div>
          )}
        </div>
      </div>

      {/* Expanded Content */}
      {isExpanded && expandedContent && (
        <div className="mt-4 pt-4 border-t border-gray-300 animate-fadeIn">
          {expandedContent}
        </div>
      )}
    </div>
  )
}
