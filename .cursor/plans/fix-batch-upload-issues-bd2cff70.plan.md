<!-- bd2cff70-97ac-47c9-936c-b993a7e7348b b4fcb6c8-d5f5-406f-9494-270d7fbf5deb -->
# Plan: Fix Batch Document Upload Issues

## Issues Identified

### 1. Hydration Errors (HIGH PRIORITY)

**Problem**: Multiple "Hydration failed" errors in console

**Root Cause**: Server/client HTML mismatch during Next.js hydration

**Location**: Likely in `frontend/app/dashboard/documents/upload/page.tsx` or `frontend/hooks/use-batch-document-upload.ts`

**Similar Pattern Found**: Previously fixed in `compliance-timeline.tsx` by deferring date calculations to client-side using `useState` + `useEffect`

### 2. Backend API 404 Error (EXPECTED - Needs Better UX)

**Problem**: `404 Not Found` for `/api/upload/parse-document-auto`

**Status**: Endpoint doesn't exist yet (documented in `docs/backend-api-requirements-batch-upload.md`)

**Impact**: Documents fail to process, user sees "Not Found X" status

**Current Behavior**: Mock mode should work, but real API calls fail silently

### 3. Error Handling & User Feedback

**Problem**: Limited error messages when backend is unavailable

**Impact**: Users don't know why documents are failing

---

## Fixes Required

### Fix 1: Resolve Hydration Errors

**File**: `frontend/hooks/use-batch-document-upload.ts`

**Issue**: FileReader operations might cause hydration mismatches if file previews are created during SSR

**Solution**:

- Ensure FileReader operations only happen on client-side
- Add `useEffect` guard for client-side only operations
- Add `useState` for `isMounted` check if needed

**Changes**:

```typescript
// In processDocuments function, ensure FileReader only runs client-side
const documentsWithPreviews = await Promise.all(
  initialDocuments.map(async (doc) => {
    if (typeof window === 'undefined') return doc // Skip on server
    if (doc.file.type.startsWith("image/")) {
      // FileReader code...
    }
    return doc
  })
)
```

**File**: `frontend/app/dashboard/documents/upload/page.tsx`

**Issue**: Component might render differently on server vs client

**Solution**:

- Add `useEffect` + `useState` for `isMounted` check
- Defer any client-only rendering until after mount
- Follow pattern from `dashboard-layout.tsx` (lines 83-89)

**Changes**:

```typescript
const [isMounted, setIsMounted] = useState(false)

useEffect(() => {
  setIsMounted(true)
}, [])

// Use isMounted check for any client-only rendering
```

### Fix 2: Improve Error Handling for Missing Backend

**File**: `frontend/hooks/use-batch-document-upload.ts`

**Issue**: When backend endpoint doesn't exist, error handling is minimal

**Solution**:

- Check for 404 errors specifically
- Provide clear error message about backend endpoint
- Fall back to mock mode with user notification
- Add better error messages in document status

**Changes**:

```typescript
if (!response.ok) {
  const error = await response.json().catch(() => ({
    detail: response.statusText,
  }))
  
  // Special handling for 404 (endpoint not implemented)
  if (response.status === 404) {
    throw new Error(
      "Backend endpoint not available. Please contact administrator or use mock mode."
    )
  }
  
  throw new Error(error.detail || error.message || "Failed to parse document")
}
```

**File**: `frontend/app/dashboard/documents/upload/page.tsx`

**Issue**: Error messages not user-friendly

**Solution**:

- Show informative error messages in document list
- Add warning banner when backend is unavailable
- Provide helpful guidance

**Changes**:

- Enhance error display in document status (line 341)
- Add info banner about backend status

### Fix 3: Add 'use client' Directive Verification

**File**: `frontend/hooks/use-batch-document-upload.ts`

**Issue**: Hook uses React hooks but may be missing 'use client' directive

**Check**: Verify file has `"use client"` at top (required for hooks in Next.js App Router)

**Status**: File appears to be `.ts` not `.tsx`, so 'use client' may not be needed, but verify it's imported in client components only

### Fix 4: Improve Mock Mode User Experience

**File**: `frontend/hooks/use-batch-document-upload.ts`

**Issue**: Mock mode works but user doesn't know they're in mock mode

**Solution**:

- Add console warning when in mock mode
- Consider UI indicator (optional, low priority)

**Changes**:

```typescript
if (USE_MOCK) {
  console.warn('[Batch Upload] Using mock data - backend endpoint not available')
  // ... rest of mock code
}
```

---

## Files to Modify

1. `frontend/hooks/use-batch-document-upload.ts`

   - Fix FileReader client-side guard
   - Improve 404 error handling
   - Add mock mode warning

2. `frontend/app/dashboard/documents/upload/page.tsx`

   - Add `isMounted` check for hydration safety
   - Improve error display in UI
   - Add user-friendly error messages

3. Verify `frontend/hooks/use-batch-document-upload.ts` is only used in client components

---

## Testing Checklist

- [ ] No hydration errors in console
- [ ] Documents upload successfully in mock mode
- [ ] Clear error messages when backend unavailable
- [ ] File previews work correctly
- [ ] No server/client mismatches
- [ ] Page renders correctly on refresh

---

## Related Documentation

- Hydration fix pattern: `docs/sessions/2025-11-05-timeline-view-implementation.md` (lines 61-91)
- Backend requirements: `docs/backend-api-requirements-batch-upload.md`
- Knowledge base: `.orchestration/KNOWLEDGE_BASE.md` (hydration patterns)

---

## Priority

1. **HIGH**: Fix hydration errors (breaks functionality)
2. **MEDIUM**: Improve error handling (better UX)
3. **LOW**: Mock mode indicators (nice to have)