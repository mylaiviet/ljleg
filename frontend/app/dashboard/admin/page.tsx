"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { Button } from "@/components/ui/button"
import { useAuth } from "@/hooks/use-auth"
import { CheckCircle, XCircle, Users, AlertTriangle, UserCog } from "lucide-react"
import Link from "next/link"

/**
 * Admin Dashboard - Multi-Provider Management
 *
 * Displays provider portfolio with real data from backend API
 * Shows compliance status, license distribution, CME compliance metrics,
 * and upcoming deadline alerts
 *
 * @session 20251112-DASHBOARD-REAL-DATA
 * @governance CSV-tracked
 * Note: Auth and layout handled by parent dashboard/layout.tsx
 */

import { useAdminDashboardData } from "@/hooks/use-admin-dashboard-data"

/**
 * Admin dashboard content
 */
function AdminDashboardContent() {
  const { user } = useAuth()
  const { data, isLoading, error } = useAdminDashboardData()

  // Check if user is admin or delegate
  if (user && user.role !== "admin" && user.role !== "delegate") {
    return (
      <div className="container mx-auto py-8 px-4">
        <ErrorDisplay error="Access denied. Admin or delegate role required." />
      </div>
    )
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
      <div className="mb-8">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">
              <span className="text-deep-teal">Admin</span>{" "}
              <span className="text-navy-blue">Dashboard</span>
            </h1>
            <p className="text-muted-foreground mt-2">
              Multi-provider management and compliance oversight
            </p>
          </div>
          {user?.role === "admin" && (
            <Link href="/dashboard/admin/delegation">
              <Button variant="outline">
                <UserCog className="mr-2 h-4 w-4" />
                Manage Delegations
              </Button>
            </Link>
          )}
        </div>
      </div>

      {/* Portfolio Summary Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5 mb-8">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-navy-blue">Total Providers</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{data.portfolioSummary.totalProviders}</div>
            <p className="text-xs text-muted-foreground">
              Active providers
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-navy-blue">Active Licenses</CardTitle>
            <CheckCircle className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {data.portfolioSummary.activeLicenses}
            </div>
            <p className="text-xs text-muted-foreground">
              Currently active
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-navy-blue">Expiring Soon</CardTitle>
            <AlertTriangle className="h-4 w-4 text-yellow-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-yellow-600">
              {data.portfolioSummary.licensesExpiringIn60Days}
            </div>
            <p className="text-xs text-muted-foreground">
              Within 60 days
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-navy-blue">Pending Review</CardTitle>
            <AlertTriangle className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">
              {data.portfolioSummary.documentsPendingReview}
            </div>
            <p className="text-xs text-muted-foreground">
              Documents awaiting review
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-navy-blue">Compliance Alerts</CardTitle>
            <XCircle className="h-4 w-4 text-red-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">
              {data.portfolioSummary.complianceAlerts}
            </div>
            <p className="text-xs text-muted-foreground">
              Providers below 85% score
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Top States by License Count */}
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3 mb-8">
        <Card>
          <CardHeader>
            <CardTitle className="text-navy-blue">Top States by Licenses</CardTitle>
          </CardHeader>
          <CardContent>
            {data.topStatesByLicenses.length === 0 ? (
              <p className="text-muted-foreground text-sm">No license data</p>
            ) : (
              <div className="space-y-3">
                {data.topStatesByLicenses.slice(0, 8).map((item) => (
                  <div key={item.state} className="flex justify-between items-center">
                    <span className="text-sm font-medium">{item.state}</span>
                    <Badge variant="secondary">{item.count}</Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* CME Compliance Summary */}
        <Card>
          <CardHeader>
            <CardTitle className="text-navy-blue">CME Compliance</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Complete</span>
                <span className="text-lg font-bold text-green-600">
                  {data.cmeCompliance.completeCount}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Partial</span>
                <span className="text-lg font-bold text-yellow-600">
                  {data.cmeCompliance.partialCount}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">In Deficit</span>
                <span className="text-lg font-bold text-red-600">
                  {data.cmeCompliance.deficitCount}
                </span>
              </div>
              <div className="pt-4 border-t">
                <span className="text-xs text-muted-foreground">Avg Credits/Provider</span>
                <p className="text-2xl font-bold">
                  {data.cmeCompliance.avgCMECredits.toFixed(1)}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* License Distribution Overview */}
        <Card>
          <CardHeader>
            <CardTitle className="text-navy-blue">License Status</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {Object.entries(data.licensesByState).slice(0, 4).map(([state, dist]) => (
                <div key={state}>
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-sm font-medium">{state}</span>
                    <span className="text-xs text-muted-foreground">{dist.total}</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="h-2 rounded-full bg-green-600"
                      style={{
                        width: `${(dist.active / dist.total) * 100}%`,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Providers Table */}
      <Card>
        <CardHeader>
          <CardTitle className="text-navy-blue">
            All Providers ({data.providers.length})
          </CardTitle>
        </CardHeader>
        <CardContent>
          {data.providers.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <p>No providers found in the system</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-3 px-4 font-medium">Name</th>
                    <th className="text-left py-3 px-4 font-medium">Email</th>
                    <th className="text-left py-3 px-4 font-medium">Specialty</th>
                    <th className="text-center py-3 px-4 font-medium">Compliance</th>
                    <th className="text-center py-3 px-4 font-medium">Licenses</th>
                    <th className="text-center py-3 px-4 font-medium">CME Credits</th>
                    <th className="text-center py-3 px-4 font-medium">States</th>
                  </tr>
                </thead>
                <tbody>
                  {data.providers.slice(0, 25).map((provider) => (
                    <tr key={provider.id} className="border-b hover:bg-gray-50">
                      <td className="py-3 px-4 font-medium">{provider.name}</td>
                      <td className="py-3 px-4 text-xs text-muted-foreground">
                        {provider.email}
                      </td>
                      <td className="py-3 px-4 text-sm">{provider.specialty}</td>
                      <td className="py-3 px-4 text-center">
                        <Badge
                          className={
                            provider.complianceScore >= 85
                              ? "bg-green-100 text-green-800"
                              : provider.complianceScore >= 70
                                ? "bg-yellow-100 text-yellow-800"
                                : "bg-red-100 text-red-800"
                          }
                          variant="outline"
                        >
                          {provider.complianceScore}%
                        </Badge>
                      </td>
                      <td className="py-3 px-4 text-center text-xs">
                        {provider.licensesByStatus.active} / {provider.activeLicenses}
                      </td>
                      <td className="py-3 px-4 text-center font-semibold">
                        {provider.totalCMECredits}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <Badge variant="secondary">
                          {provider.statesLicensed.length}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

/**
 * Admin Dashboard Page
 *
 * Auth and layout handled by parent dashboard/layout.tsx
 */
export default function AdminDashboardPage() {
  return <AdminDashboardContent />
}
