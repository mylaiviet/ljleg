"use client"

import { useState, useEffect } from "react"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { useAuth } from "@/hooks/use-auth"
import { Users } from "lucide-react"
import { LoadingSpinner } from "@/components/ui/loading"
import { fetchApi, DELEGATION_API } from "@/lib/api"
import { isClient } from "@/lib/utils"


interface ProviderSummary {
  id: string
  first_name: string
  last_name: string
  email: string
  npi?: string
  permissions: string[]
  delegation_id: string
  delegated_at: string
}

interface AssignedProvidersResponse {
  providers: ProviderSummary[]
  total: number
}

export function ProviderSwitcher() {
  const { user } = useAuth()
  const [assignedProviders, setAssignedProviders] = useState<ProviderSummary[]>([])
  const [selectedProviderId, setSelectedProviderId] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (user?.role !== "delegate") {
      setIsLoading(false)
      return
    }

    const loadAssignedProviders = async () => {
      setIsLoading(true)
      setError(null)
      try {
        const data = await fetchApi<AssignedProvidersResponse>(
          DELEGATION_API.ASSIGNED_PROVIDERS
        )
        setAssignedProviders(data.providers)

        // Try to load previously selected provider from local storage
        if (isClient()) {
          const storedProviderId = localStorage.getItem("selectedProviderId")
          if (storedProviderId && data.providers.some(p => p.id === storedProviderId)) {
            setSelectedProviderId(storedProviderId)
          } else if (data.providers.length > 0) {
            setSelectedProviderId(data.providers[0].id)
          }
        } else if (data.providers.length > 0) {
          setSelectedProviderId(data.providers[0].id)
        }
      } catch (err) {
        console.error("Failed to load assigned providers:", err)
        setError("Failed to load assigned providers.")
      } finally {
        setIsLoading(false)
      }
    }

    loadAssignedProviders()
  }, [user?.role])

  useEffect(() => {
    if (isClient()) {
      if (selectedProviderId) {
        localStorage.setItem("selectedProviderId", selectedProviderId)
      } else {
        localStorage.removeItem("selectedProviderId")
      }
    }
  }, [selectedProviderId])

  if (user?.role !== "delegate") {
    return null // Only show for delegates
  }

  if (isLoading) {
    return <LoadingSpinner className="p-2" />
  }

  if (error) {
    return <span className="text-red-500 text-sm">{error}</span>
  }

  if (assignedProviders.length === 0) {
    return <span className="text-muted-foreground text-sm">No providers assigned</span>
  }

  return (
    <div className="flex items-center gap-2">
      <Users className="h-4 w-4 text-muted-foreground" />
      <span className="text-sm text-muted-foreground">Viewing:</span>
      <Select
        value={selectedProviderId || ""}
        onValueChange={(value) => setSelectedProviderId(value)}
        disabled={isLoading}
      >
        <SelectTrigger className="w-[200px]">
          <SelectValue placeholder="Select Provider" />
        </SelectTrigger>
        <SelectContent>
          {assignedProviders.map((provider) => (
            <SelectItem key={provider.id} value={provider.id}>
              {provider.first_name} {provider.last_name} ({provider.email})
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}
