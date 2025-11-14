"use client"

import { useState, useMemo, useEffect } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { ViewToggle, type ViewMode } from "@/components/ui/view-toggle"
import { Search, AlertTriangle, Info } from "lucide-react"
import { fetchApi, COMPLIANCE_API } from "@/lib/api"

/**
 * State requirement data structure
 */
interface StateRequirement {
  state: string
  state_name: string
  total_cme_hours_required: number
  renewal_cycle_years: number
  categories: Record<
    string,
    {
      hours_required: number
      mandatory: boolean
      description: string
      slug: string
    }
  >
  category_matrix?: Array<{
    name: string
    hours_required: number
    mandatory: boolean
    description: string
    key: string
  }>
  compliance_flags?: {
    opioid_required?: boolean
    telehealth_required?: boolean
    carry_over_allowed?: boolean
  }
  opioid_mandate?: {
    required: boolean
    hours?: number
    category?: string
    notes?: string
  }
  notes?: string
  grace_period_days?: number
}

/**
 * State requirement card component for grid view.
 */
function StateRequirementCard({ state }: { state: StateRequirement }) {
  const specialCategories = useMemo(() => {
    const categories = Object.entries(state.categories || {})
      .filter(([, cat]) => cat.mandatory && cat.hours_required > 0)
      .map(([name]) => name)
      .filter((name) =>
        [
          "HIV",
          "AIDS",
          "Opioid",
          "Pain Management",
          "Controlled Substances",
          "DEA",
          "Substance Abuse",
          "Addiction",
          "End-of-Life Care",
          "Human Trafficking",
          "Cultural Competency",
          "Telehealth",
        ].some((special) => name.toLowerCase().includes(special.toLowerCase()))
      )
    return categories
  }, [state])

  return (
    <Card className="h-full hover:shadow-md transition-shadow">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-base font-semibold text-navy-blue">
              {state.state_name} ({state.state})
            </CardTitle>
            <div className="text-xs text-muted-foreground mt-1">
              {state.renewal_cycle_years}-year cycle
            </div>
          </div>
          {specialCategories.length > 0 && (
            <Badge
              variant="outline"
              className="bg-orange-50 text-orange-700 border-orange-200 dark:bg-orange-900 dark:text-orange-200 dark:border-orange-700 text-xs"
            >
              {specialCategories.length} Special
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {/* Total Requirements */}
        <div className="text-sm">
          <div className="text-muted-foreground mb-0.5">Total CME Required</div>
          <div className="font-semibold text-lg">
            {state.total_cme_hours_required} hours
          </div>
        </div>

        {/* Categories */}
        {Object.keys(state.categories || {}).length > 0 && (
          <div className="space-y-2 pt-2 border-t">
            <div className="text-xs font-medium text-muted-foreground mb-1.5">
              Required Categories
            </div>
            <div className="space-y-1.5">
              {Object.entries(state.categories)
                .filter(([, cat]) => cat.mandatory && cat.hours_required > 0)
                .map(([name, cat]) => {
                  const isSpecial = specialCategories.includes(name)
                  return (
                    <div key={name} className="text-xs">
                      <div className="flex items-center gap-1.5">
                        <span
                          className={
                            isSpecial
                              ? "text-orange-600 dark:text-orange-400 font-medium"
                              : "font-medium"
                          }
                        >
                          {name}
                        </span>
                        {isSpecial && (
                          <AlertTriangle className="h-3 w-3 text-orange-600 dark:text-orange-400" />
                        )}
                      </div>
                      <div className="text-muted-foreground ml-1">
                        {cat.hours_required}h - {cat.description}
                      </div>
                    </div>
                  )
                })}
            </div>
          </div>
        )}

        {/* Special Requirements */}
        {(state.opioid_mandate?.required || state.compliance_flags) && (
          <div className="space-y-1 pt-2 border-t">
            {state.opioid_mandate?.required && (
              <div className="text-xs">
                <div className="font-medium text-orange-600 dark:text-orange-400">
                  Opioid Requirement: {state.opioid_mandate.hours || 0}h
                </div>
                {state.opioid_mandate.notes && (
                  <div className="text-muted-foreground text-xs">
                    {state.opioid_mandate.notes}
                  </div>
                )}
              </div>
            )}
            {state.compliance_flags?.telehealth_required && (
              <div className="text-xs font-medium text-orange-600 dark:text-orange-400">
                Telehealth Training Required
              </div>
            )}
          </div>
        )}

        {/* Notes */}
        {state.notes && (
          <div className="pt-2 border-t">
            <div className="flex items-start gap-1.5 text-xs text-muted-foreground">
              <Info className="h-3 w-3 mt-0.5 flex-shrink-0" />
              <span className="line-clamp-2">{state.notes}</span>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

/**
 * State requirements table component.
 */
function StateRequirementsTable({ states }: { states: StateRequirement[] }) {
  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>State</TableHead>
            <TableHead>Total Hours</TableHead>
            <TableHead>Cycle</TableHead>
            <TableHead>Required Categories</TableHead>
            <TableHead>Special Requirements</TableHead>
            <TableHead>Notes</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {states.map((state) => {
            const categories = Object.entries(state.categories || {})
              .filter(([, cat]) => cat.mandatory && cat.hours_required > 0)
              .map(([name, cat]) => `${name} (${cat.hours_required}h)`)
              .join(", ")

            const specialCategories = Object.entries(state.categories || {})
              .filter(([, cat]) => cat.mandatory && cat.hours_required > 0)
              .map(([name]) => name)
              .filter((name) =>
                [
                  "HIV",
                  "AIDS",
                  "Opioid",
                  "Pain Management",
                  "Controlled Substances",
                  "DEA",
                  "Substance Abuse",
                  "Addiction",
                  "End-of-Life Care",
                  "Human Trafficking",
                  "Cultural Competency",
                  "Telehealth",
                ].some((special) => name.toLowerCase().includes(special.toLowerCase()))
              )

            return (
              <TableRow key={state.state}>
                <TableCell className="font-medium">
                  {state.state_name} ({state.state})
                </TableCell>
                <TableCell>
                  <span className="font-semibold">
                    {state.total_cme_hours_required}h
                  </span>
                </TableCell>
                <TableCell>{state.renewal_cycle_years} years</TableCell>
                <TableCell>
                  <div className="text-sm max-w-md">
                    {categories || "No specific categories"}
                  </div>
                </TableCell>
                <TableCell>
                  <div className="space-y-1">
                    {specialCategories.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {specialCategories.map((cat) => (
                          <Badge
                            key={cat}
                            variant="outline"
                            className="text-xs bg-orange-50 text-orange-700 border-orange-200 dark:bg-orange-900 dark:text-orange-200 dark:border-orange-700"
                          >
                            {cat}
                          </Badge>
                        ))}
                      </div>
                    )}
                    {state.opioid_mandate?.required && (
                      <Badge
                        variant="outline"
                        className="text-xs bg-orange-50 text-orange-700 border-orange-200 dark:bg-orange-900 dark:text-orange-200 dark:border-orange-700"
                      >
                        Opioid: {state.opioid_mandate.hours || 0}h
                      </Badge>
                    )}
                    {state.compliance_flags?.telehealth_required && (
                      <Badge
                        variant="outline"
                        className="text-xs bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-900 dark:text-blue-200 dark:border-blue-700"
                      >
                        Telehealth
                      </Badge>
                    )}
                    {specialCategories.length === 0 &&
                      !state.opioid_mandate?.required &&
                      !state.compliance_flags?.telehealth_required && (
                        <span className="text-xs text-muted-foreground">
                          None
                        </span>
                      )}
                  </div>
                </TableCell>
                <TableCell>
                  <div className="text-xs text-muted-foreground max-w-xs line-clamp-2">
                    {state.notes || "-"}
                  </div>
                </TableCell>
              </TableRow>
            )
          })}
        </TableBody>
      </Table>
    </div>
  )
}

/**
 * Admin state requirements page content.
 *
 * Note: Auth and layout handled by parent dashboard/layout.tsx
 */
function StateRequirementsPageContent() {
  const [requirements, setRequirements] = useState<
    Record<string, StateRequirement> | null
  >(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<Error | null>(null)
  const [searchQuery, setSearchQuery] = useState("")
  const [view, setView] = useState<ViewMode>("grid")

  // Load state requirements
  useEffect(() => {
    const loadRequirements = async () => {
      try {
        setIsLoading(true)
        // Try to fetch from API first, fallback to direct fetch
        try {
          const data = await fetchApi<Record<string, StateRequirement>>(
            COMPLIANCE_API.STATE_REQUIREMENTS
          )
          setRequirements(data)
        } catch (apiError) {
          console.error("API fetch failed, trying direct file access:", apiError)
          // Fallback: Try to load from a static file if API is not available
          // This would require the file to be in the public folder
          throw new Error(
            "Failed to load state requirements. Please ensure the backend is running."
          )
        }
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Unknown error"))
      } finally {
        setIsLoading(false)
      }
    }
    loadRequirements()
  }, [])

  // Filter states based on search query
  const filteredStates = useMemo(() => {
    if (!requirements) return []

    const states = Object.values(requirements)
    if (!searchQuery.trim()) return states

    const query = searchQuery.toLowerCase()
    return states.filter((state) => {
      // Search by state name or code
      if (
        state.state_name.toLowerCase().includes(query) ||
        state.state.toLowerCase().includes(query)
      ) {
        return true
      }

      // Search in categories
      if (
        Object.keys(state.categories || {}).some((cat) =>
          cat.toLowerCase().includes(query)
        )
      ) {
        return true
      }

      // Search in notes
      if (state.notes?.toLowerCase().includes(query)) {
        return true
      }

      // Search in special requirements
      if (
        state.opioid_mandate?.category?.toLowerCase().includes(query) ||
        state.compliance_flags?.opioid_required?.toString().includes(query) ||
        state.compliance_flags?.telehealth_required?.toString().includes(query)
      ) {
        return true
      }

      return false
    })
  }, [requirements, searchQuery])

  if (isLoading) {
    return (
      <div className="py-8">
        <LoadingSpinner />
      </div>
    )
  }

  if (error) {
    return (
      <ErrorDisplay
        error={error.message || "Failed to load state requirements"}
      />
    )
  }

  if (!requirements) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        <p>No state requirements data available.</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">
          <span className="text-navy-blue">State CME Requirements</span>{" "}
          <span className="text-deep-teal">Reference</span>
        </h1>
        <p className="text-muted-foreground mt-2">
          Search and reference CME requirements for all 50 US states
        </p>
      </div>

      {/* Search and View Toggle */}
      <div className="flex flex-col sm:flex-row gap-4 items-start sm:items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search by state, category, or requirement..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10"
          />
        </div>
        <ViewToggle view={view} onViewChange={setView} />
      </div>

      {/* Results Count */}
      <div className="text-sm text-muted-foreground">
        Showing {filteredStates.length} of {Object.keys(requirements).length}{" "}
        states
        {searchQuery && ` matching "${searchQuery}"`}
      </div>

      {/* Content */}
      {filteredStates.length === 0 ? (
        <Card>
          <CardContent className="py-8 text-center text-muted-foreground">
            <p>No states found matching your search.</p>
            <p className="text-sm mt-2">Try a different search term.</p>
          </CardContent>
        </Card>
      ) : view === "grid" ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredStates.map((state) => (
            <StateRequirementCard key={state.state} state={state} />
          ))}
        </div>
      ) : (
        <StateRequirementsTable states={filteredStates} />
      )}
    </div>
  )
}

/**
 * Admin State Requirements Page
 *
 * Auth and layout handled by parent dashboard/layout.tsx
 */
export default function StateRequirementsPage() {
  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      <StateRequirementsPageContent />
    </div>
  )
}

