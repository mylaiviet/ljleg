"use client"

import { useState, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { ErrorDisplay } from "@/components/ui/loading"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { DocumentUpload } from "@/components/upload/document-upload"
import type { CMEActivity, CreateCMEActivityRequest } from "@/lib/types"
import { CME_CATEGORIES, CME_ACTIVITY_TYPES, US_STATES } from "@/lib/types"
import type { ExtractedDocumentData } from "@/hooks/use-document-upload"

interface CMEActivityFormProps {
  activity?: CMEActivity
  initialData?: Partial<CreateCMEActivityRequest> // For pre-filling from documents
  onSubmit: (data: CreateCMEActivityRequest) => Promise<void> | void
  onCancel?: () => void
  error?: string
  showCard?: boolean // If false, don't render Card wrapper (for use in Dialog)
}

/**
 * CME activity form component.
 *
 * Handles creating and editing CME activities.
 */
export function CMEActivityForm({
  activity,
  initialData,
  onSubmit,
  onCancel,
  error,
  showCard = true,
}: CMEActivityFormProps) {
  const [title, setTitle] = useState(activity?.title || initialData?.title || "")
  const [provider, setProvider] = useState(activity?.provider || initialData?.provider || "")
  const [activityType, setActivityType] = useState(activity?.activity_type || initialData?.activity_type || "Online Course")
  const [category, setCategory] = useState(activity?.category || initialData?.category || "Clinical")
  const [credits, setCredits] = useState(activity?.credits?.toString() || initialData?.credits?.toString() || "")
  const [completionDate, setCompletionDate] = useState(activity?.completion_date || initialData?.completion_date || "")
  const [state, setState] = useState(activity?.state || initialData?.state || "")
  const [certificateUrl, setCertificateUrl] = useState(activity?.certificate_url || initialData?.certificate_url || "")
  const [notes, setNotes] = useState(activity?.notes || initialData?.notes || "")
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({})

  const isEditMode = !!activity

  useEffect(() => {
    if (activity) {
      setTitle(activity.title)
      setProvider(activity.provider)
      setActivityType(activity.activity_type)
      setCategory(activity.category)
      setCredits(activity.credits.toString())
      setCompletionDate(activity.completion_date)
      setState(activity.state || "")
      setCertificateUrl(activity.certificate_url || "")
      setNotes(activity.notes || "")
    }
  }, [activity])

  const validate = (): boolean => {
    const errors: Record<string, string> = {}

    if (!title.trim()) {
      errors.title = "Title is required"
    }

    if (!provider.trim()) {
      errors.provider = "Provider is required"
    }

    if (!activityType) {
      errors.activityType = "Activity type is required"
    }

    if (!category) {
      errors.category = "Category is required"
    }

    if (!completionDate) {
      errors.completionDate = "Completion date is required"
    } else {
      const completion = new Date(completionDate)
      const today = new Date()
      today.setHours(0, 0, 0, 0)
      if (completion > today) {
        errors.completionDate = "Completion date cannot be in the future"
      }
    }

    const creditsNum = parseFloat(credits)
    if (!credits || isNaN(creditsNum)) {
      errors.credits = "Credits must be a valid number"
    } else if (creditsNum <= 0) {
      errors.credits = "Credits must be greater than 0"
    }

    setValidationErrors(errors)
    return Object.keys(errors).length === 0
  }

  const handleUploadSuccess = (extractedData: ExtractedDocumentData) => {
    // Auto-fill form fields from extracted data
    if (extractedData.title) {
      setTitle(extractedData.title)
    }
    if (extractedData.provider) {
      setProvider(extractedData.provider)
    }
    if (extractedData.activity_type) {
      setActivityType(extractedData.activity_type)
    }
    if (extractedData.category) {
      setCategory(extractedData.category)
    }
    if (extractedData.credits) {
      setCredits(extractedData.credits.toString())
    }
    if (extractedData.completion_date) {
      setCompletionDate(extractedData.completion_date)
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
        title: title.trim(),
        provider: provider.trim(),
        activity_type: activityType,
        category,
        credits: parseFloat(credits),
        completion_date: completionDate,
        state: state || null,
        certificate_url: certificateUrl.trim() || null,
        notes: notes.trim() || null,
      })
    } finally {
      setIsSubmitting(false)
    }
  }

  const formContent = (
    <>
      {error && <ErrorDisplay error={error} className="mb-4" />}

      <div className="mb-4 pb-4 border-b">
        <DocumentUpload
          documentType="cme_certificate"
          onUploadSuccess={handleUploadSuccess}
        />
        <p className="text-xs text-muted-foreground mt-2">
          Upload your CME certificate and we'll extract the activity details automatically.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="title">
              Title <span className="text-red-600" aria-label="required">*</span>
            </Label>
            <Input
              id="title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              disabled={isSubmitting}
              required
              placeholder="e.g., Pain Management and Opioid Prescribing"
            />
            {validationErrors.title && (
              <p className="text-sm text-red-600">{validationErrors.title}</p>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="provider">
                Provider <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <Input
                id="provider"
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
                disabled={isSubmitting}
                required
                placeholder="e.g., American Medical Association"
              />
              {validationErrors.provider && (
                <p className="text-sm text-red-600">{validationErrors.provider}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="activity_type">
                Activity Type <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <select
                id="activity_type"
                value={activityType}
                onChange={(e) => setActivityType(e.target.value)}
                disabled={isSubmitting}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                required
              >
                {CME_ACTIVITY_TYPES.map((type) => (
                  <option key={type.value} value={type.value}>
                    {type.label}
                  </option>
                ))}
              </select>
              {validationErrors.activityType && (
                <p className="text-sm text-red-600">{validationErrors.activityType}</p>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="category">
                Category <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <select
                id="category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                disabled={isSubmitting}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                required
              >
                {CME_CATEGORIES.map((cat) => (
                  <option key={cat.value} value={cat.value}>
                    {cat.label}
                  </option>
                ))}
              </select>
              {validationErrors.category && (
                <p className="text-sm text-red-600">{validationErrors.category}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="credits">
                Credits <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <Input
                id="credits"
                type="number"
                step="0.1"
                min="0.1"
                value={credits}
                onChange={(e) => setCredits(e.target.value)}
                disabled={isSubmitting}
                required
                placeholder="e.g., 5.0"
              />
              {validationErrors.credits && (
                <p className="text-sm text-red-600">{validationErrors.credits}</p>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="completion_date">
                Completion Date <span className="text-red-600" aria-label="required">*</span>
              </Label>
              <Input
                id="completion_date"
                type="date"
                value={completionDate}
                onChange={(e) => setCompletionDate(e.target.value)}
                disabled={isSubmitting}
                required
              />
              {validationErrors.completionDate && (
                <p className="text-sm text-red-600">{validationErrors.completionDate}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="state">
                State <span className="text-muted-foreground text-xs">(Optional)</span>
              </Label>
              <select
                id="state"
                value={state}
                onChange={(e) => setState(e.target.value)}
                disabled={isSubmitting}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <option value="">No specific state</option>
                {US_STATES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="certificate_url">
              Certificate URL <span className="text-muted-foreground text-xs">(Optional)</span>
            </Label>
            <Input
              id="certificate_url"
              type="url"
              value={certificateUrl}
              onChange={(e) => setCertificateUrl(e.target.value)}
              disabled={isSubmitting}
              placeholder="https://example.com/certificate.pdf"
              aria-describedby="certificate-url-hint"
            />
            <p id="certificate-url-hint" className="text-xs text-muted-foreground">
              URL to certificate or document
            </p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="notes">Notes (Optional)</Label>
            <textarea
              id="notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              disabled={isSubmitting}
              rows={3}
              className="flex min-h-[80px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
              placeholder="Additional notes about this activity"
            />
          </div>

          <div className="flex gap-2">
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting
                ? "Submitting..."
                : isEditMode
                  ? "Update Activity"
                  : "Add Activity"}
            </Button>
            {onCancel && (
              <Button type="button" variant="outline" onClick={onCancel} disabled={isSubmitting}>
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
    <Card>
      <CardHeader>
        <CardTitle>{isEditMode ? "Edit Activity" : "Add CME Activity"}</CardTitle>
        <CardDescription>
          {isEditMode
            ? "Update CME activity information"
            : "Add a new continuing medical education activity"}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {formContent}
      </CardContent>
    </Card>
  )
}

