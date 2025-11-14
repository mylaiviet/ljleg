# Troubleshooting: API Errors After Enabling Real API

**Status**: Frontend now calling real API, but hitting authentication errors
**Errors Seen**: 401 Unauthorized, 400 Bad Request
**Root Cause**: Frontend needs reload to pick up `.env.local` changes

---

## What's Happening

### The Errors You See
```
❌ Failed to load resource: the server responded with a status of 401 (Unauthorized)
   - /api/compliance/status
   - /api/compliance/reports/summary

❌ Failed to load resource: the server responded with a status of 400 (Bad Request)
   - /api/upload/parse-document-auto

❌ Processing Failed [object Object]
   - Error object not properly stringified
```

### Why This Is Good

✅ **The frontend IS NOW calling the backend** (before it was mocked)
✅ **The API endpoints are responding** (we're getting 401 and 400, not connection errors)
❌ **But authentication isn't working** (need to fix this)

---

## The Solution

### Step 1: Restart the Frontend (REQUIRED)

The `.env.local` file was just created, and Next.js needs to reload it.

**Option A**: If frontend is running in terminal
```bash
# Press Ctrl+C to stop
Ctrl+C

# Then restart
npm run dev
```

**Option B**: If frontend is running in background
```bash
# Kill the process
pkill -f "node.*next"

# Restart
npm run dev
```

### Step 2: Wait for Rebuild
The frontend will rebuild and show:
```
✓ Ready in 3.2s
```

### Step 3: Test Authentication
1. Clear browser cookies (Chrome DevTools → Application → Cookies → Delete all)
2. Go to `localhost:3000`
3. Login if prompted
4. Go to `/dashboard/upload`
5. Try uploading a document

---

## Expected Behavior After Restart

### Before (Mock Mode)
```
Upload → Returns hardcoded fake data
No API calls to backend
Works but shows wrong information
```

### After (Real API)
```
Upload → Calls backend API
Backend classifies document
Backend extracts fields
Shows real results (with our CME prompt fix!)
```

---

## If You Still Get Errors

### Error: 401 Unauthorized
**Cause**: Session token not being sent or expired
**Solutions**:
1. Clear browser cookies and login again
2. Check if auth token is in localStorage
3. Verify `get_current_user_id` dependency is working

### Error: 400 Bad Request
**Cause**: Invalid request format or missing required fields
**Check**:
- File size (< 10MB)
- File type (PDF, JPG, PNG)
- Content-Type header

### Error: [object Object]
**Cause**: Error response is an object, not being stringified properly
**Not Critical**: This is a UI issue, the upload still fails but for a different reason (auth or validation)

---

## Verification Checklist

After restarting frontend:

- [ ] Frontend rebuilt successfully (`✓ Ready in Xs`)
- [ ] No console errors on page load
- [ ] Can navigate to `/dashboard/upload`
- [ ] Upload button is visible and clickable
- [ ] When uploading:
  - [ ] See loading spinner (not instant mock response)
  - [ ] Backend is called (you can see in backend terminal)
  - [ ] Either get success or a real error (not [object Object])

---

## Quick Restart Command

```bash
cd frontend
npm run dev
```

That's it! The frontend will reload with the new `.env.local` settings.

---

## Why This Matters

Before `.env.local`:
```
NEXT_PUBLIC_USE_MOCK_UPLOAD = undefined
→ Defaults to TRUE
→ Uses fake data
→ Backend fix never applies
```

After `.env.local` + Frontend Restart:
```
NEXT_PUBLIC_USE_MOCK_UPLOAD = "false"
→ Calls real backend
→ Backend uses updated prompt (with CME fix)
→ CME documents correctly classified ✅
```

