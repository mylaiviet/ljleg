"use client"

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { fetchApi, NOTIFICATION_SETTINGS_API } from "@/lib/api"

/**
 * Notification settings interface.
 */
export interface NotificationSettings {
  email_enabled: boolean
  license_expiration_days: number // Alert X days before expiration
  cme_deadline_days: number
  compliance_status_changes: boolean
  weekly_summary: boolean
  notification_email?: string // Override user's primary email
}

/**
 * Default notification settings.
 */
const DEFAULT_SETTINGS: NotificationSettings = {
  email_enabled: true,
  license_expiration_days: 30,
  cme_deadline_days: 60,
  compliance_status_changes: true,
  weekly_summary: false,
}

/**
 * Fetches notification settings from API.
 */
async function fetchNotificationSettings(): Promise<NotificationSettings> {
  const response = await fetchApi<NotificationSettings & { user_id?: string; created_at?: string; updated_at?: string }>(
    NOTIFICATION_SETTINGS_API.GET
  )
  
  // Map API response to frontend interface (exclude backend-only fields)
  return {
    email_enabled: response.email_enabled,
    license_expiration_days: response.license_expiration_days,
    cme_deadline_days: response.cme_deadline_days,
    compliance_status_changes: response.compliance_status_changes,
    weekly_summary: response.weekly_summary,
    notification_email: response.notification_email,
  }
}

/**
 * Updates notification settings via API.
 */
async function updateNotificationSettings(
  settings: NotificationSettings
): Promise<NotificationSettings> {
  const response = await fetchApi<NotificationSettings & { user_id?: string; created_at?: string; updated_at?: string }>(
    NOTIFICATION_SETTINGS_API.UPDATE,
    {
      method: "PUT",
      body: JSON.stringify(settings),
    }
  )
  
  // Map API response to frontend interface (exclude backend-only fields)
  return {
    email_enabled: response.email_enabled,
    license_expiration_days: response.license_expiration_days,
    cme_deadline_days: response.cme_deadline_days,
    compliance_status_changes: response.compliance_status_changes,
    weekly_summary: response.weekly_summary,
    notification_email: response.notification_email,
  }
}

/**
 * Hook for managing notification settings.
 *
 * Fetches and updates notification settings from the backend API.
 */
export function useNotificationSettings() {
  const queryClient = useQueryClient()

  const { data, isLoading, error } = useQuery({
    queryKey: ["notification-settings"],
    queryFn: fetchNotificationSettings,
    staleTime: 5 * 60 * 1000, // 5 minutes
  })

  const updateMutation = useMutation({
    mutationFn: updateNotificationSettings,
    onSuccess: (updatedSettings) => {
      queryClient.setQueryData(["notification-settings"], updatedSettings)
    },
  })

  return {
    settings: data || DEFAULT_SETTINGS,
    isLoading,
    error,
    updateSettings: updateMutation.mutate,
    updateSettingsAsync: updateMutation.mutateAsync,
    isUpdating: updateMutation.isPending,
  }
}

