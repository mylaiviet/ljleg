"use client"

import { useEffect, useState } from "react"
import { AlertTriangle, X } from "lucide-react"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"

interface SystemInfo {
  environment: string
  has_mock_data: boolean
  show_mock_data_warning: boolean
  mock_data_details?: {
    user_count: number
    domains: string[]
  }
}

/**
 * Mock Data Warning Banner
 *
 * Displays a warning banner when mock/test data is detected in the system.
 * The banner appears at the top of the page and can be dismissed.
 * It automatically checks the backend /system/info endpoint on mount.
 */
export function MockDataBanner() {
  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null)
  const [isDismissed, setIsDismissed] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const fetchSystemInfo = async () => {
      try {
        const response = await fetch("/api/system/info")
        if (response.ok) {
          const data = await response.json()
          setSystemInfo(data)
        }
      } catch (error) {
        console.error("Failed to fetch system info:", error)
      } finally {
        setIsLoading(false)
      }
    }

    fetchSystemInfo()
  }, [])

  // Don't show anything while loading
  if (isLoading) {
    return null
  }

  // Don't show if dismissed, no system info, no mock data, or warning is disabled
  if (
    isDismissed ||
    !systemInfo ||
    !systemInfo.has_mock_data ||
    !systemInfo.show_mock_data_warning
  ) {
    return null
  }

  const environmentBadgeColor =
    systemInfo.environment === "production"
      ? "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200"
      : "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200"

  const environmentName = systemInfo.environment.toUpperCase()

  return (
    <Alert
      variant="destructive"
      className="relative border-amber-500 bg-amber-50 dark:bg-amber-950 mb-4"
    >
      <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
      <AlertTitle className="text-amber-900 dark:text-amber-100 pr-8">
        Mock Data Active
        <span
          className={`ml-2 inline-block px-2 py-0.5 text-xs font-semibold rounded ${environmentBadgeColor}`}
        >
          {environmentName}
        </span>
      </AlertTitle>
      <AlertDescription className="text-amber-800 dark:text-amber-200">
        This {systemInfo.environment} environment contains{" "}
        <strong>{systemInfo.mock_data_details?.user_count} test/mock users</strong>{" "}
        (
        {systemInfo.mock_data_details?.domains.join(", ")}).{" "}
        {systemInfo.environment === "production" && (
          <span className="font-semibold">
            WARNING: Mock data should not exist in production!
          </span>
        )}
      </AlertDescription>
      <Button
        variant="ghost"
        size="sm"
        className="absolute right-2 top-2 h-6 w-6 p-0 text-amber-900 hover:bg-amber-100 dark:text-amber-100 dark:hover:bg-amber-900"
        onClick={() => setIsDismissed(true)}
        aria-label="Dismiss warning"
      >
        <X className="h-4 w-4" />
      </Button>
    </Alert>
  )
}
