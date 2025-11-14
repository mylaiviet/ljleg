# Authentication Flow Guide

**Date:** 2025-11-10
**Status:** Complete Documentation
**Related Issues:** ISSUE-026, ISSUE-027
**Related ADR:** ADR-005
**Related Commits:** 3675749, 4350a03

---

## Overview

This guide documents the complete authentication flow in CredentialMate, including how to properly handle blocking vs non-blocking API calls, and lessons learned from 10+ hours of debugging.

**Critical Principle:** Valid JWT token = User is authenticated. Profile data is secondary and can load asynchronously.

---

## Complete Authentication Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    User Navigates to Login                       │
│                  http://localhost:3000/login                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Login Form Component                           │
│  - Email input: admin@test.com                                  │
│  - Password input: test1234                                     │
│  - Submit button (triggers onSuccess callback)                  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│          POST /api/auth/login (Backend Endpoint)                │
│  Request: { email, password }                                   │
│  Response: { access_token, refresh_token, token_type, ... }     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                  ✅ SUCCESS (HTTP 200)
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              Login Hook onSuccess Callback                       │
│  File: frontend/hooks/use-auth.ts (lines 51-71)                 │
│  Step 1: storeTokens(tokenData)                                 │
│          ├─ localStorage.setItem("access_token", ...)           │
│          └─ localStorage.setItem("refresh_token", ...)          │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│     ✅ Step 2: Redirect to Dashboard IMMEDIATELY                │
│     router.push("/dashboard")                                   │
│                                                                 │
│     🔑 KEY: No waiting for secondary API calls                 │
│     User is authenticated with valid tokens                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
          ┌──────────────────┼──────────────────┐
          │                  │                  │
          ▼                  ▼                  ▼
   ┌──────────────┐    ┌──────────────┐   ┌─────────────┐
   │  Browser     │    │ Backend      │   │ localStorage│
   │ Navigation   │    │ Processes    │   │ Has Tokens  │
   └──────────────┘    └──────────────┘   └─────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│              Dashboard Page Renders                              │
│  URL: http://localhost:3000/dashboard                           │
│  Status: ✅ User redirected successfully                        │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
         ┌────────────────────────────────┐
         │ BACKGROUND (Non-Blocking)      │
         │ ────────────────────────────    │
         │ GET /api/auth/me with Bearer   │
         │ (Fetches user profile)         │
         │                                │
         │ If succeeds: Store profile ✅  │
         │ If fails: Log warning ⚠️       │
         │ (User still logged in!)        │
         └────────────────────────────────┘

```

---

## Step-by-Step Walkthrough

### Step 1: User Submits Login Form

```typescript
// File: frontend/components/auth/login-form.tsx
const handleSubmit = (e: React.FormEvent) => {
  e.preventDefault()
  login({ email, password })  // Triggers loginMutation
}
```

### Step 2: Frontend Calls Login Endpoint

```typescript
// File: frontend/hooks/use-auth.ts (lines 44-49)
const loginMutation = useMutation({
  mutationFn: async (data: LoginRequest): Promise<TokenResponse> => {
    return fetchApi<TokenResponse>(AUTH_API.LOGIN, {
      method: "POST",
      body: JSON.stringify(data),
    }, false)  // Don't retry on 401
  },
  // ... onSuccess handler below
})
```

**Network Request:**
```bash
POST http://localhost:8000/api/auth/login
Content-Type: application/json

{
  "email": "admin@test.com",
  "password": "test1234"
}
```

### Step 3: Backend Validates & Returns Tokens

```bash
HTTP/1.1 200 OK
Content-Type: application/json

