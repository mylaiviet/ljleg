"use client"

import { useMemo, useState } from "react"
import { Calendar, SlotInfo, View, momentLocalizer } from "react-big-calendar"
import moment from "moment"
import { ChevronLeft, ChevronRight } from "lucide-react"
import { parseISO, format } from "date-fns"
import { useRouter } from "next/navigation"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Label } from "@/components/ui/label"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { useCMEActivities } from "@/hooks/use-cme-activities"
import { useLicenses } from "@/hooks/use-licenses"
import type { CMEActivity, License } from "@/lib/types"
import { US_STATES } from "@/lib/types"
import { cn } from "@/lib/utils"

// Initialize moment localizer
const localizer = momentLocalizer(moment)

type LicenseEventResource = {
  type: "license"
  license: License
  daysUntilExpiration: number
  stateLabel: string
}

type CmeEventResource = {
  type: "cme"
  activity: CMEActivity
}

type CalendarEventResource = LicenseEventResource | CmeEventResource

interface CalendarEvent {
  id: string
  title: string
  start: Date
  end: Date
  resource: CalendarEventResource
}

type LicenseSeverity = "critical" | "warning" | "normal"

function getLicenseSeverity(daysUntilExpiration: number): LicenseSeverity {
  if (daysUntilExpiration <= 30) return "critical"
  if (daysUntilExpiration <= 90) return "warning"
  return "normal"
}

function getStateLabel(stateCode: string): string {
  return US_STATES.find((state) => state.value === stateCode)?.label ?? stateCode
}

const severityDotClass: Record<LicenseSeverity, string> = {
  critical: "bg-red-500",
  warning: "bg-yellow-500",
  normal: "bg-green-500",
}

const severityBadgeClass: Record<LicenseSeverity, string> = {
  critical: "bg-red-100 text-red-800 border-red-200",
  warning: "bg-yellow-100 text-yellow-800 border-yellow-200",
  normal: "bg-green-100 text-green-800 border-green-200",
}

function formatDisplayDate(value: string): string {
  const parsed = parseISO(value)

  if (Number.isNaN(parsed.getTime())) {
    return "Unknown"
  }

  return format(parsed, "MMM d, yyyy")
}

/**
 * Calendar component for displaying license expiration dates and CME activities.
 *
 * Features:
 * - License expiration markers (color-coded)
 * - CME activity markers (with icons)
 * - State filtering
 * - Month/Week/Day views
 * - Click handlers for events
 */
