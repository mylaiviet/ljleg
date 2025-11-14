"use client"

import { useMemo, useState, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { UserPlus, UserMinus, Search } from "lucide-react"
import { fetchApi, DELEGATION_API, ADMIN_API } from "@/lib/api"
import { LoadingSpinner, ErrorDisplay } from "@/components/ui/loading"

// API Response interfaces
interface DelegationResponse {
  id: string
  provider_id: string
  provider_name: string
  provider_npi: string
  delegate_email: string
  delegate_name: string
  permissions: string[]
  created_at: string
  updated_at: string
}

interface ListDelegationsResponse {
  delegations: DelegationResponse[]
  total: number
}

interface ProviderSummary {
  id: string
  email: string
  first_name: string
  last_name: string
  npi: string
  role: string
  is_active: boolean
  total_licenses: number
  active_licenses: number
  compliance_status: string
}

interface ProviderListResponse {
  total: number
  skip: number
  limit: number
  providers: ProviderSummary[]
}

// Component interfaces
interface Delegation {
  id: string
  delegateEmail: string
  delegateName: string
  providerName: string
  providerNpi: string
  permissions: string[]
  createdAt: string
}

interface ProviderOption {
  id: string
  name: string
  npi: string
}

/**
 * Delegation management page for administrators.
 *
 * Manages provider delegates using the backend API.
 *
 * Note: Auth and layout handled by parent dashboard/layout.tsx
 */
function DelegationManagementContent() {
  const [providers, setProviders] = useState<ProviderOption[]>([])
  const [delegations, setDelegations] = useState<Delegation[]>([])
  const [searchTerm, setSearchTerm] = useState("")
  const [isAddDialogOpen, setIsAddDialogOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  // Fetch providers and delegations on mount
  useEffect(() => {
    const loadData = async () => {
      setIsLoading(true)
      setError(null)

      try {
        // Fetch providers (filter by role=provider)
        const providersResponse = await fetchApi<ProviderListResponse>(
          `${ADMIN_API.PROVIDERS}?role_filter=provider&limit=1000&active_only=true`
        )

        // Transform providers to component format
        const providerOptions: ProviderOption[] = providersResponse.providers.map((p) => ({
          id: p.id,
          name: `Dr. ${p.first_name} ${p.last_name}`,
          npi: p.npi || "",
        }))
        setProviders(providerOptions)

        // Fetch delegations
        const delegationsResponse = await fetchApi<ListDelegationsResponse>(DELEGATION_API.LIST)

        // Transform delegations to component format
        const delegationList: Delegation[] = delegationsResponse.delegations.map((d) => ({
          id: d.id,
          delegateEmail: d.delegate_email,
          delegateName: d.delegate_name,
          providerName: d.provider_name,
          providerNpi: d.provider_npi,
          permissions: d.permissions,
          createdAt: d.created_at,
        }))
        setDelegations(delegationList)
      } catch (err) {
        console.error("Failed to load delegation data:", err)
        setError(err instanceof Error ? err.message : "Failed to load delegation data")
      } finally {
        setIsLoading(false)
      }
    }

    loadData()
  }, [])

  const filteredDelegations = useMemo(() => {
    if (!searchTerm.trim()) {
      return delegations
    }

    const query = searchTerm.toLowerCase()
    return delegations.filter(
      (delegation) =>
        delegation.delegateName.toLowerCase().includes(query) ||
        delegation.delegateEmail.toLowerCase().includes(query) ||
        delegation.providerName.toLowerCase().includes(query)
    )
  }, [delegations, searchTerm])

  const handleAddDelegate = async (
    delegateName: string,
    email: string,
    providerId: string,
    permissions: string[]
  ) => {
    const provider = providers.find((item) => item.id === providerId)

    if (!provider) {
      console.warn("Provider not found for delegation", providerId)
      return
    }

    setIsSubmitting(true)
    try {
      // Call API to create delegation
      const response = await fetchApi<DelegationResponse>(DELEGATION_API.ASSIGN, {
        method: "POST",
        body: JSON.stringify({
          delegate_email: email,
          delegate_name: delegateName,
          permissions,
        }),
      })

      // Transform API response to component format
      const newDelegation: Delegation = {
        id: response.id,
        delegateEmail: response.delegate_email,
        delegateName: response.delegate_name,
        providerName: response.provider_name,
        providerNpi: response.provider_npi,
        permissions: response.permissions,
        createdAt: response.created_at,
      }

      setDelegations((prev) => [newDelegation, ...prev])
      setIsAddDialogOpen(false)
    } catch (err) {
      console.error("Failed to add delegate:", err)
      setError(err instanceof Error ? err.message : "Failed to add delegate")
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleRemoveDelegate = async (delegationId: string) => {
    try {
      // Call API to revoke delegation
      await fetchApi(DELEGATION_API.REVOKE(delegationId), {
        method: "DELETE",
      })

      // Remove from local state
      setDelegations((prev) => prev.filter((delegation) => delegation.id !== delegationId))
    } catch (err) {
      console.error("Failed to remove delegate:", err)
      setError(err instanceof Error ? err.message : "Failed to remove delegate")
    }
  }

  if (isLoading) {
    return (
      <div className="p-6 max-w-6xl mx-auto">
        <LoadingSpinner />
      </div>
    )
  }

  if (error && delegations.length === 0 && providers.length === 0) {
    return (
      <div className="p-6 max-w-6xl mx-auto">
        <ErrorDisplay error={error} />
      </div>
    )
  }

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      {error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-md p-4">
          <p className="text-sm text-red-800 dark:text-red-200">{error}</p>
        </div>
      )}

      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold">
            <span className="text-deep-teal">Delegation</span>{" "}
            <span className="text-navy-blue">Management</span>
          </h1>
          <p className="text-muted-foreground mt-1">
            Assign delegates who can manage credentials on behalf of providers.
          </p>
        </div>

        <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
          <DialogTrigger asChild>
            <Button size="lg">
              <UserPlus className="mr-2 h-4 w-4" />
              Add Delegate
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Add Delegate</DialogTitle>
            </DialogHeader>
            <AddDelegateForm
              providers={providers}
              onSubmit={handleAddDelegate}
              onCancel={() => setIsAddDialogOpen(false)}
              isSubmitting={isSubmitting}
            />
          </DialogContent>
        </Dialog>
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle className="text-navy-blue">Active Delegations</CardTitle>
              <CardDescription>
                {filteredDelegations.length} active delegation
                {filteredDelegations.length === 1 ? "" : "s"}
              </CardDescription>
            </div>
            <div className="flex items-center gap-2">
              <Search className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
              <Input
                placeholder="Search delegates or providers…"
                value={searchTerm}
                onChange={(event) => setSearchTerm(event.target.value)}
                className="w-full sm:w-72"
              />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Delegate</TableHead>
                <TableHead>Provider</TableHead>
                <TableHead>Permissions</TableHead>
                <TableHead>Since</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredDelegations.map((delegation) => (
                <TableRow key={delegation.id}>
                  <TableCell>
                    <div>
                      <p className="font-medium">{delegation.delegateName}</p>
                      <p className="text-sm text-muted-foreground">{delegation.delegateEmail}</p>
                    </div>
                  </TableCell>
                  <TableCell>
                    <div>
                      <p className="font-medium">{delegation.providerName}</p>
                      <p className="text-sm text-muted-foreground">NPI: {delegation.providerNpi}</p>
                    </div>
                  </TableCell>
                  <TableCell>
                    <div className="flex flex-wrap gap-1.5">
                      {delegation.permissions.map((permission) => (
                        <Badge key={permission} variant="secondary" className="text-xs capitalize">
                          {permission.replace(/_/g, " ")}
                        </Badge>
                      ))}
                    </div>
                  </TableCell>
                  <TableCell>
                    {new Date(delegation.createdAt).toLocaleDateString(undefined, {
                      month: "short",
                      day: "numeric",
                      year: "numeric",
                    })}
                  </TableCell>
                  <TableCell className="text-right">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleRemoveDelegate(delegation.id)}
                    >
                      <UserMinus className="h-4 w-4 text-red-500" aria-hidden="true" />
                      <span className="sr-only">Remove delegate</span>
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
              {filteredDelegations.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} className="py-10 text-center text-muted-foreground">
                    No delegations found. Add a delegate to get started.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  )
}

function AddDelegateForm({
  providers,
  onSubmit,
  onCancel,
  isSubmitting,
}: {
  providers: ProviderOption[]
  onSubmit: (delegateName: string, email: string, providerId: string, permissions: string[]) => Promise<void>
  onCancel: () => void
  isSubmitting: boolean
}) {
  const [delegateName, setDelegateName] = useState("")
  const [email, setEmail] = useState("")
  const [providerId, setProviderId] = useState(providers[0]?.id ?? "")
  const [permissions, setPermissions] = useState<string[]>(["view_licenses"])

  const availablePermissions = [
    { value: "view_licenses", label: "View Licenses" },
    { value: "manage_licenses", label: "Manage Licenses" },
    { value: "view_cme", label: "View CME Activities" },
    { value: "manage_cme", label: "Manage CME Activities" },
    { value: "view_compliance", label: "View Compliance Status" },
  ]

  const togglePermission = (permission: string) => {
    setPermissions((previous) =>
      previous.includes(permission)
        ? previous.filter((item) => item !== permission)
        : [...previous, permission]
    )
  }

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    await onSubmit(delegateName.trim(), email.trim(), providerId, permissions)
    setDelegateName("")
    setEmail("")
    setPermissions(["view_licenses"])
  }

  const isSubmitDisabled =
    !delegateName.trim() || !email.trim() || !providerId || permissions.length === 0

  return (
    <form className="space-y-5" onSubmit={handleSubmit}>
      <div className="space-y-2">
        <Label htmlFor="delegate-name">Delegate Name</Label>
        <Input
          id="delegate-name"
          placeholder="Mary Johnson"
          value={delegateName}
          onChange={(event) => setDelegateName(event.target.value)}
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor="delegate-email">Delegate Email</Label>
        <Input
          id="delegate-email"
          type="email"
          placeholder="assistant@example.com"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          required
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor="provider">Provider</Label>
        <select
          id="provider"
          className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
          value={providerId}
          onChange={(event) => setProviderId(event.target.value)}
        >
          {providers.map((provider) => (
            <option key={provider.id} value={provider.id}>
              {provider.name} (NPI: {provider.npi})
            </option>
          ))}
        </select>
      </div>

      <div>
        <Label>Permissions</Label>
        <div className="mt-3 space-y-2">
          {availablePermissions.map((permission) => (
            <label key={permission.value} className="flex cursor-pointer items-center gap-2">
              <input
                type="checkbox"
                checked={permissions.includes(permission.value)}
                onChange={() => togglePermission(permission.value)}
                className="h-4 w-4 rounded border-input text-primary focus:ring-primary"
              />
              <span className="text-sm">{permission.label}</span>
            </label>
          ))}
        </div>
      </div>

      <div className="flex items-center gap-2">
        <Button type="submit" disabled={isSubmitDisabled || isSubmitting}>
          {isSubmitting ? "Adding..." : "Add Delegate"}
        </Button>
        <Button variant="outline" type="button" onClick={onCancel} disabled={isSubmitting}>
          Cancel
        </Button>
      </div>
    </form>
  )
}

export default function DelegationManagementPage() {
  return <DelegationManagementContent />
}
