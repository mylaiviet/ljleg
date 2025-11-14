"use client"

import { useState, useMemo, useEffect } from "react"
import { useSearchParams } from "next/navigation"
import Link from "next/link"
import ClientOnly from "@/components/ClientOnly"
import { useLicenses } from "@/hooks/use-licenses"
import { useToast } from "@/components/ui/toast"
import { LicenseTable } from "@/components/licenses/license-table"
import { LicensePortfolioCard } from "@/components/licenses/license-portfolio-card"
import { LicenseTimeline } from "@/components/licenses/license-timeline"
import { LicenseExecutiveSummary } from "@/components/licenses/license-executive-summary"
import { LicenseForm } from "@/components/licenses/license-form"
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"
import { Plus, Filter, Upload, FileText, Grid3x3, List } from "lucide-react"
import type { License, CreateLicenseRequest, UpdateLicenseRequest, StateLicenseData } from "@/lib/types"
import { US_STATES } from "@/lib/types"
import { format, differenceInDays } from "date-fns"

/**
 * License Management Page Content - REDESIGNED
 *
 * Provides comprehensive license portfolio management with:
 * - Executive summary with health metrics
 * - Visual portfolio cards with urgency indicators
 * - Renewal timeline showing next 12 months
 * - Detailed table view with filtering
 * - Create/Edit license in modal dialogs
 * - Delete with confirmation
 *
 * Note: Auth and layout handled by parent dashboard/layout.tsx
 */
