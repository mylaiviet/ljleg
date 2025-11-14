/**
 * Reusable Metric Card Component
 *
 * A modular card component that can be used anywhere in dashboards.
 * Features: hover tooltips, click handlers, custom colors
 *
 * @author Claude Code
 * @session MOCK-DASH-001
 */

import { ReactNode, useState } from 'react'

export interface MetricCardProps {
  title: string
  value: string | number
  subtitle?: string
  icon?: string
  color?: 'green' | 'yellow' | 'blue' | 'purple' | 'red' | 'gray'
  tooltip?: ReactNode
  onClick?: () => void
  className?: string
}

const colorClasses = {
  green: 'text-green-600',
  yellow: 'text-yellow-600',
  blue: 'text-blue-600',
  purple: 'text-purple-600',
  red: 'text-red-600',
  gray: 'text-gray-600',
}

export function MetricCard({
  title,
  value,
  subtitle,
  icon,
  color = 'blue',
  tooltip,
  onClick,
  className = '',
}: MetricCardProps) {
  const [isHovered, setIsHovered] = useState(false)

  return (
    <div
      className={`bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-all relative ${className}`}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      onClick={onClick}
    >
      {icon && <div className="text-2xl mb-2">{icon}</div>}
      <div className="text-sm text-gray-600 mb-1">{title}</div>
      <div className={`text-3xl font-bold ${colorClasses[color]}`}>{value}</div>
      {subtitle && <div className="text-xs text-gray-500 mt-1">{subtitle}</div>}

      {/* Tooltip */}
      {tooltip && isHovered && (
        <div className="absolute z-10 top-full left-0 mt-2 bg-gray-900 text-white text-sm rounded-lg shadow-lg p-4">
          {tooltip}
        </div>
      )}
    </div>
  )
}
