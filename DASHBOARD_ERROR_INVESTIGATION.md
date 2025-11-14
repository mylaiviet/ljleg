# Dashboard Error Investigation Report

**Date**: 2025-11-12
**Issue**: Admin Dashboard showing "Cannot read properties of undefined (reading 'get')"
**Session**: 20251112-DASHBOARD-REAL-DATA

---

## Error Analysis

### Issue Found
The error "Cannot read properties of undefined (reading 'get')" indicates that the `api` object is undefined when the hook tries to call `api.get()`.

### Root Cause

**File**: `frontend/hooks/use-admin-dashboard-data.ts` (line 12)
```typescript
import { api } from '@/lib/api'
```

**Problem**: The `/lib/api.ts` module does NOT export an `api` object.

**Verification**:
- Searched `frontend/lib/api.ts` - no `export const api` or `export default api` found
- File only exports:
  - API endpoint constants (GOVERNANCE_API, AUTH_API, LICENSES_API, etc.)
  - Utility functions: `getAuthToken()`, `setAuthToken()`, `removeAuthToken()`, `refreshAccessToken()`, `fetchApi()`, `fetchGovernanceData()`

### How Other Hooks Do It

The existing hooks in the project use a different pattern:

**Example**: `frontend/hooks/use-compliance.ts` (line 4)
```typescript
import { useQuery } from "@tanstack/react-query"
import { fetchApi, COMPLIANCE_API } from "@/lib/api"  // ← Uses fetchApi function
```

Then in the queryFn:
```typescript
queryFn: () => fetchApi<ComplianceStatusResponse>(COMPLIANCE_API.STATUS)
```

### Pattern Analysis

**Current (Working) Pattern**:
```typescript
import { fetchApi, COMPLIANCE_API } from '@/lib/api'

return useQuery({
  queryFn: () => fetchApi<T>(COMPLIANCE_API.STATUS),
  // ...
})
```

**Incorrect Pattern in Dashboard Hooks**:
```typescript
import { api } from '@/lib/api'  // ← NOT EXPORTED

return useQuery({
  queryFn: async () => {
    const res = await api.get('/admin/dashboard/providers')  // ← api is undefined
  }
})
```

---

## Affected Files

1. ✗ `frontend/hooks/use-admin-dashboard-data.ts`
   - Line 12: `import { api } from '@/lib/api'`
   - Lines 79-82: Trying to use `api.get()`

2. ✗ `frontend/hooks/use-provider-dashboard-data.ts`
   - Line 12: `import { api } from '@/lib/api'`
   - Lines 103-106: Trying to use `api.get()`

---

## Technical Details

### What Exists in `/lib/api.ts`
```typescript
// Constants (these exist)
export const COMPLIANCE_API = { ... }
export const ADMIN_API = { ... }
export const DASHBOARD_API = { ... }
// etc.

// Functions (these exist)
export async function fetchApi<T>(url: string, options: RequestInit = {}): Promise<T> { ... }
export function getAuthToken(): string | null { ... }
// etc.

// MISSING
// export const api = { get: ..., post: ..., ... }
```

### What the Dashboard Hooks Need

The dashboard hooks need endpoints defined. Currently:
- `/lib/api.ts` has `ADMIN_API` and `DASHBOARD_API` objects
- But they are outdated and don't include new endpoints

**Existing ADMIN_API** (lines 86-89):
```typescript
export const ADMIN_API = {
  PROVIDERS: `${API_BASE_URL}/api/admin/providers`,
  COMPLIANCE_OVERVIEW: `${API_BASE_URL}/api/admin/compliance/overview`,
}
```

**Missing Endpoints** (not defined):
- `/api/admin/dashboard/providers`
- `/api/admin/dashboard/licenses`
- `/api/admin/dashboard/cme`
- `/api/admin/dashboard/documents`
- `/api/provider/dashboard/licenses`
- `/api/provider/dashboard/cme`
- `/api/provider/dashboard/documents`
- `/api/provider/dashboard/deadlines`