function LicensesPageContent() {
  const searchParams = useSearchParams()
  const { licenses, isLoading, error, createLicense, updateLicense, deleteLicense } = useLicenses()
  const { addToast } = useToast()

  // Dialog state
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false)
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false)
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false)
  const [selectedLicense, setSelectedLicense] = useState<License | null>(null)

  // Filter state
  const [filterState, setFilterState] = useState<string>("all")
  const [filterStatus, setFilterStatus] = useState<string>("all")
  const [today, setToday] = useState<Date | null>(null)

  // View state
  const [view, setView] = useState<"portfolio" | "table">("portfolio")

  // Pre-fill from document state
  const [documentData, setDocumentData] = useState<StateLicenseData | null>(null)
  const [isLoadingDocument, setIsLoadingDocument] = useState(false)
  const [fromDocumentId, setFromDocumentId] = useState<string | null>(null)

  // Set today's date on client side only to avoid hydration issues
  useEffect(() => {
    setToday(new Date())
  }, [])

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

          // Extract license data from document
          if (doc.extracted_data) {
            setDocumentData(doc.extracted_data as StateLicenseData)
            // Auto-open create dialog with pre-filled data
            setIsCreateDialogOpen(true)
            addToast({
              title: "Document loaded",
              description: "License form pre-filled from your uploaded document",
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

  // Filter and sort licenses
  const filteredLicenses = useMemo(() => {
    let filtered = [...licenses]

    // Apply state filter
    if (filterState !== "all") {
      filtered = filtered.filter((license) => license.state === filterState)
    }

    // Apply status filter
    if (filterStatus !== "all") {
      filtered = filtered.filter((license) => license.status === filterStatus)
    }

    // Sort by expiration date (soonest first)
    filtered.sort((a, b) => {
      const dateA = new Date(a.expiration_date).getTime()
      const dateB = new Date(b.expiration_date).getTime()
      return dateA - dateB
    })

    return filtered
  }, [licenses, filterState, filterStatus])

  // Calculate stats (defer calculation until client-side date is available)
  const stats = useMemo(() => {
    if (!today) {
      // Return placeholder stats during SSR/hydration
      return { total: licenses.length, active: 0, expiringSoon: 0, expired: 0 }
    }

    const active = licenses.filter((l) => l.status === "active").length
    const expiringSoon = licenses.filter((l) => {
      if (l.status !== "active") return false
      const daysUntilExpiration = differenceInDays(new Date(l.expiration_date), today)
      return daysUntilExpiration <= 90 && daysUntilExpiration > 0
    }).length
    const expired = licenses.filter((l) => l.status === "expired").length

    return { total: licenses.length, active, expiringSoon, expired }
  }, [licenses, today])

  // Handle create
  const handleCreate = async (data: CreateLicenseRequest) => {
    try {
      await createLicense.mutateAsync(data)
      addToast({
        title: "License created",
        description: "License has been created successfully.",
        variant: "success",
      })
      setIsCreateDialogOpen(false)
    } catch (error) {
      addToast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to create license.",
        variant: "error",
      })
      throw error
    }
  }

  // Handle edit
  const handleEdit = (license: License) => {
    setSelectedLicense(license)
    setIsEditDialogOpen(true)
  }

  const handleUpdate = async (data: CreateLicenseRequest) => {
    if (!selectedLicense) return

    try {
      await updateLicense.mutateAsync({
        id: selectedLicense.id,
        data: data as UpdateLicenseRequest,
      })
      addToast({
        title: "License updated",
        description: "License has been updated successfully.",
        variant: "success",
      })
      setIsEditDialogOpen(false)
      setSelectedLicense(null)
    } catch (error) {
      addToast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to update license.",
        variant: "error",
      })
      throw error
    }
  }

  // Handle delete
  const handleDeleteClick = (license: License) => {
    setSelectedLicense(license)
    setIsDeleteDialogOpen(true)
  }

  const handleDeleteConfirm = async () => {
    if (!selectedLicense) return

    try {
      await deleteLicense.mutateAsync(selectedLicense.id)
      addToast({
        title: "License deleted",
        description: "License has been deleted successfully.",
        variant: "success",
      })
      setIsDeleteDialogOpen(false)
      setSelectedLicense(null)
    } catch (error) {
      addToast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to delete license.",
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
        <ErrorDisplay error={error instanceof Error ? error.message : "Failed to load licenses"} />
      </div>
    )
  }

  return (
    <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight shimmer-header-once">
            License Management
          </h1>
          <p className="text-muted-foreground mt-2">
            Manage your medical licenses across all states
          </p>
        </div>
        <div className="flex flex-col sm:flex-row gap-2 w-full sm:w-auto">
          <Link href="/dashboard/documents/upload">
            <Button variant="outline" className="w-full sm:w-auto">
              <Upload className="mr-2 h-4 w-4" />
              Upload Documents
            </Button>
          </Link>
          <Button onClick={() => setIsCreateDialogOpen(true)} className="w-full sm:w-auto">
            <Plus className="mr-2 h-4 w-4" />
            Add License
          </Button>
        </div>
      </div>

      {/* Executive Summary */}
      {today && <div className="mb-8"><LicenseExecutiveSummary licenses={licenses} /></div>}

      {/* Renewal Timeline */}
      {today && licenses.length > 0 && <div className="mb-8"><LicenseTimeline licenses={licenses} monthsAhead={12} /></div>}

      {/* Filters */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2 text-navy-blue">
            <Filter className="h-4 w-4" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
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
              <label htmlFor="status-filter" className="text-sm font-medium mb-2 block">
                Status
              </label>
              <select
                id="status-filter"
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <option value="all">All Statuses</option>
                <option value="active">Active</option>
                <option value="expired">Expired</option>
                <option value="inactive">Inactive</option>
                <option value="suspended">Suspended</option>
              </select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* License Portfolio Views */}
      {filteredLicenses.length === 0 ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-navy-blue">Licenses</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-center py-8 text-muted-foreground">
              <p className="mb-2">No licenses found.</p>
              {licenses.length === 0 ? (
                <p>Add your first license to get started.</p>
              ) : (
                <p>Try adjusting your filters.</p>
              )}
            </div>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {/* View Toggle */}
          <div className="flex justify-end gap-2">
            <Button
              onClick={() => setView("portfolio")}
              variant={view === "portfolio" ? "default" : "outline"}
              size="sm"
              className="gap-2"
            >
              <Grid3x3 className="h-4 w-4" />
              <span className="hidden sm:inline">Portfolio</span>
            </Button>
            <Button
              onClick={() => setView("table")}
              variant={view === "table" ? "default" : "outline"}
              size="sm"
              className="gap-2"
            >
              <List className="h-4 w-4" />
              <span className="hidden sm:inline">Table</span>
            </Button>
          </div>

          {/* Portfolio View */}
          {view === "portfolio" && (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filteredLicenses.map((license) => (
                <LicensePortfolioCard
                  key={license.id}
                  license={license}
                  onRenew={(l) => {
                    setSelectedLicense(l)
                    setIsEditDialogOpen(true)
                  }}
                  onEdit={handleEdit}
                  onDelete={handleDeleteClick}
                />
              ))}
            </div>
          )}

          {/* Table View */}
          {view === "table" && (
            <Card>
              <CardHeader>
                <CardTitle className="text-navy-blue">Licenses - Table View</CardTitle>
              </CardHeader>
              <CardContent>
                <LicenseTable
                  licenses={filteredLicenses}
                  onEdit={handleEdit}
                  onDelete={handleDeleteClick}
                />
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* Create Dialog */}
      <Dialog open={isCreateDialogOpen} onOpenChange={setIsCreateDialogOpen}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Add License</DialogTitle>
            <DialogDescription>
              {fromDocumentId ? (
                <span className="flex items-center gap-2 text-blue-600 dark:text-blue-400">
                  <FileText className="h-4 w-4" />
                  Creating license from uploaded document - please review and confirm
                </span>
              ) : (
                "Add a new medical license to your profile"
              )}
            </DialogDescription>
          </DialogHeader>
          {isLoadingDocument ? (
            <div className="flex items-center justify-center py-8">
              <LoadingSpinner />
            </div>
          ) : (
            <LicenseForm
              initialData={documentData || undefined}
              onSubmit={handleCreate}
              onCancel={() => setIsCreateDialogOpen(false)}
              showCard={false}
              error={
                createLicense.error
                  ? createLicense.error instanceof Error
                    ? createLicense.error.message
                    : "Failed to create license"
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
            <DialogTitle>Edit License</DialogTitle>
            <DialogDescription>
              Update license information
            </DialogDescription>
          </DialogHeader>
          {selectedLicense && (
            <LicenseForm
              license={selectedLicense}
              onSubmit={handleUpdate}
              onCancel={() => {
                setIsEditDialogOpen(false)
                setSelectedLicense(null)
              }}
              showCard={false}
              error={
                updateLicense.error
                  ? updateLicense.error instanceof Error
                    ? updateLicense.error.message
                    : "Failed to update license"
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
            <DialogTitle>Delete License</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this license? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          {selectedLicense && (
            <div className="py-4">
              <p className="text-sm text-muted-foreground">
                <strong>{selectedLicense.state}</strong> - {selectedLicense.license_number} (
                {selectedLicense.license_type})
              </p>
            </div>
          )}
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setIsDeleteDialogOpen(false)
                setSelectedLicense(null)
              }}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeleteConfirm}
              disabled={deleteLicense.isPending}
            >
              {deleteLicense.isPending ? "Deleting..." : "Delete"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

/**
 * License Management Page
 *
 * Uses ClientOnly to prevent hydration mismatches from date calculations.
 * Auth and layout handled by parent dashboard/layout.tsx
 */
export default function LicensesPage() {
  return (
    <ClientOnly>
      <LicensesPageContent />
    </ClientOnly>
  )
}

