"use client"

import { RadialBarChart, RadialBar, Legend, ResponsiveContainer, PolarAngleAxis } from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

interface ComplianceRadialProgressProps {
  title: string
  description?: string
  completedCredits: number
  requiredCredits: number
  category?: string
}

export function ComplianceRadialProgress({
  title,
  description,
  completedCredits,
  requiredCredits,
  category = "CME Credits",
}: ComplianceRadialProgressProps) {
  const percentage = Math.min(Math.round((completedCredits / requiredCredits) * 100), 100)

  const data = [
    {
      name: category,
      value: percentage,
      fill: getColorByPercentage(percentage),
    },
  ]

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {description && <CardDescription>{description}</CardDescription>}
      </CardHeader>
      <CardContent>
        <div className="flex items-center justify-center">
          <ResponsiveContainer width="100%" height={200}>
            <RadialBarChart
              cx="50%"
              cy="50%"
              innerRadius="60%"
              outerRadius="90%"
              barSize={20}
              data={data}
              startAngle={90}
              endAngle={-270}
            >
              <PolarAngleAxis
                type="number"
                domain={[0, 100]}
                angleAxisId={0}
                tick={false}
              />
              <RadialBar
                background
                dataKey="value"
                cornerRadius={10}
                label={{
                  position: 'center',
                  fill: 'hsl(var(--foreground))',
                  fontSize: '2rem',
                  fontWeight: 'bold',
                  formatter: (value: number) => `${value}%`,
                }}
              />
            </RadialBarChart>
          </ResponsiveContainer>
        </div>
        <div className="mt-4 text-center">
          <p className="text-sm text-muted-foreground">
            {completedCredits} of {requiredCredits} {category}
          </p>
          {percentage === 100 && (
            <p className="mt-2 text-sm font-medium text-success">
              ✓ Requirement met
            </p>
          )}
          {percentage < 100 && percentage >= 80 && (
            <p className="mt-2 text-sm font-medium text-warning">
              ⚠ Almost there
            </p>
          )}
          {percentage < 80 && (
            <p className="mt-2 text-sm font-medium text-destructive">
              {requiredCredits - completedCredits} {category} remaining
            </p>
          )}
        </div>
      </CardContent>
    </Card>
  )
}

function getColorByPercentage(percentage: number): string {
  if (percentage >= 100) return 'hsl(var(--success))' // Green
  if (percentage >= 80) return 'hsl(var(--warning))' // Amber
  if (percentage >= 50) return 'hsl(var(--secondary))' // Blue
  return 'hsl(var(--destructive))' // Red
}
