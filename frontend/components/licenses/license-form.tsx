"use client"

import { useState, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { ErrorDisplay } from "@/components/ui/loading"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { DocumentUpload } from "@/components/upload/document-upload"
import type { License, CreateLicenseRequest } from "@/lib/types"
import { US_STATES } from "@/lib/types"
import type { ExtractedDocumentData } from "@/hooks/use-document-upload"

interface LicenseFormProps {
  license?: License
  initialData?: Partial<CreateLicenseRequest> // For pre-filling from documents
  onSubmit: (data: CreateLicenseRequest) => Promise<void> | void
  onCancel?: () => void
  error?: string
  showCard?: boolean // If false, don't render Card wrapper (for use in Dialog)
}

/**
 * License form component.
 *
 * Handles creating and editing licenses with validation and error handling.
 * Mobile-responsive design with proper accessibility support.
 *
 * @param license - Existing license data (for edit mode)
 * @param onSubmit - Callback function when form is submitted
 * @param onCancel - Optional callback function when form is cancelled
 * @param error - Optional error message to display
 */
export function LicenseForm({ license, initialData, onSubmit, onCancel, error, showCard = true }: LicenseFormProps) {
  const [state, setState] = useState(license?.state || initialData?.state || "")
  const [licenseNumber, setLicenseNumber] = useState(license?.license_number || initialData?.license_number || "")
  const [licenseType, setLicenseType] = useState(license?.license_type || initialData?.license_type || "MD")
  const [issueDate, setIssueDate] = useState(license?.issue_date || initialData?.issue_date || "")
  const [expirationDate, setExpirationDate] = useState(license?.expiration_date || initialData?.expiration_date || "")
  const [status, setStatus] = useState<"active" | "expired" | "inactive" | "suspended">(
    (license?.status as "active" | "expired" | "inactive" | "suspended") ||
    (initialData?.status as "active" | "expired" | "inactive" | "suspended") ||
    "active"
  )
  const [renewalCycleMonths, setRenewalCycleMonths] = useState(
    license?.renewal_cycle_months?.toString() ||
    initialData?.renewal_cycle_months?.toString() ||
    "24"
  )
  const [specialty, setSpecialty] = useState(
    (license?.metadata as { specialty?: string } | null)?.specialty ||
    (initialData?.metadata as { specialty?: string } | null)?.specialty ||
    ""
  )
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({})

  const isEditMode = !!license

  useEffect(() => {
    if (license) {
      setState(license.state)
      setLicenseNumber(license.license_number)
      setLicenseType(license.license_type)
      setIssueDate(license.issue_date)
      setExpirationDate(license.expiration_date)
      setStatus(license.status as "active" | "expired" | "inactive" | "suspended")
      setRenewalCycleMonths(license.renewal_cycle_months?.toString() || "24")
      setSpecialty((license.metadata as { specialty?: string } | null)?.specialty || "")
    }
  }, [license])

  const validate = (): boolean => {
    const errors: Record<string, string> = {}

    if (!state) {
      errors.state = "State is required"
    }

    if (!licenseNumber) {
      errors.licenseNumber = "License number is required"
    } else if (licenseNumber.length < 3) {
      errors.licenseNumber = "License number must be at least 3 characters"
    }

    if (!issueDate) {
      errors.issueDate = "Issue date is required"
    }

    if (!expirationDate) {
      errors.expirationDate = "Expiration date is required"
    } else if (issueDate && new Date(expirationDate) <= new Date(issueDate)) {
      errors.expirationDate = "Expiration date must be after issue date"
    }

    if (!licenseType) {
      errors.licenseType = "License type is required"
    }

    if (!renewalCycleMonths) {
      errors.renewalCycleMonths = "Renewal cycle is required"
    } else {
      const months = parseInt(renewalCycleMonths, 10)
      if (isNaN(months) || months < 1 || months > 120) {
        errors.renewalCycleMonths = "Renewal cycle must be between 1 and 120 months"
      }
    }

    setValidationErrors(errors)
    return Object.keys(errors).length === 0
  }

  const handleUploadSuccess = (extractedData: ExtractedDocumentData) => {
    // Auto-fill form fields from extracted data
    if (extractedData.state) {
      setState(extractedData.state)
    }
    if (extractedData.license_type) {
      setLicenseType(extractedData.license_type)
    }
    if (extractedData.license_number) {
      setLicenseNumber(extractedData.license_number)
    }
    if (extractedData.issue_date) {
      setIssueDate(extractedData.issue_date)
    }
    if (extractedData.expiration_date) {
      setExpirationDate(extractedData.expiration_date)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!validate()) {
      return
    }

    setIsSubmitting(true)
    try {
      await onSubmit({
        state,
        license_number: licenseNumber,
        license_type: licenseType,
        issue_date: issueDate,
        expiration_date: expirationDate,
        status,
        renewal_cycle_months: parseInt(renewalCycleMonths, 10),
        metadata: specialty ? { specialty } : null,
      })
    } finally {
      setIsSubmitting(false)
    }
  }

  const formContent = (
    <>
        {error && (
          <ErrorDisplay
            error={error}
            className="mb-4"
          />
        )}

        <div className="mb-4 pb-4 border-b">
          <DocumentUpload
            documentType="license"
            onUploadSuccess={handleUploadSuccess}
          />
          <p className="text-xs text-muted-foreground mt-2">
            Upload your license document and we'll extract the details automatically.
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-4"
          aria-labelledby="license-form-title"
          noValidate
        >
          <div className="space-y-2">
            <Label htmlFor="state">
              State <span className="text-red-600" aria-label="required">*</span>
            </Label>
            <select
              id="state"
              value={state}
              onChange={(e) => setState(e.target.value)}
              disabled={isSubmitting}
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
              required
              aria-required="true"
              aria-invalid={!!validationErrors.state}
              aria-describedby={validationErrors.state ? "state-error" : undefined}
            >
              <option value="">Select a state</option>
              {US_STATES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
            {validationErrors.state && (
              <p
                id="state-error"
                className="text-sm text-red-600"
                role="alert"
                aria-live="polite"
              >
                {validationErrors.state}
              </p>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="license_number">
                License Number <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <Input
                id="license_number"
                value={licenseNumber}
                onChange={(e) => setLicenseNumber(e.target.value)}
                disabled={isSubmitting}
                required
                aria-required="true"
                aria-invalid={!!validationErrors.licenseNumber}
                aria-describedby={validationErrors.licenseNumber ? "license-number-error" : undefined}
                placeholder="Enter license number"
              />
              {validationErrors.licenseNumber && (
                <p
                  id="license-number-error"
                  className="text-sm text-red-600"
                  role="alert"
                  aria-live="polite"
                >
                  {validationErrors.licenseNumber}
                </p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="license_type">
                License Type <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <select
                id="license_type"
                value={licenseType}
                onChange={(e) => setLicenseType(e.target.value)}
                disabled={isSubmitting}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                required
                aria-required="true"
                aria-invalid={!!validationErrors.licenseType}
                aria-describedby={validationErrors.licenseType ? "license-type-error" : undefined}
              >
                <option value="MD">MD (Medical Doctor)</option>
                <option value="DO">DO (Doctor of Osteopathy)</option>
                <option value="NP">NP (Nurse Practitioner)</option>
                <option value="PA">PA (Physician Assistant)</option>
                <option value="DDS">DDS (Dentist)</option>
                <option value="DMD">DMD (Dentist)</option>
                <option value="DPM">DPM (Podiatrist)</option>
                <option value="OD">OD (Optometrist)</option>
              </select>
              {validationErrors.licenseType && (
                <p
                  id="license-type-error"
                  className="text-sm text-red-600"
                  role="alert"
                  aria-live="polite"
                >
                  {validationErrors.licenseType}
                </p>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="issue_date">
                Issue Date <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <Input
                id="issue_date"
                type="date"
                value={issueDate}
                onChange={(e) => setIssueDate(e.target.value)}
                disabled={isSubmitting}
                required
                aria-required="true"
                aria-invalid={!!validationErrors.issueDate}
                aria-describedby={validationErrors.issueDate ? "issue-date-error" : undefined}
              />
              {validationErrors.issueDate && (
                <p
                  id="issue-date-error"
                  className="text-sm text-red-600"
                  role="alert"
                  aria-live="polite"
                >
                  {validationErrors.issueDate}
                </p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="expiration_date">
                Expiration Date <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <Input
                id="expiration_date"
                type="date"
                value={expirationDate}
                onChange={(e) => setExpirationDate(e.target.value)}
                disabled={isSubmitting}
                required
                aria-required="true"
                aria-invalid={!!validationErrors.expirationDate}
                aria-describedby={validationErrors.expirationDate ? "expiration-date-error" : undefined}
              />
              {validationErrors.expirationDate && (
                <p
                  id="expiration-date-error"
                  className="text-sm text-red-600"
                  role="alert"
                  aria-live="polite"
                >
                  {validationErrors.expirationDate}
                </p>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="status">
                Status <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <select
                id="status"
                value={status}
                onChange={(e) => setStatus(e.target.value as "active" | "expired" | "inactive" | "suspended")}
                disabled={isSubmitting}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                required
                aria-required="true"
              >
                <option value="active">Active</option>
                <option value="expired">Expired</option>
                <option value="inactive">Inactive</option>
                <option value="suspended">Suspended</option>
              </select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="renewal_cycle_months">
                Renewal Cycle (Months) <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <Input
                id="renewal_cycle_months"
                type="number"
                min="1"
                max="120"
                value={renewalCycleMonths}
                onChange={(e) => setRenewalCycleMonths(e.target.value)}
                disabled={isSubmitting}
                required
                aria-required="true"
                aria-invalid={!!validationErrors.renewalCycleMonths}
                aria-describedby={validationErrors.renewalCycleMonths ? "renewal-cycle-error" : undefined}
                placeholder="24"
              />
              {validationErrors.renewalCycleMonths && (
                <p
                  id="renewal-cycle-error"
                  className="text-sm text-red-600"
                  role="alert"
                  aria-live="polite"
                >
                  {validationErrors.renewalCycleMonths}
                </p>
              )}
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="specialty">
              Specialty <span className="text-muted-foreground text-xs">(Optional)</span>
            </Label>
            <Input
              id="specialty"
              value={specialty}
              onChange={(e) => setSpecialty(e.target.value)}
              disabled={isSubmitting}
              placeholder="e.g., Internal Medicine"
              aria-describedby="specialty-hint"
            />
            <p id="specialty-hint" className="text-xs text-muted-foreground sr-only">
              Optional field for medical specialty
            </p>
          </div>

          <div className="flex flex-col sm:flex-row gap-2 pt-2">
            <Button
              type="submit"
              disabled={isSubmitting}
              className="flex-1 sm:flex-initial"
              aria-busy={isSubmitting}
            >
              {isSubmitting ? (
                <>
                  <span className="sr-only">Submitting...</span>
                  <span aria-hidden="true">Submitting...</span>
                </>
              ) : isEditMode ? (
                "Update License"
              ) : (
                "Add License"
              )}
            </Button>
            {onCancel && (
              <Button
                type="button"
                variant="outline"
                onClick={onCancel}
                disabled={isSubmitting}
                className="flex-1 sm:flex-initial"
              >
                Cancel
              </Button>
            )}
          </div>
        </form>
    </>
  )

  if (!showCard) {
    return formContent
  }

  return (
    <Card className="w-full max-w-2xl mx-auto">
      <CardHeader>
        <CardTitle id="license-form-title">
          {isEditMode ? "Edit License" : "Add License"}
        </CardTitle>
        <CardDescription>
          {isEditMode
            ? "Update license information"
            : "Add a new medical license to your profile"}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {formContent}
      </CardContent>
    </Card>
  )
}