{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Step 4: Frontend onSuccess Handler (Non-Blocking Pattern)

```typescript
// File: frontend/hooks/use-auth.ts (lines 51-71)
onSuccess: async (tokenData) => {
  // STEP 1: Store tokens immediately
  storeTokens(tokenData)
  // ├─ localStorage.setItem("access_token", tokenData.access_token)
  // ├─ localStorage.setItem("refresh_token", tokenData.refresh_token)
  // └─ Both tokens now available for subsequent requests

  // STEP 2: Redirect to dashboard IMMEDIATELY
  // 🔑 KEY: No waiting for secondary API calls
  // 🔑 User is authenticated with valid tokens
  router.push("/dashboard")

  // STEP 3: Fetch profile in background (non-blocking)
  // This is fire-and-forget - doesn't affect login success
  try {
    const user = await fetchApi<UserDetailResponse>(AUTH_API.ME)
    storeUser(user)  // Store profile data
    queryClient.setQueryData(["auth", "me"], user)  // Update cache
  } catch (error) {
    // 🔑 KEY: Don't fail the login if profile fetch fails
    // Log warning but continue - user still has valid tokens
    console.warn("Failed to fetch user profile (non-blocking):", error)

    // Invalidate cache so it retries on next page load
    queryClient.invalidateQueries({ queryKey: ["auth", "me"] })
  }
}
```

### Step 5: Browser Navigation Completes

- URL changes to `/dashboard`
- Dashboard component mounts
- `useAuth()` hook is called
- Returns `user` object (from cache or localStorage)
- Dashboard renders successfully

---

## The Nuclear Option Explained

### What Was Wrong (Before Commit 3675749)

```typescript
// ❌ OLD CODE - BROKEN PATTERN
onSuccess: async (tokenData) => {
  storeTokens(tokenData)  // Step 1: Store tokens ✅

  try {
    // Step 2: BLOCKING - Waits for this API call
    const user = await fetchApi<UserDetailResponse>(AUTH_API.ME)
    storeUser(user)
    router.push("/dashboard")  // Step 3: Only if step 2 succeeds
  } catch (error) {
    // If step 2 fails, erase everything
    clearAuthData()  // 🔴 CLEARS VALID TOKENS!
    throw error     // 🔴 Login shows as failed!
  }
}
```

**Cascading Failure Scenario:**
1. POST /api/auth/login → 200 OK ✅ (user receives valid tokens)
2. GET /api/auth/me → 500 Server Error ❌ (something wrong with profile endpoint)
3. Frontend calls clearAuthData() and throws error
4. **User sees:** "Login failed" ❌
5. **Reality:** User has valid JWT tokens but they were cleared!

**Why it took 10+ hours:**
- Backend logs showed POST /api/auth/login succeeded
- curl tests confirmed tokens were valid
- But browser login still failed
- The issue was in frontend orchestration, not backend

### What Changed (After Commit 3675749)

```typescript
// ✅ NEW CODE - NON-BLOCKING PATTERN
onSuccess: async (tokenData) => {
  storeTokens(tokenData)  // Step 1: Store tokens ✅
  router.push("/dashboard")  // Step 2: Redirect immediately ✅

  // Step 3: Background fetch (non-blocking, can fail without affecting login)
  try {
    const user = await fetchApi<UserDetailResponse>(AUTH_API.ME)
    storeUser(user)
    queryClient.setQueryData(["auth", "me"], user)
  } catch (error) {
    // Don't fail login on secondary API call failure
    console.warn("Failed to fetch user profile (non-blocking):", error)
    queryClient.invalidateQueries({ queryKey: ["auth", "me"] })
  }
}
```

**Same Scenario with New Code:**
1. POST /api/auth/login → 200 OK ✅ (user receives valid tokens)
2. localStorage has tokens ✅
3. Browser redirects to /dashboard ✅
4. GET /api/auth/me → 500 Server Error ❌ (background, doesn't affect login)
5. **User sees:** Dashboard loads ✅
6. **Console shows:** Warning about profile fetch ⚠️
7. **User is:** Authenticated and can use the app ✅

---

## Fixing the isClient Bug (Commit 4350a03)

### Problem: Boolean vs Function

```typescript
// ❌ WRONG - Boolean constant
export const isClient = typeof window !== "undefined"

// Used in components as:
if (isClient()) {  // ❌ TypeError: isClient is not a function
  localStorage.getItem("selectedProviderId")
}
```

### Solution: Function Definition

```typescript
// ✅ CORRECT - Arrow function
export const isClient = () => typeof window !== "undefined"

// Used in components as:
if (isClient()) {  // ✅ Works correctly
  localStorage.getItem("selectedProviderId")
}
```

**Why This Matters:**
- Boolean constant evaluates ONCE at module load
- Function evaluates EVERY TIME it's called
- Important for SSR: Window object exists in browser, not in Node.js

---

## Error Handling Patterns

### Pattern 1: Non-Blocking with Timeout

```typescript
const timeoutPromise = new Promise((_, reject) =>
  setTimeout(() => reject(new Error("Timeout")), 3000)
)

try {
  const user = await Promise.race([
    fetchApi<UserDetailResponse>(AUTH_API.ME),
    timeoutPromise
  ])
  storeUser(user)
} catch (error) {
  // Timeout or fetch error - don't fail login
  console.warn("Profile fetch failed or timed out:", error)
}
```

### Pattern 2: Parallel Non-Blocking Calls

```typescript
try {
  const [userResult, preferencesResult] = await Promise.allSettled([
    fetchApi<UserDetailResponse>(AUTH_API.ME),
    fetchApi<UserPreferences>(API.PREFERENCES)
  ])

  // Both may succeed, partially succeed, or both fail
  // Login doesn't depend on any of them
  if (userResult.status === "fulfilled") {
    storeUser(userResult.value)
  }
  if (preferencesResult.status === "fulfilled") {
    storePreferences(preferencesResult.value)
  }
} catch (error) {
  console.warn("Background fetches failed:", error)
}
```

### Pattern 3: Queued Profile Fetch

If profile fetch fails, retry on next page load:

```typescript
const { data: user } = useQuery({
  queryKey: ["auth", "me"],
  queryFn: async () => {
    try {
      return await fetchApi<UserDetailResponse>(AUTH_API.ME)
    } catch (error) {
      // Fallback to localStorage if API fails
      return getCurrentUser()
    }
  },
  // Retry on stale data
  staleTime: 5 * 60 * 1000,  // 5 minutes
  enabled: !!getAuthToken()  // Only fetch if authenticated
})
```

---

## Testing the Auth Flow

### Test 1: Successful Login

```typescript
it("should login successfully", async () => {
  // Arrange
  mockLoginEndpoint(200, {
    access_token: "valid-token",
    refresh_token: "refresh-token"
  })
  mockProfileEndpoint(200, {
    id: "user-id",
    email: "admin@test.com"
  })

  // Act
  await loginUser("admin@test.com", "test1234")

  // Assert
  expect(localStorage.getItem("access_token")).toBe("valid-token")
  expect(window.location.pathname).toBe("/dashboard")
})
```

### Test 2: Profile Fetch Failure Doesn't Break Login

```typescript
it("should complete login even if profile fetch fails", async () => {
  // Arrange
  mockLoginEndpoint(200, {
    access_token: "valid-token",
    refresh_token: "refresh-token"
  })
  mockProfileEndpoint(500, { error: "Server error" })

  // Act
  await loginUser("admin@test.com", "test1234")

  // Assert
  expect(localStorage.getItem("access_token")).toBe("valid-token")
  expect(window.location.pathname).toBe("/dashboard")
  // Profile not stored, but login still succeeded
  expect(localStorage.getItem("user_profile")).toBeNull()
})
```

### Test 3: Invalid Credentials

```typescript
it("should fail login with invalid credentials", async () => {
  // Arrange
  mockLoginEndpoint(401, { error: "Invalid credentials" })

  // Act
  await loginUser("admin@test.com", "wrongpassword")

  // Assert
  expect(localStorage.getItem("access_token")).toBeNull()
  expect(window.location.pathname).toBe("/login")
})
```

---

## Debugging Checklist

### When curl works but browser login fails:
- ✅ Check browser DevTools Network tab
- ✅ Verify POST /api/auth/login returns 200 with tokens
- ✅ Check localStorage has `access_token` and `refresh_token`
- ✅ Check if GET /api/auth/me is blocking login (it shouldn't be!)
- ✅ Check browser console for errors

### When dashboard crashes:
- ✅ Check browser console error message
- ✅ Search for "isClient is not a function" error
- ✅ Verify isClient is defined as arrow function
- ✅ Check that components call it as `isClient()` not just `isClient`

### When profile doesn't load:
- ✅ Don't fail the login - this is expected
- ✅ Check console.warn() for background fetch errors
- ✅ Profile will retry on next page navigation
- ✅ Fallback to localStorage data if available

---

## Common Mistakes to Avoid

### ❌ Mistake 1: Blocking on Secondary API Calls

```typescript
// WRONG
try {
  const user = await fetchApi(AUTH_API.ME)
  router.push("/dashboard")
} catch (error) {
  clearAuthData()
  throw error
}
```

**Result:** One failed endpoint breaks entire login

### ❌ Mistake 2: Defining isClient as Constant

```typescript
// WRONG
export const isClient = typeof window !== "undefined"
```

**Result:** TypeError when components call `isClient()`

### ❌ Mistake 3: Not Handling Profile Fetch Errors

```typescript
// WRONG
const user = await fetchApi(AUTH_API.ME)
storeUser(user)  // May throw if fetch failed
router.push("/dashboard")
```

**Result:** If profile fetch fails, redirectcatch never executes

### ❌ Mistake 4: Storing Profile as Required

```typescript
// WRONG
if (!user.profile) {
  throw new Error("Profile required")
}
```

**Result:** Dashboard can't load if profile not available

---

## Implementation Checklist for New Developers

- [ ] Understand JWT principle: Valid token = authenticated
- [ ] Understand cascading failure: Don't block on secondary calls
- [ ] Review ADR-005: Non-blocking auth flow decision
- [ ] Review use-auth.ts: See non-blocking pattern in action
- [ ] Review KB-041: Cascading failure anti-pattern
- [ ] Review KB-042: Boolean vs function type safety
- [ ] Test: Login with valid credentials (should redirect)
- [ ] Test: Logout and login again (token should persist)
- [ ] Test: Check localStorage for tokens after login

---

## Related Issues & Lessons Learned

- **ISSUE-026:** Browser Login Cascading Failure (10+ hours) → KB-041
- **ISSUE-027:** Dashboard Runtime Error (15 min) → KB-042
- **Lesson 1:** Over-engineering kills resilience
- **Lesson 2:** Backend working doesn't mean frontend works
- **Lesson 3:** Curl working but browser failing = frontend issue
- **Lesson 4:** Blocking patterns create cascading failures
- **Lesson 5:** JWT principle: token = authenticated, period

---

## References

- ADR-005: Non-blocking Auth Flow Decision
- KB-041: Cascading Auth Failure Anti-Pattern
- KB-042: Boolean vs Function Type Safety
- ISSUE-026: Browser Login Cascading Failure
- ISSUE-027: Dashboard Runtime Error
- Commit 3675749: Nuclear fix (removed blocking call)
- Commit 4350a03: Fixed isClient function

---

**Last Updated:** 2025-11-10
**Status:** Complete & Production
**Maintenance:** Review if auth endpoints change