export function ComplianceCalendar() {
  const { licenses, isLoading: licensesLoading, error: licensesError } = useLicenses()
  const { activities, isLoading: cmeLoading, error: cmeError } = useCMEActivities()
  const [calendarView, setCalendarView] = useState<View>("month")
  const [currentDate, setCurrentDate] = useState(new Date())
  const [selectedState, setSelectedState] = useState<string | null>(null)
  const [selectedEvent, setSelectedEvent] = useState<CalendarEvent | null>(null)
  const router = useRouter()

  // Filter licenses by state (if selected) - must be before early returns
  const filteredLicenses = useMemo(() => {
    if (!licenses) {
      return []
    }

    return selectedState ? licenses.filter((license) => license.state === selectedState) : licenses
  }, [licenses, selectedState])

  // Filter activities by state (state-specific activities always shown, others shown for all)
  const filteredActivities = useMemo(() => {
    if (!activities) {
      return []
    }

    if (!selectedState) {
      return activities
    }

    return activities.filter((activity) => !activity.state || activity.state === selectedState)
  }, [activities, selectedState])

  // Process license expiration events
  const licenseEvents = useMemo(() => {
    const now = new Date()

    return filteredLicenses.reduce<CalendarEvent[]>((acc, license) => {
      const expirationDate = parseISO(license.expiration_date)

      if (Number.isNaN(expirationDate.getTime())) {
        return acc
      }

      const daysUntilExpiration = Math.ceil(
        (expirationDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24)
      )

      acc.push({
        id: `license-${license.id}`,
        title: `${license.state} ${license.license_type} license`,
        start: expirationDate,
        end: expirationDate,
        resource: {
          type: "license",
          license,
          daysUntilExpiration,
          stateLabel: getStateLabel(license.state),
        },
      })

      return acc
    }, [])
  }, [filteredLicenses])

  // Process CME activity events
  const cmeEvents = useMemo(() => {
    return filteredActivities.reduce<CalendarEvent[]>((acc, activity) => {
      const completionDate = parseISO(activity.completion_date)

      if (Number.isNaN(completionDate.getTime())) {
        return acc
      }

      acc.push({
        id: `cme-${activity.id}`,
        title: activity.title,
        start: completionDate,
        end: completionDate,
        resource: {
          type: "cme",
          activity,
        },
      })

      return acc
    }, [])
  }, [filteredActivities])

  // Combine all events
  const allEvents = useMemo(() => {
    return [...licenseEvents, ...cmeEvents]
  }, [licenseEvents, cmeEvents])

  const isLoading = licensesLoading || cmeLoading
  const combinedError = licensesError ?? cmeError

  if (isLoading) {
    return (
      <div className="w-full" role="status" aria-label="Loading calendar">
        <LoadingSpinner />
      </div>
    )
  }

  if (combinedError) {
    const message =
      combinedError instanceof Error
        ? combinedError.message
        : "Failed to load calendar data"

    return <ErrorDisplay error={message} />
  }

  // Event style getter
  const eventStyleGetter = (event: CalendarEvent) => {
    const baseStyle = {
      backgroundColor: "transparent",
      border: "none",
      color: "inherit",
      padding: 0,
      fontSize: "12px",
    } as const

    return {
      className:
        event.resource.type === "license"
          ? "calendar-event-license"
          : "calendar-event-cme",
      style: baseStyle,
    }
  }

  // Handle event click
  const handleSelectEvent = (event: CalendarEvent) => {
    setSelectedEvent(event)
  }

  // Handle slot click (create new event)
  const handleSelectSlot = (slotInfo: SlotInfo) => {
    // Could navigate to create CME activity page with pre-filled date
    router.push(`/dashboard/cme-activities/new?date=${format(slotInfo.start, "yyyy-MM-dd")}`)
  }

  // Navigate to previous period
  const navigate = (action: "PREV" | "NEXT" | "TODAY") => {
    if (action === "PREV") {
      if (calendarView === "month") {
        setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() - 1, 1))
      } else if (calendarView === "week") {
        setCurrentDate(new Date(currentDate.getTime() - 7 * 24 * 60 * 60 * 1000))
      } else {
        setCurrentDate(new Date(currentDate.getTime() - 24 * 60 * 60 * 1000))
      }
    } else if (action === "NEXT") {
      if (calendarView === "month") {
        setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() + 1, 1))
      } else if (calendarView === "week") {
        setCurrentDate(new Date(currentDate.getTime() + 7 * 24 * 60 * 60 * 1000))
      } else {
        setCurrentDate(new Date(currentDate.getTime() + 24 * 60 * 60 * 1000))
      }
    } else {
      setCurrentDate(new Date())
    }
  }

  const selectedLicense =
    selectedEvent?.resource.type === "license" ? selectedEvent.resource : null
  const selectedCme = selectedEvent?.resource.type === "cme" ? selectedEvent.resource : null
  const licenseSeverity = selectedLicense ? getLicenseSeverity(selectedLicense.daysUntilExpiration) : null
  const licenseExpirationDisplay = selectedLicense
    ? formatDisplayDate(selectedLicense.license.expiration_date)
    : null
  const licenseDaysDisplay = selectedLicense
    ? selectedLicense.daysUntilExpiration < 0
      ? "Expired"
      : `${selectedLicense.daysUntilExpiration} day${
          selectedLicense.daysUntilExpiration === 1 ? "" : "s"
        }`
    : null
  const cmeCompletionDisplay = selectedCme
    ? formatDisplayDate(selectedCme.activity.completion_date)
    : null

  return (
    <Card className="w-full">
      <CardHeader>
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <CardTitle>Compliance Calendar</CardTitle>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-4">
            {/* State Filter */}
            <div className="flex flex-col sm:flex-row sm:items-center gap-2">
              <Label htmlFor="state-filter" className="text-sm font-medium">
                Filter by State
              </Label>
              <Select
                value={selectedState ?? "all"}
                onValueChange={(value) => setSelectedState(value === "all" ? null : value)}
              >
                <SelectTrigger id="state-filter" className="w-[200px]">
                  <SelectValue placeholder="All States" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All States</SelectItem>
                  {US_STATES.map((state) => (
                    <SelectItem key={state.value} value={state.value}>
                      {state.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* View Toggle */}
            <Tabs value={calendarView} onValueChange={(value) => setCalendarView(value as View)}>
              <TabsList>
                <TabsTrigger value="month">Month</TabsTrigger>
                <TabsTrigger value="week">Week</TabsTrigger>
                <TabsTrigger value="day">Day</TabsTrigger>
              </TabsList>
            </Tabs>

            {/* Navigation */}
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => navigate("TODAY")}
                aria-label="Go to today"
              >
                Today
              </Button>
              <Button
                variant="outline"
                size="icon"
                onClick={() => navigate("PREV")}
                aria-label="Previous"
              >
                <ChevronLeft className="h-4 w-4" />
              </Button>
              <Button
                variant="outline"
                size="icon"
                onClick={() => navigate("NEXT")}
                aria-label="Next"
              >
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </div>

        {/* Legend */}
        <div className="flex flex-wrap gap-4 text-xs mt-4">
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded bg-green-500" />
            <span>License expires in &gt; 90 days</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded bg-yellow-500" />
            <span>License expires in 31-90 days</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded bg-red-500" />
            <span>License expires in ≤ 30 days</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded bg-blue-500" />
            <span>CME Activity</span>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="h-[600px]">
          {/* @ts-expect-error - react-big-calendar has TypeScript compatibility issues */}
          <Calendar
            localizer={localizer}
            events={allEvents}
            startAccessor="start"
            endAccessor="end"
            view={calendarView}
            onView={(value) => setCalendarView(value as View)}
            date={currentDate}
            onNavigate={setCurrentDate}
            onSelectEvent={handleSelectEvent}
            onSelectSlot={handleSelectSlot}
            selectable
            views={["month", "week", "day"]}
            toolbar={false}
            eventPropGetter={eventStyleGetter}
            popup
            tooltipAccessor={(event: CalendarEvent) => {
              if (event.resource.type === "license") {
                const { license, daysUntilExpiration, stateLabel } = event.resource
                const daysLabel =
                  daysUntilExpiration < 0
                    ? "Expired"
                    : `${daysUntilExpiration} day${daysUntilExpiration === 1 ? "" : "s"}`
                return `${stateLabel} ${license.license_type} license - ${daysLabel}`
              } else {
                const { activity } = event.resource
                return `${activity.title} - ${activity.credits} credit${activity.credits === 1 ? "" : "s"}`
              }
            }}
            components={{
              event: ({ event }: { event: CalendarEvent }) => {
                if (event.resource.type === "license") {
                  const severity = getLicenseSeverity(event.resource.daysUntilExpiration)
                  return (
                    <div className="flex items-center gap-2" title={event.title}>
                      <span
                        aria-hidden="true"
                        className={cn("h-2 w-2 rounded-full", severityDotClass[severity])}
                      />
                      <span className="text-xs font-medium uppercase tracking-wide">
                        {event.resource.license.state}
                      </span>
                    </div>
                  )
                } else {
                  return (
                    <div className="flex items-center gap-2" title={event.title}>
                      <span className="text-[10px] leading-none rounded bg-blue-100 px-1 py-0.5 text-blue-700 dark:bg-blue-900 dark:text-blue-100">
                        📚 {event.resource.activity.credits}
                      </span>
                      <span className="truncate text-xs">{event.resource.activity.title}</span>
                    </div>
                  )
                }
              },
            }}
          />
        </div>
      </CardContent>

      {/* Event Detail Dialog */}
      <Dialog open={!!selectedEvent} onOpenChange={() => setSelectedEvent(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {selectedEvent?.resource.type === "license" ? "License Details" : "CME Activity"}
            </DialogTitle>
            <DialogDescription>
              {selectedEvent?.resource.type === "license"
                ? "View license expiration information"
                : "View CME activity details"}
            </DialogDescription>
          </DialogHeader>

          {selectedLicense && (
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="font-medium">State:</span>
                <span>{selectedLicense.stateLabel}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-medium">License Type:</span>
                <span>{selectedLicense.license.license_type}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-medium">License Number:</span>
                <span>{selectedLicense.license.license_number}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-medium">Expiration Date:</span>
                <span>{licenseExpirationDisplay ?? "Unknown"}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="font-medium">Days Until Expiration:</span>
                <Badge
                  variant="outline"
                  className={cn(
                    "border",
                    severityBadgeClass[licenseSeverity ?? "normal"]
                  )}
                >
                  {licenseDaysDisplay ?? "Unknown"}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span className="font-medium">Status:</span>
                <span className="capitalize">
                  {selectedLicense.license.status.replace(/_/g, " ")}
                </span>
              </div>
              <Button
                onClick={() => {
                  router.push("/dashboard/licenses")
                  setSelectedEvent(null)
                }}
                className="w-full"
              >
                View License
              </Button>
            </div>
          )}

          {selectedCme && (
            <div className="space-y-3">
              <div className="flex justify-between">
                <span className="font-medium">Title:</span>
                <span className="text-right">{selectedCme.activity.title}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-medium">Provider:</span>
                <span>{selectedCme.activity.provider}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-medium">Credits:</span>
                <span>{selectedCme.activity.credits}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-medium">Completion Date:</span>
                <span>{cmeCompletionDisplay ?? "Unknown"}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-medium">Category:</span>
                <span>{selectedCme.activity.category}</span>
              </div>
              <Button
                onClick={() => {
                  router.push(`/dashboard/cme-activities`)
                  setSelectedEvent(null)
                }}
                className="w-full"
              >
                View Activity
              </Button>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </Card>
  )
}
