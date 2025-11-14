"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { useNotificationSettings, type NotificationSettings } from "@/hooks/use-notification-settings"
import { Save, CheckCircle2 } from "lucide-react"

/**
 * Notification settings page.
 *
 * Allows users to configure email notification preferences for compliance alerts.
 *
 * Note: Auth and layout handled by parent dashboard/layout.tsx
 */
function SettingsPageContent() {
  const { settings, isLoading, error, updateSettingsAsync, isUpdating } = useNotificationSettings()
  const [formData, setFormData] = useState<NotificationSettings>({
    email_enabled: true,
    license_expiration_days: 30,
    cme_deadline_days: 60,
    compliance_status_changes: true,
    weekly_summary: false,
  })
  const [saveSuccess, setSaveSuccess] = useState(false)

  useEffect(() => {
    if (settings) {
      setFormData(settings)
    }
  }, [settings])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaveSuccess(false)

    try {
      await updateSettingsAsync(formData)
      setSaveSuccess(true)
      setTimeout(() => setSaveSuccess(false), 3000)
    } catch (err) {
      console.error("Failed to save settings:", err)
    }
  }

  const handleToggle = (field: keyof NotificationSettings) => {
    setFormData((prev) => ({
      ...prev,
      [field]: !prev[field],
    }))
  }

  const handleNumberChange = (field: keyof NotificationSettings, value: string) => {
    const numValue = parseInt(value, 10)
    if (!isNaN(numValue) && numValue >= 0) {
      setFormData((prev) => ({
        ...prev,
        [field]: numValue,
      }))
    }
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
        <ErrorDisplay
          error={error instanceof Error ? error.message : "Failed to load notification settings"}
        />
      </div>
    )
  }

  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight">
          <span className="text-deep-teal">Settings</span>
        </h1>
        <p className="text-muted-foreground mt-2">
          Configure your email notification preferences for compliance alerts
        </p>
      </div>

      <Card className="max-w-2xl">
        <CardHeader>
          <CardTitle className="text-navy-blue">Email Notifications</CardTitle>
          <CardDescription>
            Choose when and how you want to receive email notifications about your credential
            compliance.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Email Enabled Toggle */}
            <div className="flex items-center justify-between">
              <div className="space-y-0.5">
                <Label htmlFor="email_enabled" className="text-base">
                  Enable Email Notifications
                </Label>
                <p className="text-sm text-muted-foreground">
                  Receive email alerts about compliance status and deadlines
                </p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  id="email_enabled"
                  checked={formData.email_enabled}
                  onChange={() => handleToggle("email_enabled")}
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 dark:peer-focus:ring-blue-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-blue-600"></div>
              </label>
            </div>

            {formData.email_enabled && (
              <>
                {/* License Expiration Alert */}
                <div className="space-y-2 border-t pt-4">
                  <div className="flex items-center justify-between">
                    <div className="space-y-0.5">
                      <Label htmlFor="license_expiration_days" className="text-base">
                        License Expiration Alert
                      </Label>
                      <p className="text-sm text-muted-foreground">
                        Get notified when licenses are expiring soon
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <Label htmlFor="license_expiration_days" className="text-sm">
                      Alert me
                    </Label>
                    <Input
                      id="license_expiration_days"
                      type="number"
                      min="0"
                      max="365"
                      value={formData.license_expiration_days}
                      onChange={(e) => handleNumberChange("license_expiration_days", e.target.value)}
                      className="w-20"
                    />
                    <Label htmlFor="license_expiration_days" className="text-sm">
                      days before expiration
                    </Label>
                  </div>
                </div>

                {/* CME Deadline Alert */}
                <div className="space-y-2 border-t pt-4">
                  <div className="flex items-center justify-between">
                    <div className="space-y-0.5">
                      <Label htmlFor="cme_deadline_days" className="text-base">
                        CME Deadline Alert
                      </Label>
                      <p className="text-sm text-muted-foreground">
                        Get notified when CME requirements are approaching
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <Label htmlFor="cme_deadline_days" className="text-sm">
                      Alert me
                    </Label>
                    <Input
                      id="cme_deadline_days"
                      type="number"
                      min="0"
                      max="365"
                      value={formData.cme_deadline_days}
                      onChange={(e) => handleNumberChange("cme_deadline_days", e.target.value)}
                      className="w-20"
                    />
                    <Label htmlFor="cme_deadline_days" className="text-sm">
                      days before deadline
                    </Label>
                  </div>
                </div>

                {/* Compliance Status Changes */}
                <div className="flex items-center justify-between border-t pt-4">
                  <div className="space-y-0.5">
                    <Label htmlFor="compliance_status_changes" className="text-base">
                      Compliance Status Changes
                    </Label>
                    <p className="text-sm text-muted-foreground">
                      Get notified when your compliance status changes (compliant, at risk, non-compliant)
                    </p>
                  </div>
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input
                      type="checkbox"
                      id="compliance_status_changes"
                      checked={formData.compliance_status_changes}
                      onChange={() => handleToggle("compliance_status_changes")}
                      className="sr-only peer"
                    />
                    <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 dark:peer-focus:ring-blue-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-blue-600"></div>
                  </label>
                </div>

                {/* Weekly Summary */}
                <div className="flex items-center justify-between border-t pt-4">
                  <div className="space-y-0.5">
                    <Label htmlFor="weekly_summary" className="text-base">
                      Weekly Summary
                    </Label>
                    <p className="text-sm text-muted-foreground">
                      Receive a weekly email summary of your compliance status
                    </p>
                  </div>
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input
                      type="checkbox"
                      id="weekly_summary"
                      checked={formData.weekly_summary}
                      onChange={() => handleToggle("weekly_summary")}
                      className="sr-only peer"
                    />
                    <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 dark:peer-focus:ring-blue-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-blue-600"></div>
                  </label>
                </div>

                {/* Notification Email Override */}
                <div className="space-y-2 border-t pt-4">
                  <Label htmlFor="notification_email">
                    Notification Email (Optional)
                  </Label>
                  <p className="text-sm text-muted-foreground">
                    Override your primary email address for notifications
                  </p>
                  <Input
                    id="notification_email"
                    type="email"
                    value={formData.notification_email || ""}
                    onChange={(e) =>
                      setFormData((prev) => ({
                        ...prev,
                        notification_email: e.target.value || undefined,
                      }))
                    }
                    placeholder="notifications@example.com"
                  />
                </div>
              </>
            )}

            {/* Save Button */}
            <div className="flex items-center justify-between border-t pt-4">
              {saveSuccess && (
                <div className="flex items-center gap-2 text-green-600 dark:text-green-400">
                  <CheckCircle2 className="h-4 w-4" />
                  <span className="text-sm">Settings saved successfully!</span>
                </div>
              )}
              <div className="ml-auto">
                <Button type="submit" disabled={isUpdating}>
                  <Save className="mr-2 h-4 w-4" />
                  {isUpdating ? "Saving..." : "Save Settings"}
                </Button>
              </div>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}

/**
 * Settings page.
 *
 * Auth and layout handled by parent dashboard/layout.tsx
 */
export default function SettingsPage() {
  return <SettingsPageContent />
}

