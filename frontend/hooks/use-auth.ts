"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { fetchApi, AUTH_API, getAuthToken } from "@/lib/api"
import { storeTokens, storeUser, clearAuthData, getCurrentUser } from "@/lib/auth"
import type {
  LoginRequest,
  RegisterRequest,
  TokenResponse,
  UserResponse,
  UserDetailResponse,
} from "@/lib/types"

/**
 * Hook for user authentication.
 *
 * Provides login, register, logout, and current user functionality.
 */
export function useAuth() {
  const router = useRouter()
  const queryClient = useQueryClient()

  /**
   * Register a new user.
   * Note: Registration returns user data, but user must login to get tokens.
   */
  const registerMutation = useMutation({
    mutationFn: async (data: RegisterRequest): Promise<UserResponse> => {
      return fetchApi<UserResponse>(AUTH_API.REGISTER, {
        method: "POST",
        body: JSON.stringify(data),
      }, false) // Don't retry on 401 for registration
    },
    onSuccess: () => {
      // After successful registration, redirect to login
      router.push("/login?registered=true")
    },
  })

  /**
   * Login user - Non-blocking authentication pattern (ADR-005).
   *
   * CRITICAL DESIGN DECISION (Commit 3675749 - "Nuclear Option"):
   * ═══════════════════════════════════════════════════════════════
   *
   * User authentication completes IMMEDIATELY after receiving JWT tokens.
   * Secondary data (user profile) loads asynchronously in background.
   *
   * KEY PRINCIPLE: Valid JWT token = user is authenticated, period.
   * Profile data is secondary and can load asynchronously without affecting
   * login success. This implements standard OAuth/OIDC pattern.
   *
   * HISTORY: This was changed from a blocking pattern (2-sequential API calls)
   * which caused a 10-hour debugging session (ISSUE-026). Original code would
   * fail login if /api/auth/me endpoint had ANY issue, even with valid tokens.
   *
   * RELATED DOCUMENTATION:
   * - ADR-005: Non-Blocking Authentication Flow Decision
   * - KB-041: Cascading Auth Failure Anti-Pattern (ISSUE-026 root cause)
   * - ISSUE-026: Browser Login Cascading Failure (10+ hour debug session)
   * - ISSUE-027: Dashboard Runtime Error (isClient type mismatch)
   * - AUTH_FLOW_GUIDE.md: Complete walkthrough and testing guide
   *
   * DO NOT CHANGE THIS PATTERN WITHOUT REVIEWING ADR-005 FIRST
   */
  const loginMutation = useMutation({
    mutationFn: async (data: LoginRequest): Promise<TokenResponse> => {
      return fetchApi<TokenResponse>(AUTH_API.LOGIN, {
        method: "POST",
        body: JSON.stringify(data),
      }, false) // Don't retry on 401 for login
    },
    onSuccess: async (tokenData) => {
      // STEP 1: Store tokens immediately
      // At this point, user is AUTHENTICATED (has valid JWT tokens)
      storeTokens(tokenData)

      // STEP 2: Redirect to original page or dashboard
      // Check if there's a redirect parameter in the URL
      let redirectPath = "/dashboard"
      if (typeof window !== "undefined") {
        const params = new URLSearchParams(window.location.search)
        const redirect = params.get("redirect")
        if (redirect && redirect.startsWith("/")) {
          redirectPath = redirect
        }
      }

      // 🔑 KEY: No waiting for secondary API calls
      // 🔑 User is authenticated with valid tokens
      // This prevents cascading failures if /auth/me endpoint has issues
      router.push(redirectPath)

      // STEP 3: Fetch user profile in background (non-blocking)
      // This is a "nice to have" - doesn't affect login success
      // Allows the dashboard page to load immediately while profile data loads
      // If profile endpoint is down, user can still use authenticated app
      try {
        const user = await fetchApi<UserDetailResponse>(AUTH_API.ME)
        storeUser(user)
        queryClient.setQueryData(["auth", "me"], user)
      } catch (error) {
        // CRITICAL: Don't fail the login or call clearAuthData() here
        // User is already authenticated via valid tokens
        // Profile fetch is non-blocking and can fail without breaking login
        console.warn("Failed to fetch user profile (non-blocking):", error)

        // Invalidate cache so fresh fetch happens on next page load
        // This ensures we retry later instead of showing stale data
        queryClient.invalidateQueries({ queryKey: ["auth", "me"] })
      }
    },
  })

  /**
   * Get current user.
   */
  const { data: user, isLoading } = useQuery<UserDetailResponse | null>({
    queryKey: ["auth", "me"],
    queryFn: async () => {
      try {
        return await fetchApi<UserDetailResponse>(AUTH_API.ME)
      } catch {
        // If API fails, try localStorage
        return getCurrentUser()
      }
    },
    initialData: getCurrentUser,
    staleTime: 5 * 60 * 1000, // 5 minutes
    enabled: !!getAuthToken(), // Only fetch if we have a token
  })

  /**
   * Logout user.
   */
  const logout = () => {
    clearAuthData()
    queryClient.clear()
    router.push("/login")
  }

  return {
    user,
    token: getAuthToken(),
    isLoading,
    register: registerMutation.mutate,
    registerAsync: registerMutation.mutateAsync,
    isRegistering: registerMutation.isPending,
    registerError: registerMutation.error,
    login: loginMutation.mutate,
    loginAsync: loginMutation.mutateAsync,
    isLoggingIn: loginMutation.isPending,
    loginError: loginMutation.error,
    logout,
  }
}
