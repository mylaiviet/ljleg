"use client"

import { useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { Button } from "@/components/ui/button"
import { useAuth } from "@/hooks/use-auth"
import { useProviderDashboardData } from "@/hooks/use-provider-dashboard-data"
import {
  Clock,
  AlertTriangle,
  CheckCircle,
  Eye,
  EyeOff,
  ChevronDown,
  ChevronUp,
} from "lucide-react"

/**
 * Provider Personal Dashboard - Credential & Compliance Tracking
 *
 * Displays individual provider's license status, CME progress by state,
 * document management pipeline, and upcoming deadlines
 *
 * @session 20251112-DASHBOARD-REAL-DATA
 * @governance CSV-tracked
 */

interface Filters {
  licenseStatus: string[]
  cmeCompliance: string[]
  expandedSections: {
    licenses: boolean
    cmeProgress: boolean
    documents: boolean
    deadlines: boolean
  }
}

function ProviderDashboardContent() {
  const { user } = useAuth()
  const { data, isLoading, error } = useProviderDashboardData()
  const [viewMode, setViewMode] = useState<"list" | "card">("list")
  const [filters, setFilters] = useState<Filters>({
    licenseStatus: [],
    cmeCompliance: [],
    expandedSections: {
      licenses: true,
      cmeProgress: true,
      documents: true,
      deadlines: true,
    },
  })

  const toggleSection = (section: keyof Filters["expandedSections"]) => {
    setFilters((prev) => ({
      ...prev,
      expandedSections: {
        ...prev.expandedSections,
        [section]: !prev.expandedSections[section],
      },
    }))
  }

  if (isLoading) {
    return (
      <div className="container mx-auto py-8 px-4">
        <LoadingSpinner />
      </div>
    )
  }

  if (error) {
    return (
      <div className="container mx-auto py-8 px-4">
        <ErrorDisplay error={error instanceof Error ? error.message : "Failed to load dashboard data"} />
      </div>
    )
  }

  if (!data) {
    return (
      <div className="container mx-auto py-8 px-4">
        <ErrorDisplay error="No data available" />
      </div>
    )
  }

  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">
              <span className="text-deep-teal">Provider</span>{" "}
              <span className="text-navy-blue">Dashboard</span>
            </h1>
            <p className="text-muted-foreground mt-2">
              Track your licenses, CME compliance, and credential renewal deadlines
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              variant={viewMode === "list" ? "default" : "outline"}
              size="sm"
              onClick={() => setViewMode("list")}
            >
              List View
            </Button>
            <Button
              variant={viewMode === "card" ? "default" : "outline"}
              size="sm"
              onClick={() => setViewMode("card")}
            >
              Card View
            </Button>
          </div>
        </div>
      </div>

      {/* Overview Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4 mb-8">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-navy-blue">Active Licenses</CardTitle>
            <CheckCircle className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{data.licenses.length}</div>
            <p className="text-xs text-muted-foreground">
              Across {data.activeStates} states
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-navy-blue">CME Credits</CardTitle>
            <CheckCircle className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{data.totalCMECreditsEarned}</div>
            <p className="text-xs text-muted-foreground">
              Total credits earned
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-navy-blue">CME Deficits</CardTitle>
            <AlertTriangle className="h-4 w-4 text-orange-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{data.cmeDeficits.length}</div>
            <p className="text-xs text-muted-foreground">
              States needing CME
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-navy-blue">Documents</CardTitle>
            <CheckCircle className="h-4 w-4 text-teal-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{data.documentStatusSummary.approved}</div>
            <p className="text-xs text-muted-foreground">
              Approved ({data.documentStatusSummary.total} total)
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Licenses Section */}
      <Card className="mb-6">
        <CardHeader>
          <button
            onClick={() => toggleSection("licenses")}
            className="w-full flex items-center justify-between"
          >
            <CardTitle className="text-navy-blue">Licenses ({data.licenses.length})</CardTitle>
            {filters.expandedSections.licenses ? (
              <ChevronUp className="h-5 w-5" />
            ) : (
              <ChevronDown className="h-5 w-5" />
            )}
          </button>
        </CardHeader>

        {filters.expandedSections.licenses && (
          <CardContent>
            {data.licenses.length === 0 ? (
              <p className="text-center text-muted-foreground py-4">No licenses found</p>
            ) : viewMode === "list" ? (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b">
                      <th className="text-left py-3 px-4 font-medium">State</th>
                      <th className="text-left py-3 px-4 font-medium">License #</th>
                      <th className="text-left py-3 px-4 font-medium">Type</th>
                      <th className="text-left py-3 px-4 font-medium">Status</th>
                      <th className="text-center py-3 px-4 font-medium">Expires</th>
                      <th className="text-center py-3 px-4 font-medium">Days Left</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.licenses.map((license) => (
                      <tr key={license.id} className="border-b hover:bg-gray-50">
                        <td className="py-3 px-4 font-medium">{license.state}</td>
                        <td className="py-3 px-4 font-mono text-xs">{license.licenseNumber}</td>
                        <td className="py-3 px-4">{license.licenseType}</td>
                        <td className="py-3 px-4">
                          <Badge
                            className={
                              license.status === "active"
                                ? "bg-green-100 text-green-800"
                                : license.status === "expired"
                                  ? "bg-red-100 text-red-800"
                                  : "bg-gray-100 text-gray-800"
                            }
                            variant="outline"
                          >
                            {license.status}
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-center text-xs">
                          {new Date(license.expirationDate).toLocaleDateString()}
                        </td>
                        <td className="py-3 px-4 text-center">
                          <Badge
                            className={
                              license.urgencyLevel === "critical"
                                ? "bg-red-100 text-red-800"
                                : license.urgencyLevel === "warning"
                                  ? "bg-yellow-100 text-yellow-800"
                                  : "bg-green-100 text-green-800"
                            }
                            variant="outline"
                          >
                            {license.daysUntilExpiration} days
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {data.licenses.map((license) => (
                  <Card key={license.id} className="border-l-4 border-l-blue-500">
                    <CardContent className="pt-6">
                      <div className="space-y-2">
                        <div className="flex justify-between items-start">
                          <div>
                            <p className="text-sm font-medium text-muted-foreground">{license.state}</p>
                            <p className="text-lg font-bold">{license.licenseType}</p>
                          </div>
                          <Badge
                            className={
                              license.urgencyLevel === "critical"
                                ? "bg-red-100 text-red-800"
                                : license.urgencyLevel === "warning"
                                  ? "bg-yellow-100 text-yellow-800"
                                  : "bg-green-100 text-green-800"
                            }
                          >
                            {license.daysUntilExpiration} days
                          </Badge>
                        </div>
                        <p className="text-xs text-muted-foreground font-mono">
                          {license.licenseNumber}
                        </p>
                        <div className="pt-2 border-t text-xs text-muted-foreground">
                          Expires: {new Date(license.expirationDate).toLocaleDateString()}
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </CardContent>
        )}
      </Card>

      {/* CME Progress Section */}
      <Card className="mb-6">
        <CardHeader>
          <button
            onClick={() => toggleSection("cmeProgress")}
            className="w-full flex items-center justify-between"
          >
            <CardTitle className="text-navy-blue">
              CME Progress by State ({Object.keys(data.cmeProgressByState).length})
            </CardTitle>
            {filters.expandedSections.cmeProgress ? (
              <ChevronUp className="h-5 w-5" />
            ) : (
              <ChevronDown className="h-5 w-5" />
            )}
          </button>
        </CardHeader>

        {filters.expandedSections.cmeProgress && (
          <CardContent>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {Object.entries(data.cmeProgressByState).map(([state, progress]) => (
                <Card key={state} className="bg-gradient-to-br from-blue-50 to-transparent">
                  <CardContent className="pt-6">
                    <div className="space-y-3">
                      <div className="flex justify-between items-center">
                        <p className="font-semibold text-navy-blue">{state}</p>
                        <Badge
                          className={
                            progress.status === "complete"
                              ? "bg-green-100 text-green-800"
                              : progress.status === "partial"
                                ? "bg-yellow-100 text-yellow-800"
                                : "bg-red-100 text-red-800"
                          }
                        >
                          {progress.percentage}%
                        </Badge>
                      </div>

                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className={`h-2 rounded-full transition-all ${
                            progress.status === "complete"
                              ? "bg-green-600"
                              : progress.status === "partial"
                                ? "bg-yellow-600"
                                : "bg-red-600"
                          }`}
                          style={{ width: `${Math.min(progress.percentage, 100)}%` }}
                        />
                      </div>

                      <div className="grid grid-cols-2 gap-2 text-xs">
                        <div>
                          <p className="text-muted-foreground">Earned</p>
                          <p className="font-semibold">{progress.earned} hrs</p>
                        </div>
                        <div>
                          <p className="text-muted-foreground">Required</p>
                          <p className="font-semibold">{progress.required} hrs</p>
                        </div>
                      </div>

                      {progress.deficit > 0 && (
                        <div className="pt-2 border-t bg-red-50 -mx-6 px-6 py-2 -mb-6">
                          <p className="text-xs text-red-700 font-semibold">
                            {progress.deficit} hrs needed
                          </p>
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </CardContent>
        )}
      </Card>

      {/* Documents Section */}
      <Card className="mb-6">
        <CardHeader>
          <button
            onClick={() => toggleSection("documents")}
            className="w-full flex items-center justify-between"
          >
            <CardTitle className="text-navy-blue">
              Documents ({data.documentStatusSummary.total})
            </CardTitle>
            {filters.expandedSections.documents ? (
              <ChevronUp className="h-5 w-5" />
            ) : (
              <ChevronDown className="h-5 w-5" />
            )}
          </button>
        </CardHeader>

        {filters.expandedSections.documents && (
          <CardContent>
            <div className="grid gap-4 mb-6 md:grid-cols-2 lg:grid-cols-4">
              <div className="flex items-center space-x-4 p-4 bg-blue-50 rounded-lg">
                <div className="text-2xl font-bold text-navy-blue">
                  {data.documentStatusSummary.uploaded}
                </div>
                <div className="text-sm">
                  <p className="font-medium">Uploaded</p>
                  <p className="text-muted-foreground">Not processed</p>
                </div>
              </div>

              <div className="flex items-center space-x-4 p-4 bg-yellow-50 rounded-lg">
                <div className="text-2xl font-bold text-yellow-700">
                  {data.documentStatusSummary.pendingReview}
                </div>
                <div className="text-sm">
                  <p className="font-medium">Pending Review</p>
                  <p className="text-muted-foreground">Awaiting approval</p>
                </div>
              </div>

              <div className="flex items-center space-x-4 p-4 bg-green-50 rounded-lg">
                <div className="text-2xl font-bold text-green-700">
                  {data.documentStatusSummary.approved}
                </div>
                <div className="text-sm">
                  <p className="font-medium">Approved</p>
                  <p className="text-muted-foreground">Verified documents</p>
                </div>
              </div>

              <div className="flex items-center space-x-4 p-4 bg-red-50 rounded-lg">
                <div className="text-2xl font-bold text-red-700">
                  {data.documentStatusSummary.rejected}
                </div>
                <div className="text-sm">
                  <p className="font-medium">Rejected</p>
                  <p className="text-muted-foreground">Needs resubmission</p>
                </div>
              </div>
            </div>

            {data.documents.length > 0 && (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b">
                      <th className="text-left py-3 px-4 font-medium">Document Type</th>
                      <th className="text-left py-3 px-4 font-medium">Filename</th>
                      <th className="text-center py-3 px-4 font-medium">Status</th>
                      <th className="text-center py-3 px-4 font-medium">Uploaded</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.documents.slice(0, 10).map((doc) => (
                      <tr key={doc.id} className="border-b hover:bg-gray-50">
                        <td className="py-3 px-4">{doc.documentType}</td>
                        <td className="py-3 px-4 text-xs truncate max-w-xs">
                          {doc.originalFilename}
                        </td>
                        <td className="py-3 px-4 text-center">
                          <Badge
                            className={
                              doc.documentStatus === "approved"
                                ? "bg-green-100 text-green-800"
                                : doc.documentStatus === "review"
                                  ? "bg-yellow-100 text-yellow-800"
                                  : doc.documentStatus === "rejected"
                                    ? "bg-red-100 text-red-800"
                                    : "bg-gray-100 text-gray-800"
                            }
                            variant="outline"
                          >
                            {doc.documentStatus}
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-center text-xs text-muted-foreground">
                          {new Date(doc.uploadedAt).toLocaleDateString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        )}
      </Card>

      {/* Upcoming Deadlines Section */}
      <Card className="mb-6">
        <CardHeader>
          <button
            onClick={() => toggleSection("deadlines")}
            className="w-full flex items-center justify-between"
          >
            <CardTitle className="text-navy-blue">
              Upcoming Deadlines ({data.upcomingDeadlines.length})
            </CardTitle>
            {filters.expandedSections.deadlines ? (
              <ChevronUp className="h-5 w-5" />
            ) : (
              <ChevronDown className="h-5 w-5" />
            )}
          </button>
        </CardHeader>

        {filters.expandedSections.deadlines && (
          <CardContent>
            {data.upcomingDeadlines.length === 0 ? (
              <p className="text-center text-muted-foreground py-4">No upcoming deadlines</p>
            ) : (
              <div className="space-y-3">
                {data.upcomingDeadlines.map((deadline) => (
                  <div
                    key={deadline.id}
                    className={`p-4 border rounded-lg flex items-start justify-between ${
                      deadline.urgencyLevel === "critical"
                        ? "border-red-200 bg-red-50"
                        : deadline.urgencyLevel === "warning"
                          ? "border-yellow-200 bg-yellow-50"
                          : "border-green-200 bg-green-50"
                    }`}
                  >
                    <div className="flex-1">
                      <p className="font-semibold">{deadline.title}</p>
                      <p className="text-sm text-muted-foreground">
                        State: {deadline.state} • Type: {deadline.type}
                      </p>
                      <p className="text-xs text-muted-foreground mt-1">
                        Due: {new Date(deadline.dueDate).toLocaleDateString()}
                      </p>
                    </div>
                    <Badge
                      className={
                        deadline.urgencyLevel === "critical"
                          ? "bg-red-200 text-red-900"
                          : deadline.urgencyLevel === "warning"
                            ? "bg-yellow-200 text-yellow-900"
                            : "bg-green-200 text-green-900"
                      }
                    >
                      <Clock className="h-3 w-3 mr-1" />
                      {deadline.daysUntilDue} days
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        )}
      </Card>
    </div>
  )
}

export default function ProviderDashboardPage() {
  return <ProviderDashboardContent />
}