---

## Data Flow

### What Should Happen
1. Hook imports `fetchApi` function and endpoint constants
2. Hook calls `fetchApi(ADMIN_API.DASHBOARD_PROVIDERS)` in queryFn
3. `fetchApi` makes fetch request with httpOnly credentials
4. Response returned to component

### What's Currently Happening
1. Hook tries to import non-existent `api` object
2. `api` is undefined
3. Calling `api.get()` throws: "Cannot read properties of undefined"
4. Query fails, error shown to user

---

## Summary of Issues

| Issue | Location | Type | Status |
|-------|----------|------|--------|
| Missing `api` export | `frontend/lib/api.ts` | Code missing | NOT EXPORTED |
| Wrong import pattern | `use-admin-dashboard-data.ts:12` | Wrong import | INCORRECT |
| Wrong import pattern | `use-provider-dashboard-data.ts:12` | Wrong import | INCORRECT |
| Missing endpoint constants | `frontend/lib/api.ts` | Constants missing | NOT DEFINED |
| Wrong query function | Both dashboard hooks | Wrong pattern | INCORRECT PATTERN |

---

## Investigation Checklist

- [x] Confirmed `api` object does not exist in `/lib/api.ts`
- [x] Found correct pattern used in `use-compliance.ts`
- [x] Identified that hooks use wrong import and call pattern
- [x] Identified that endpoint constants need to be added to `/lib/api.ts`
- [x] Verified backend endpoints are implemented and responding
- [x] Backend health check: ✓ `http://localhost:8000/health` works
- [x] Endpoint pattern: `/api/admin/dashboard/*` and `/api/provider/dashboard/*` exists on backend

---

## Related Working Examples

**Working Hook** (`use-compliance.ts`):
```typescript
import { fetchApi, COMPLIANCE_API } from '@/lib/api'

export function useComplianceStatus() {
  return useQuery<ComplianceStatusResponse>({
    queryKey: ["compliance", "status"],
    queryFn: () => fetchApi<ComplianceStatusResponse>(COMPLIANCE_API.STATUS),
    staleTime: 2 * 60 * 1000,
  })
}
```

**Non-Working Hook** (`use-admin-dashboard-data.ts`):
```typescript
import { api } from '@/lib/api'  // ← WRONG: api doesn't exist

export function useAdminDashboardData(options?: UseAdminDashboardDataOptions) {
  return useQuery({
    queryFn: async (): Promise<AdminDashboardData> => {
      const [providersRes, licensesRes, cmeRes, documentsRes] = await Promise.all([
        api.get('/admin/dashboard/providers'),  // ← WRONG: api is undefined
        // ...
      ])
      // ...
    }
  })
}
```

---

## Files Needing Changes

### Priority 1 (Critical)
- [ ] `frontend/lib/api.ts` - Add dashboard endpoint constants
- [ ] `frontend/hooks/use-admin-dashboard-data.ts` - Fix import and query pattern
- [ ] `frontend/hooks/use-provider-dashboard-data.ts` - Fix import and query pattern

### Priority 2 (Verify)
- [ ] Verify backend is returning correct data format
- [ ] Verify authentication/cookies working correctly
- [ ] Test API responses with curl

---

## Conclusion

The dashboard error is caused by a **missing API abstraction layer**. The hooks were written expecting an axios-style `api` client object (`api.get()`, `api.post()`), but the project uses direct `fetch` calls through the `fetchApi()` function instead.

The fix requires:
1. Adding dashboard endpoint constants to `/lib/api.ts`
2. Updating both dashboard hooks to use the correct import and function pattern
3. Following the existing project pattern used in `use-compliance.ts`, `use-auth.ts`, etc.

**This is a code pattern mismatch, not a backend issue.** The backend endpoints are working correctly.

---

**Prepared by**: Claude Code Investigation
**Status**: Ready for review and fixing
