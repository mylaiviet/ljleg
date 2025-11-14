"use client"

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Area,
  AreaChart,
} from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { format, subMonths } from 'date-fns'

interface ComplianceTrendData {
  month: string
  cmeCredits: number
  licensesActive: number
  complianceScore: number
}

interface ComplianceTrendProps {
  data?: ComplianceTrendData[]
  title?: string
  description?: string
  months?: number
}

export function ComplianceTrend({
  data,
  title = "Compliance Trend",
  description = "6-month compliance overview",
  months = 6,
}: ComplianceTrendProps) {
  // Generate mock data if none provided
  const trendData = data || generateMockData(months)

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="rounded-lg border bg-popover p-3 shadow-md">
          <p className="font-semibold">{label}</p>
          {payload.map((entry: any, index: number) => (
            <p key={index} className="text-sm" style={{ color: entry.color }}>
              {entry.name}: {entry.value}
              {entry.dataKey === 'complianceScore' && '%'}
            </p>
          ))}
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
        {trendData.length === 0 ? (
          <div className="flex h-[300px] items-center justify-center text-muted-foreground">
            No compliance data to display
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart
              data={trendData}
              margin={{ top: 10, right: 30, left: 0, bottom: 0 }}
            >
              <defs>
                <linearGradient id="colorScore" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.8} />
                  <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0.1} />
                </linearGradient>
                <linearGradient id="colorCME" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="hsl(var(--secondary))" stopOpacity={0.8} />
                  <stop offset="95%" stopColor="hsl(var(--secondary))" stopOpacity={0.1} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
              <XAxis
                dataKey="month"
                tick={{ fontSize: 12 }}
                tickLine={false}
              />
              <YAxis
                yAxisId="left"
                tick={{ fontSize: 12 }}
                tickLine={false}
                axisLine={false}
              />
              <YAxis
                yAxisId="right"
                orientation="right"
                domain={[0, 100]}
                tick={{ fontSize: 12 }}
                tickLine={false}
                axisLine={false}
                tickFormatter={(value) => `${value}%`}
              />
              <Tooltip content={<CustomTooltip />} />
              <Legend
                wrapperStyle={{ fontSize: '12px' }}
                iconType="circle"
              />
              <Area
                yAxisId="left"
                type="monotone"
                dataKey="cmeCredits"
                stroke="hsl(var(--secondary))"
                fill="url(#colorCME)"
                name="CME Credits"
              />
              <Area
                yAxisId="right"
                type="monotone"
                dataKey="complianceScore"
                stroke="hsl(var(--primary))"
                fill="url(#colorScore)"
                name="Compliance Score"
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  )
}

function generateMockData(months: number): ComplianceTrendData[] {
  const data: ComplianceTrendData[] = []
  const today = new Date()

  for (let i = months - 1; i >= 0; i--) {
    const month = subMonths(today, i)
    data.push({
      month: format(month, 'MMM yyyy'),
      cmeCredits: Math.floor(Math.random() * 20) + 10,
      licensesActive: Math.floor(Math.random() * 3) + 1,
      complianceScore: Math.floor(Math.random() * 30) + 70,
    })
  }

  return data
}
