"use client"

import { useState } from "react"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { StateStatusCard } from "@/components/compliance/state-status-card"
import { GapAnalysis } from "@/components/compliance/gap-analysis"
import {
  useComplianceStatus,
  useComplianceSummaryReport,
  downloadActivitiesCSV,
} from "@/hooks/use-compliance"
import { ComplianceRadialProgress, LicenseTimeline, ComplianceTrend } from "@/components/charts"
import { Download, FileText } from "lucide-react"
import type { ComplianceStatusResponse } from "@/lib/types"

/**
 * Overall compliance status summary card.
 *
 * @param data - Compliance status data
 */
function OverallStatusCard({ data }: { data: ComplianceStatusResponse }) {
  return (
    <Card className="w-full">
      <CardHeader>
        <CardTitle className="text-navy-blue">Overall Compliance Status</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center">
            <p className="text-2xl font-bold">{data.total_licenses}</p>
            <p className="text-sm text-muted-foreground">Total Licenses</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-green-600 dark:text-green-400">
              {data.compliant_count}
            </p>
            <p className="text-sm text-muted-foreground">Compliant</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-yellow-600 dark:text-yellow-400">
              {data.at_risk_count}
            </p>
            <p className="text-sm text-muted-foreground">At Risk</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-red-600 dark:text-red-400">
              {data.non_compliant_count}
            </p>
            <p className="text-sm text-muted-foreground">Non-Compliant</p>
          </div>
        </div>
        <div className="mt-6 pt-6 border-t flex items-center justify-between">
          <div>
            <p className="text-sm text-muted-foreground">Overall Status</p>
            <p className="text-lg font-semibold mt-1">
              {data.overall_status
                .split("-")
                .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
                .join(" ")}
            </p>
          </div>
          <Badge
            className={
              data.overall_color === "green"
                ? "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200 border-green-300 dark:border-green-700"
                : data.overall_color === "yellow"
                  ? "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200 border-yellow-300 dark:border-yellow-700"
                  : "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200 border-red-300 dark:border-red-700"
            }
            variant="outline"
          >
            {data.overall_color.charAt(0).toUpperCase() + data.overall_color.slice(1)}
          </Badge>
        </div>
      </CardContent>
    </Card>
  )
}

/**
 * Compliance status tab content.
 */
function ComplianceStatusTab() {
  const { data, isLoading, error } = useComplianceStatus()

  if (isLoading) {
    return (
      <div className="w-full" role="status" aria-label="Loading compliance status">
        <LoadingSpinner />
      </div>
    )
  }

  if (error) {
    return (
      <ErrorDisplay
        error={
          error instanceof Error ? error.message : "Failed to load compliance status"
        }
      />
    )
  }

  if (!data || !data.states || data.states.length === 0) {
    return (
      <div
        className="text-center py-8 text-muted-foreground"
        role="status"
        aria-label="No compliance data"
      >
        <p>No compliance data available</p>
        <p className="text-sm mt-2">
          Add licenses and CME activities to see compliance status.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <OverallStatusCard data={data} />

      {/* Visual Charts Section */}
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        <ComplianceRadialProgress
          title="CME Compliance"
          description="Overall CME progress"
          completedCredits={
            data.states.reduce((sum, s) => sum + s.cme_earned, 0)
          }
          requiredCredits={
            data.states.reduce((sum, s) => sum + s.cme_required, 0)
          }
        />
        <div className="lg:col-span-2">
          <LicenseTimeline
            licenses={data.states.map((state) => ({
              state: state.state,
              license_type: state.license_type || 'MD',
              expiration_date: state.expiration_date,
              status: 'active',
            }))}
          />
        </div>
      </div>

      <ComplianceTrend />

      <div>
        <h2 className="text-2xl font-bold tracking-tight mb-4 shimmer-header-once">
          Per-State Compliance
        </h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {data.states.map((state) => (
            <StateStatusCard
              key={`${state.state}-${state.license_id}`}
              state={state}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

/**
 * Main compliance dashboard page.
 *
 * Provides overview of compliance status, gap analysis, and export options.
 * This is the primary dashboard landing page for authenticated users.
 */
function ComplianceDashboardContent() {
  const [isDownloadingCSV, setIsDownloadingCSV] = useState(false)
  const { data: summaryData, isLoading: isLoadingSummary } =
    useComplianceSummaryReport()

  const handleDownloadCSV = async () => {
    setIsDownloadingCSV(true)
    try {
      await downloadActivitiesCSV()
    } catch (error) {
      console.error("Failed to download CSV:", error)
      alert("Failed to download CSV. Please try again.")
    } finally {
      setIsDownloadingCSV(false)
    }
  }

  const handleDownloadSummary = () => {
    if (!summaryData) {
      alert("Summary report not available")
      return
    }

    // Create a simple text summary report
    const reportLines = [
      "Compliance Summary Report",
      `Generated: ${summaryData.generated_at}`,
      "",
      `Total Licenses: ${summaryData.total_licenses}`,
      `Compliant Licenses: ${summaryData.compliant_licenses}`,
      "",
      "Per-State Status:",
      "",
    ]

    summaryData.states.forEach((state) => {
      reportLines.push(
        `${state.state_name} (${state.state}):`,
        `  Status: ${state.compliance_status}`,
        `  CME: ${state.total_cme_earned.toFixed(1)} / ${state.total_cme_required.toFixed(1)} hours (${state.cme_percentage.toFixed(1)}%)`,
        `  Expiration: ${state.expiration_date}`,
        `  Days Until Expiration: ${state.days_until_expiration}`,
        ""
      )
    })

    const reportText = reportLines.join("\n")
    const blob = new Blob([reportText], { type: "text/plain" })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement("a")
    a.href = url
    a.download = `compliance_summary_${summaryData.generated_at}.txt`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    window.URL.revokeObjectURL(url)
  }

  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      <div className="mb-8">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight shimmer-header-once">
              Compliance Dashboard
            </h1>
            <p className="text-muted-foreground mt-2">
              Monitor your credential compliance status and CME requirements
            </p>
          </div>
          <div className="flex gap-2 flex-wrap">
            <Button
              variant="outline"
              onClick={handleDownloadCSV}
              disabled={isDownloadingCSV}
              aria-label="Download CME activities CSV"
              className="flex-1 sm:flex-none"
            >
              <Download className="mr-2 h-4 w-4" />
              {isDownloadingCSV ? "Downloading..." : "Export CSV"}
            </Button>
            <Button
              variant="outline"
              onClick={handleDownloadSummary}
              disabled={isLoadingSummary}
              aria-label="Download compliance summary report"
              className="flex-1 sm:flex-none"
            >
              <FileText className="mr-2 h-4 w-4" />
              Summary Report
            </Button>
          </div>
        </div>
      </div>

      <Tabs defaultValue="status" className="w-full">
        <TabsList className="grid w-full grid-cols-2 mb-6">
          <TabsTrigger value="status">Compliance Status</TabsTrigger>
          <TabsTrigger value="gap-analysis">Gap Analysis</TabsTrigger>
        </TabsList>

        <TabsContent value="status" className="mt-6">
          <ComplianceStatusTab />
        </TabsContent>

        <TabsContent value="gap-analysis" className="mt-6">
          <GapAnalysis />
        </TabsContent>
      </Tabs>
    </div>
  )
}

/**
 * Dashboard page.
 *
 * Main dashboard landing page showing compliance status and overview.
 * Protected route wrapper and DashboardLayout are handled by parent layout.tsx.
 */
export default function DashboardPage() {
  return <ComplianceDashboardContent />
}
