"use client"

import { useState, useMemo, useEffect } from "react"
import { useSearchParams } from "next/navigation"
import Link from "next/link"
import { useCMEActivities } from "@/hooks/use-cme-activities"
import { useToast } from "@/components/ui/toast"
import { CMEActivityList } from "@/components/cme/cme-activity-list"
import { CMEActivityForm } from "@/components/cme/cme-activity-form"
import { StateCMEGrid } from "@/components/compliance/state-cme-grid"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { Plus, Filter, Award, Upload, FileText } from "lucide-react"
import type { CMEActivity, CreateCMEActivityRequest, UpdateCMEActivityRequest, CMEData } from "@/lib/types"
import { US_STATES, CME_CATEGORIES } from "@/lib/types"
import { format } from "date-fns"

/**
 * CME Activity Tracking Page Content
 *
 * Provides CRUD interface for managing CME activities with:
 * - List view with filtering and sorting
 * - Credits summary card
 * - Create/Edit activity in modal dialogs
 * - Delete with confirmation
 * - Filter by state, category, and date range
 *
 * Note: Auth and layout handled by parent dashboard/layout.tsx
 */
function CMEActivitiesPageContent() {
  const searchParams = useSearchParams()
  const {
    activities,
    isLoading,
    error,
    totalCredits,
    createActivity,
    updateActivity,
    deleteActivity,
  } = useCMEActivities()
  const { addToast } = useToast()

  // Hydration fix
  const [isMounted, setIsMounted] = useState(false)
  useEffect(() => {
    setIsMounted(true)
  }, [])

  // Dialog state
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false)
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false)
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false)
  const [selectedActivity, setSelectedActivity] = useState<CMEActivity | null>(null)

  // Pre-fill from document state
  const [documentData, setDocumentData] = useState<CMEData | null>(null)
  const [isLoadingDocument, setIsLoadingDocument] = useState(false)
  const [fromDocumentId, setFromDocumentId] = useState<string | null>(null)

  // Filter state
  const [filterState, setFilterState] = useState<string>("all")
  const [filterCategory, setFilterCategory] = useState<string>("all")
  const [filterDateFrom, setFilterDateFrom] = useState<string>("")
  const [filterDateTo, setFilterDateTo] = useState<string>("")

  // Check for from_document query parameter and fetch document data
  useEffect(() => {
    const documentId = searchParams?.get("from_document")
    if (documentId) {
      setFromDocumentId(documentId)
      setIsLoadingDocument(true)

      // Fetch document data
      const fetchDocument = async () => {
        try {
          const { DOCUMENTS_API, fetchApi } = await import("@/lib/api")
          const doc = await fetchApi<any>(DOCUMENTS_API.BY_ID(documentId))

          // Extract CME data from document
          if (doc.extracted_data) {
            setDocumentData(doc.extracted_data as CMEData)
            // Auto-open create dialog with pre-filled data
            setIsCreateDialogOpen(true)
            addToast({
              title: "Document loaded",
              description: "CME form pre-filled from your uploaded document",
              variant: "success",
            })
          }
        } catch (error) {
          addToast({
            title: "Error loading document",
            description: error instanceof Error ? error.message : "Failed to load document data",
            variant: "error",
          })
        } finally {
          setIsLoadingDocument(false)
        }
      }

      fetchDocument()
    }
  }, [searchParams, addToast])

  // Filter and sort activities
  const filteredActivities = useMemo(() => {
    let filtered = [...activities]

    // Apply state filter
    if (filterState !== "all") {
      filtered = filtered.filter((activity) => activity.state === filterState)
    }

    // Apply category filter
    if (filterCategory !== "all") {
      filtered = filtered.filter((activity) => activity.category === filterCategory)
    }

    // Apply date range filter
    if (filterDateFrom) {
      const fromDate = new Date(filterDateFrom)
      filtered = filtered.filter((activity) => new Date(activity.completion_date) >= fromDate)
    }
    if (filterDateTo) {
      const toDate = new Date(filterDateTo)
      toDate.setHours(23, 59, 59, 999) // Include entire end date
      filtered = filtered.filter((activity) => new Date(activity.completion_date) <= toDate)
    }

    // Sort by completion date (most recent first)
    filtered.sort((a, b) => {
      const dateA = new Date(a.completion_date).getTime()
      const dateB = new Date(b.completion_date).getTime()
      return dateB - dateA
    })

    return filtered
  }, [activities, filterState, filterCategory, filterDateFrom, filterDateTo])

  // Calculate credits summary
  const creditsSummary = useMemo(() => {
    const byCategory: Record<string, number> = {}
    const byState: Record<string, number> = {}

    filteredActivities.forEach((activity) => {
      // By category
      byCategory[activity.category] = (byCategory[activity.category] || 0) + activity.credits

      // By state (only if state-specific)
      if (activity.state) {
        byState[activity.state] = (byState[activity.state] || 0) + activity.credits
      }
    })

    const totalFiltered = filteredActivities.reduce((sum, activity) => sum + activity.credits, 0)

    return { totalFiltered, byCategory, byState }
  }, [filteredActivities])

  // Handle create
  const handleCreate = async (data: CreateCMEActivityRequest) => {
    try {
      await createActivity.mutateAsync(data)
      addToast({
        title: "CME activity added",
        description: "CME activity has been added successfully.",
        variant: "success",
      })
      setIsCreateDialogOpen(false)
    } catch (error) {
      addToast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to add CME activity.",
        variant: "error",
      })
      throw error
    }
  }

  // Handle edit
  const handleEdit = (activity: CMEActivity) => {
    setSelectedActivity(activity)
    setIsEditDialogOpen(true)
  }

  const handleUpdate = async (data: CreateCMEActivityRequest) => {
    if (!selectedActivity) return

    try {
      await updateActivity.mutateAsync({
        id: selectedActivity.id,
        data: data as UpdateCMEActivityRequest,
      })
      addToast({
        title: "CME activity updated",
        description: "CME activity has been updated successfully.",
        variant: "success",
      })
      setIsEditDialogOpen(false)
      setSelectedActivity(null)
    } catch (error) {
      addToast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to update CME activity.",
        variant: "error",
      })
      throw error
    }
  }

  // Handle delete
  const handleDeleteClick = (activity: CMEActivity) => {
    setSelectedActivity(activity)
    setIsDeleteDialogOpen(true)
  }

  const handleDeleteConfirm = async () => {
    if (!selectedActivity) return

    try {
      await deleteActivity.mutateAsync(selectedActivity.id)
      addToast({
        title: "CME activity deleted",
        description: "CME activity has been deleted successfully.",
        variant: "success",
      })
      setIsDeleteDialogOpen(false)
      setSelectedActivity(null)
    } catch (error) {
      addToast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to delete CME activity.",
        variant: "error",
      })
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
          error={error instanceof Error ? error.message : "Failed to load CME activities"}
        />
      </div>
    )
  }

  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            <span className="text-navy-blue">CME</span>{" "}
            <span className="text-deep-teal">Activity Tracking</span>
          </h1>
          <p className="text-muted-foreground mt-2">
            Track your continuing medical education credits
          </p>
        </div>
        <div className="flex flex-col sm:flex-row gap-2 w-full sm:w-auto">
          <Link href="/dashboard/documents/upload" className="w-full sm:w-auto">
            <Button variant="default" className="w-full sm:w-auto bg-primary hover:bg-primary/90">
              <Upload className="mr-2 h-4 w-4" />
              Upload CME Documents
            </Button>
          </Link>
          <Button onClick={() => setIsCreateDialogOpen(true)} variant="outline" className="w-full sm:w-auto">
            <Plus className="mr-2 h-4 w-4" />
            Add Manually
          </Button>
        </div>
      </div>

      {/* Upload Info Card */}
      {activities.length === 0 && (
        <Card className="mb-6 border-primary/20 bg-primary/5">
          <CardContent className="pt-6">
            <div className="flex flex-col sm:flex-row gap-4 items-start sm:items-center">
              <div className="flex-shrink-0">
                <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center">
                  <Upload className="h-6 w-6 text-primary" />
                </div>
              </div>
              <div className="flex-1">
                <h3 className="font-semibold text-lg mb-1 text-navy-blue">Quick Start: Upload Your CME Documents</h3>
                <p className="text-muted-foreground mb-3">
                  Save time by uploading your CME certificates and course completion documents.
                  Our AI will automatically extract the activity details, credits, and dates for you.
                </p>
                <p className="text-sm text-muted-foreground mb-4">
                  Or you can manually enter your CME activities using the &quot;Add Manually&quot; button above.
                </p>
                <Link href="/dashboard/documents/upload">
                  <Button className="bg-primary hover:bg-primary/90">
                    <Upload className="mr-2 h-4 w-4" />
                    Go to Upload Page
                  </Button>
                </Link>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Credits Summary Card */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-navy-blue">
            <Award className="h-5 w-5" />
            Credits Summary
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            <div>
              <div className="text-sm text-muted-foreground mb-1">Total Credits (All Time)</div>
              <div className="text-3xl font-bold">{totalCredits.toFixed(1)}</div>
              <div className="text-xs text-muted-foreground mt-1">hours</div>
            </div>
            {filteredActivities.length > 0 && (
              <>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Filtered Results</div>
                  <div className="text-3xl font-bold">{creditsSummary.totalFiltered.toFixed(1)}</div>
                  <div className="text-xs text-muted-foreground mt-1">hours</div>
                </div>
                {Object.keys(creditsSummary.byCategory).length > 0 && (
                  <div>
                    <div className="text-sm text-muted-foreground mb-2">By Category</div>
                    <div className="space-y-1">
                      {Object.entries(creditsSummary.byCategory)
                        .sort(([, a], [, b]) => b - a)
                        .slice(0, 3)
                        .map(([category, credits]) => (
                          <div key={category} className="flex justify-between text-sm">
                            <span>{category}:</span>
                            <span className="font-medium">{credits.toFixed(1)}</span>
                          </div>
                        ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
          {Object.keys(creditsSummary.byState).length > 0 && (
            <div className="mt-4 pt-4 border-t">
              <div className="text-sm text-muted-foreground mb-2">Credits by State</div>
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2">
                {Object.entries(creditsSummary.byState)
                  .sort(([, a], [, b]) => b - a)
                  .map(([state, credits]) => (
                    <div key={state} className="flex justify-between text-sm">
                      <span>{state}:</span>
                      <span className="font-medium">{credits.toFixed(1)}</span>
                    </div>
                  ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Filters */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2 text-navy-blue">
            <Filter className="h-4 w-4" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label htmlFor="state-filter" className="text-sm font-medium mb-2 block">
                State
              </label>
              <select
                id="state-filter"
                value={filterState}
                onChange={(e) => setFilterState(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <option value="all">All States</option>
                {US_STATES.map((state) => (
                  <option key={state.value} value={state.value}>
                    {state.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="category-filter" className="text-sm font-medium mb-2 block">
                Category
              </label>
              <select
                id="category-filter"
                value={filterCategory}
                onChange={(e) => setFilterCategory(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <option value="all">All Categories</option>
                {CME_CATEGORIES.map((cat) => (
                  <option key={cat.value} value={cat.value}>
                    {cat.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="date-from" className="text-sm font-medium mb-2 block">
                From Date
              </label>
              <input
                id="date-from"
                type="date"
                value={filterDateFrom}
                onChange={(e) => setFilterDateFrom(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              />
            </div>
            <div>
              <label htmlFor="date-to" className="text-sm font-medium mb-2 block">
                To Date
              </label>
              <input
                id="date-to"
                type="date"
                value={filterDateTo}
                onChange={(e) => setFilterDateTo(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* State CME Requirements Grid */}
      {isMounted && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="text-navy-blue">State CME Requirements</CardTitle>
          </CardHeader>
          <CardContent>
            <StateCMEGrid />
          </CardContent>
        </Card>
      )}

      {/* Activity List */}
      <Card>
        <CardHeader>
          <CardTitle className="text-navy-blue">CME Activities</CardTitle>
        </CardHeader>
        <CardContent>
          {filteredActivities.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <p className="mb-2">No CME activities logged.</p>
              {activities.length === 0 ? (
                <p>Start tracking your continuing education.</p>
              ) : (
                <p>Try adjusting your filters.</p>
              )}
            </div>
          ) : (
            <CMEActivityList
              activities={filteredActivities}
              onEdit={handleEdit}
              onDelete={handleDeleteClick}
            />
          )}
        </CardContent>
      </Card>

      {/* Create Dialog */}
      <Dialog open={isCreateDialogOpen} onOpenChange={setIsCreateDialogOpen}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Add CME Activity</DialogTitle>
            <DialogDescription>
              {fromDocumentId ? (
                <span className="flex items-center gap-2 text-blue-600 dark:text-blue-400">
                  <FileText className="h-4 w-4" />
                  Creating CME activity from uploaded document - please review and confirm
                </span>
              ) : (
                "Add a new continuing medical education activity"
              )}
            </DialogDescription>
          </DialogHeader>
          {isLoadingDocument ? (
            <div className="flex items-center justify-center py-8">
              <LoadingSpinner />
            </div>
          ) : (
            <CMEActivityForm
              initialData={documentData || undefined}
              onSubmit={handleCreate}
              onCancel={() => setIsCreateDialogOpen(false)}
              showCard={false}
              error={
                createActivity.error
                  ? createActivity.error instanceof Error
                    ? createActivity.error.message
                    : "Failed to log CME activity"
                  : undefined
              }
            />
          )}
        </DialogContent>
      </Dialog>

      {/* Edit Dialog */}
      <Dialog open={isEditDialogOpen} onOpenChange={setIsEditDialogOpen}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Edit CME Activity</DialogTitle>
            <DialogDescription>
              Update CME activity information
            </DialogDescription>
          </DialogHeader>
          {selectedActivity && (
            <CMEActivityForm
              activity={selectedActivity}
              onSubmit={handleUpdate}
              onCancel={() => {
                setIsEditDialogOpen(false)
                setSelectedActivity(null)
              }}
              showCard={false}
              error={
                updateActivity.error
                  ? updateActivity.error instanceof Error
                    ? updateActivity.error.message
                    : "Failed to update CME activity"
                  : undefined
              }
            />
          )}
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog open={isDeleteDialogOpen} onOpenChange={setIsDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete CME Activity</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this CME activity? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          {selectedActivity && (
            <div className="py-4">
              <p className="text-sm text-muted-foreground">
                <strong>{selectedActivity.title}</strong> - {selectedActivity.credits} credits
              </p>
            </div>
          )}
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setIsDeleteDialogOpen(false)
                setSelectedActivity(null)
              }}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeleteConfirm}
              disabled={deleteActivity.isPending}
            >
              {deleteActivity.isPending ? "Deleting..." : "Delete"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

/**
 * CME Activities Page
 *
 * Auth and layout handled by parent dashboard/layout.tsx
 */
export default function CMEActivitiesPage() {
  return <CMEActivitiesPageContent />
}

