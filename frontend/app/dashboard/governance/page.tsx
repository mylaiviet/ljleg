"use client"

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { ChangeDashboardTable } from "@/components/dashboard/governance/change-dashboard-table"
import { RiskRegisterTable } from "@/components/dashboard/governance/risk-register-table"
import { SecurityChecklistTable } from "@/components/dashboard/governance/security-checklist-table"
import { OwnershipSummary } from "@/components/dashboard/governance/ownership-summary"
import { VersionSummary } from "@/components/dashboard/governance/version-summary"
import { SyncStatusPanel } from "@/components/dashboard/governance/sync-status-panel"

/**
 * Governance Dashboard Content
 *
 * Provides real-time visibility into multi-agent AI development
 * for CredentialMate. Displays changes, risks, security status,
 * ownership, versions, and sync status across all AI agents.
 *
 * Note: Auth and layout handled by parent dashboard/layout.tsx
 */
function GovernanceDashboardContent() {
  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight">
          <span className="text-deep-teal">Governance</span>{" "}
          <span className="text-navy-blue">Dashboard</span>
        </h1>
        <p className="text-muted-foreground mt-2">
          Real-time visibility into multi-agent AI development
        </p>
      </div>

      <Tabs defaultValue="changes" className="w-full">
        <TabsList className="grid w-full grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 mb-6 gap-1">
          <TabsTrigger value="changes" className="text-xs sm:text-sm">
            Changes
          </TabsTrigger>
          <TabsTrigger value="risks" className="text-xs sm:text-sm">
            Risks
          </TabsTrigger>
          <TabsTrigger value="security" className="text-xs sm:text-sm">
            Security
          </TabsTrigger>
          <TabsTrigger value="ownership" className="text-xs sm:text-sm">
            Ownership
          </TabsTrigger>
          <TabsTrigger value="versions" className="text-xs sm:text-sm">
            Versions
          </TabsTrigger>
          <TabsTrigger value="sync" className="text-xs sm:text-sm">
            Sync
          </TabsTrigger>
        </TabsList>

        <TabsContent value="changes" className="mt-6">
          <ChangeDashboardTable />
        </TabsContent>

        <TabsContent value="risks" className="mt-6">
          <RiskRegisterTable />
        </TabsContent>

        <TabsContent value="security" className="mt-6">
          <SecurityChecklistTable />
        </TabsContent>

        <TabsContent value="ownership" className="mt-6">
          <OwnershipSummary />
        </TabsContent>

        <TabsContent value="versions" className="mt-6">
          <VersionSummary />
        </TabsContent>

        <TabsContent value="sync" className="mt-6">
          <SyncStatusPanel />
        </TabsContent>
      </Tabs>
    </div>
  )
}

/**
 * Governance Dashboard Page
 *
 * Auth and layout handled by parent dashboard/layout.tsx
 */
export default function GovernanceDashboardPage() {
  return <GovernanceDashboardContent />
}
