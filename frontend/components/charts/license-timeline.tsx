"use client"

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, Legend } from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { format, differenceInDays, parseISO } from 'date-fns'

interface License {
  state: string
  license_type: string
  expiration_date: string | Date
  status?: string
}

interface LicenseTimelineProps {
  licenses: License[]
  title?: string
  description?: string
}

export function LicenseTimeline({
  licenses,
  title = "License Expiration Timeline",
  description = "Days until license expiration",
}: LicenseTimelineProps) {
  const today = new Date()

  const data = licenses.map((license) => {
    const expirationDate = typeof license.expiration_date === 'string'
      ? parseISO(license.expiration_date)
      : license.expiration_date

    const daysUntilExpiration = differenceInDays(expirationDate, today)

    return {
      name: `${license.state} ${license.license_type}`,
      days: Math.max(daysUntilExpiration, 0),
      expirationDate,
      status: license.status || 'active',
      color: getColorByDays(daysUntilExpiration),
    }
  }).sort((a, b) => a.days - b.days) // Sort by closest expiration first

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload
      return (
        <div className="rounded-lg border bg-popover p-3 shadow-md">
          <p className="font-semibold">{data.name}</p>
          <p className="text-sm text-muted-foreground">
            Expires: {format(data.expirationDate, 'MMM dd, yyyy')}
          </p>
          <p className="text-sm">
            {data.days === 0 ? 'Expired' : `${data.days} days remaining`}
          </p>
        </div>
      )
    }
    return null
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {description && <CardDescription>{description}</CardDescription>}
      </CardHeader>
      <CardContent>
        {licenses.length === 0 ? (
          <div className="flex h-[300px] items-center justify-center text-muted-foreground">
            No licenses to display
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={data}
              layout="vertical"
              margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
              <XAxis type="number" />
              <YAxis
                dataKey="name"
                type="category"
                width={120}
                tick={{ fontSize: 12 }}
              />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="days" radius={[0, 4, 4, 0]}>
                {data.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
        <div className="mt-4 flex justify-center gap-4 text-xs">
          <div className="flex items-center gap-1">
            <div className="h-3 w-3 rounded" style={{ backgroundColor: 'hsl(var(--destructive))' }} />
            <span>Urgent (&lt;30 days)</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="h-3 w-3 rounded" style={{ backgroundColor: 'hsl(var(--warning))' }} />
            <span>Soon (30-90 days)</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="h-3 w-3 rounded" style={{ backgroundColor: 'hsl(var(--success))' }} />
            <span>Good (&gt;90 days)</span>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function getColorByDays(days: number): string {
  if (days <= 0) return 'hsl(var(--destructive))' // Expired
  if (days <= 30) return 'hsl(var(--destructive))' // Urgent
  if (days <= 90) return 'hsl(var(--warning))' // Soon
  return 'hsl(var(--success))' // Good
}
