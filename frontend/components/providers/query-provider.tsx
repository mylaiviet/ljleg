"use client"

import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { useState } from "react"

/**
 * Provides TanStack Query client to the application.
 *
 * Creates a new QueryClient instance and wraps children
 * with QueryClientProvider for server state management.
 *
 * Optimized retry strategy:
 * - Authentication errors (401): No retry, fail fast to trigger redirect
 * - Other errors: Limited retries to prevent cascading failures
 */
export function QueryProvider({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 60 * 1000, // 1 minute
            refetchOnWindowFocus: false,
            retry: (failureCount, error) => {
              // Don't retry on authentication errors (401)
              // These should trigger immediate redirect to login
              if (error instanceof Error && error.message.includes('Not authenticated')) {
                return false
              }

              // Don't retry on 4xx client errors (except 408 timeout)
              if (error instanceof Response && error.status >= 400 && error.status < 500 && error.status !== 408) {
                return false
              }

              // Limit retries to 2 attempts for other errors
              return failureCount < 2
            },
            retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 5000),
          },
        },
      })
  )

  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  )
}
