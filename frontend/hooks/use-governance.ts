"use client"

import { useQuery } from "@tanstack/react-query"
import { GOVERNANCE_API, fetchGovernanceData } from "@/lib/api"

/**
 * Governance data response from API.
 */
export interface GovernanceData {
  change_dashboard: string
  risk_register: string
  security_checklist: string
  ownership: Record<string, unknown>
  contracts: Record<string, unknown>
}

/**
 * Hook to fetch all governance data.
 *
 * @returns Query result with governance data
 */
export function useGovernanceData() {
  return useQuery<GovernanceData>({
    queryKey: ["governance"],
    queryFn: () => fetchGovernanceData<GovernanceData>(GOVERNANCE_API.BASE),
  })
}

/**
 * Hook to fetch change dashboard data.
 *
 * @returns Query result with change dashboard markdown
 */
export function useChanges() {
  return useQuery<{ content: string }>({
    queryKey: ["governance", "changes"],
    queryFn: () => fetchGovernanceData<{ content: string }>(GOVERNANCE_API.CHANGES),
  })
}

/**
 * Hook to fetch risk register data.
 *
 * @returns Query result with risk register markdown
 */
export function useRisks() {
  return useQuery<{ content: string }>({
    queryKey: ["governance", "risks"],
    queryFn: () => fetchGovernanceData<{ content: string }>(GOVERNANCE_API.RISKS),
  })
}

/**
 * Hook to fetch security checklist data.
 *
 * @returns Query result with security checklist markdown
 */
export function useSecurityChecklist() {
  return useQuery<{ content: string }>({
    queryKey: ["governance", "security"],
    queryFn: () =>
      fetchGovernanceData<{ content: string }>(GOVERNANCE_API.SECURITY),
  })
}

/**
 * Hook to fetch agent ownership configuration.
 *
 * @returns Query result with ownership YAML data
 */
export function useOwnership() {
  return useQuery<Record<string, unknown>>({
    queryKey: ["governance", "ownership"],
    queryFn: () =>
      fetchGovernanceData<Record<string, unknown>>(GOVERNANCE_API.OWNERSHIP),
  })
}

/**
 * Hook to fetch API contract versions.
 *
 * @returns Query result with contract versions YAML data
 */
export function useContracts() {
  return useQuery<Record<string, unknown>>({
    queryKey: ["governance", "contracts"],
    queryFn: () =>
      fetchGovernanceData<Record<string, unknown>>(GOVERNANCE_API.CONTRACTS),
  })
}

/**
 * Sync status response from API.
 */
export interface SyncStatus {
  passed: boolean
  output: string
  errors: string | null
}

/**
 * Hook to fetch sync status (runs sync checker).
 *
 * @param enabled - Whether to run the query (default: false)
 * @returns Query result with sync status
 */
export function useSyncStatus(enabled = false) {
  return useQuery<SyncStatus>({
    queryKey: ["governance", "sync-status"],
    queryFn: () =>
      fetchGovernanceData<SyncStatus>(GOVERNANCE_API.SYNC_STATUS),
    enabled,
  })
}
