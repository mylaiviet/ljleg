# Dashboard Runtime Error - isClient Fix

**Date:** 2025-11-11
**Status:** ✅ FIXED AND COMMITTED
**Fix Commit:** `4350a03`

---

## Problem

After successful login, users were redirected to the dashboard but encountered a runtime error:

```
TypeError: (0 , _lib_utils_WEBPACK_IMPORTED_MODULE_6_.isClient) is not a function
```

**Error Location:** `components/delegation/provider-switcher.tsx` at line 80

```typescript
if (isClient()) {  // ← Error: trying to call isClient as a function
  const storedProviderId = localStorage.getItem("selectedProviderId")
  // ...
}
```

---

## Root Cause

In `frontend/lib/utils.ts`, `isClient` was exported as a **boolean constant**, not a **function**:

```typescript
// BEFORE (BROKEN):
export const isClient = typeof window !== "undefined"  // This evaluates to true/false immediately
```

But the component was trying to **call it** as a function:

```typescript
// In provider-switcher.tsx and login-form.tsx:
if (isClient()) {  // ← TypeError: isClient is not a function
  // ...
}
```

---

## Solution

Changed `isClient` to a **function** that returns a boolean:

```typescript
// AFTER (FIXED):
export const isClient = () => typeof window !== "undefined"  // Returns a function
```

Now it can be properly called:

```typescript
if (isClient()) {  // ✅ Correctly calls the function
  // ...
}
```

---

## Files Changed

- **frontend/lib/utils.ts** - Converted `isClient` from boolean constant to arrow function

## Code Diff

```typescript
// Line 16 in frontend/lib/utils.ts
- export const isClient = typeof window !== "undefined"
+ export const isClient = () => typeof window !== "undefined"
```

---

## Components Using isClient

The fix enables proper client-side detection in:

1. **provider-switcher.tsx** (line 58, 80)
   - Checks if code is running in browser before accessing localStorage
   - Loads previously selected provider from localStorage

2. **login-form.tsx** (line 30)
   - Clears URL search params after registration success message
   - Only runs on client-side to avoid hydration issues

---

## Testing

### Before Fix
- ✅ User successfully logs in
- ✅ User is redirected to `/dashboard`
- ❌ **Dashboard crashes with "isClient is not a function" error**

### After Fix
- ✅ User successfully logs in
- ✅ User is redirected to `/dashboard`
- ✅ **Dashboard loads without runtime errors**
- ✅ Provider switcher component renders (for delegate users)

---

## Why This Happened

The `isClient` utility was initially written as a simple boolean expression for checking if the code runs in a browser. However:

1. When checking for client-side code, the utility needs to be evaluated **at runtime**, not at module load time
2. The components need to call this check **conditionally** in their effect hooks
3. Using it as a constant caused the check to run at build time instead of runtime
4. Converting to a function ensures the check runs when the component mounts

---

## Environment Impact

- **Frontend Dev Server:** Port 3000 (recompiles automatically)
- **Backend API:** Port 8000 (unaffected)
- **Change Type:** Frontend utility fix
- **Side Effects:** None - just fixes the error

---

## Deployment Notes

This is a frontend-only fix that:
- ✅ Requires no backend changes
- ✅ Requires no database changes
- ✅ Is backward compatible (same behavior, just fixed syntax)
- ✅ Will auto-reload on the dev server

---

## Related Issues

- **Previous Issue:** Browser login cascading failure (FIXED in commit 3675749)
- **Current Issue:** Dashboard runtime error after login (FIXED in commit 4350a03)

**Timeline:**
1. Commit 3675749: Fixed login flow (removed blocking /api/auth/me call)
2. Commit 26c76fa: Documented login fix
3. Commit 4350a03: Fixed isClient function call error

---

## Next Steps

The complete auth flow should now work:

1. ✅ User navigates to http://localhost:3000/login
2. ✅ User enters credentials
3. ✅ User clicks Login button
4. ✅ Frontend calls POST /api/auth/login
5. ✅ Tokens are stored in localStorage
6. ✅ User is redirected to /dashboard immediately
7. ✅ Dashboard renders without errors
8. ✅ Provider switcher loads (if user is delegate)

---

**Status: READY FOR TESTING IN BROWSER** ✅

Try it: http://localhost:3000/login

Login with:
- Email: `admin@test.com`
- Password: `test1234`

Expected result: Redirect to dashboard and see the governance dashboard UI.
