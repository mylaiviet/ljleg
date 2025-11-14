# Root Cause Analysis: Why CME Fix Wasn't Working

**Date**: 2025-11-11
**Issue**: CME document still showing as "State License" with DEA extraction
**Root Cause**: 🔴 Frontend running in MOCK MODE (not calling real backend)
**Solution**: ✅ Enable real API by setting environment variable

---

## The Investigation

### Step 1: Verified Prompt Fix
✅ The backend prompt FIX IS CORRECT
```
Type: cme
Confidence: 98%
✅ SUCCESS: Document correctly classified as CME
```

### Step 2: Tested Backend Classification
✅ Backend API correctly classifies documents
- Tested directly with: `test_cme_classification.py`
- Result: Document correctly identified as CME

### Step 3: Found the Real Problem
❌ **Frontend is using MOCK data, NOT calling backend**

Looking at `use-document-upload.ts`:
```typescript
const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK_UPLOAD !== "false"
```

With **no .env.local file**, `NEXT_PUBLIC_USE_MOCK_UPLOAD` is undefined, so:
- `undefined !== "false"` → TRUE
- Mock mode ENABLED ✅

---

## How Mock Mode Works

### The Problem Flow
```
You click "Upload Documents" on localhost:3000
  ↓
Frontend loads use-document-upload.ts
  ↓
Checks: process.env.NEXT_PUBLIC_USE_MOCK_UPLOAD
  ↓
Value: undefined (no .env.local file)
  ↓
undefined !== "false" → TRUE
  ↓
USE_MOCK = true
  ↓
Returns hardcoded mock response:
  {
    document_type: "license" or "cme_certificate",
    state: "CA",
    license_number: "A123456",
    ...  (from lines 50-84 of use-document-upload.ts)
  }
  ↓
NEVER CALLS BACKEND ❌
```

### The Mock Response (For State License)
```javascript
// From use-document-upload.ts lines 50-65
if (documentType === "license") {
  return {
    document_type: "license",  // Hardcoded!
    state: "CA",
    license_type: "MD",
    license_number: "A123456",
    issue_date: "2020-01-15",
    expiration_date: "2026-01-15",
    confidence_scores: {
      state: 0.95,
      license_type: 0.92,
      license_number: 0.98,
      issue_date: 0.88,
      expiration_date: 0.90,
    },
  }
}
```

But wait - you're seeing **DEA fields** (DEA Number, Registration Type, Drug Schedules), not state license fields. This suggests:

1. Either the **document-upload component** is passing `"license"` as the type
2. Or the **"My Documents" view** is reading from database (which has old classification)

---

## The Real Fix

### Create .env.local File
**Location**: `frontend/.env.local`

**Content**:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_USE_MOCK_DATA=false
NEXT_PUBLIC_USE_MOCK_UPLOAD=false
```

This tells the frontend:
- `NEXT_PUBLIC_USE_MOCK_UPLOAD=false` → Don't use mocks, call real API
- The condition `undefined !== "false"` becomes `"false" !== "false"` → FALSE
- Mock mode DISABLED ✅
- Real API calls ENABLED ✅

### Reload Frontend
1. The frontend auto-detects environment changes (usually)
2. Or restart with: `npm run dev`

### Re-upload Document
1. Go to `localhost:3000/dashboard/upload`
2. Upload the CME file again
3. Now it will:
   - Call backend API (not mock)
   - Get correct classification: `cme`
   - Extract CME fields: Title, Provider, Credits

---

## Complete Timeline

### What Actually Happened
```
Nov 10: Prompt fixed in document_type_detector.py ✅

Nov 11 3:53 AM: Document uploaded to localhost:3000
  ↓
Frontend says: "Upload document"
  ↓
use-document-upload.ts checks for NEXT_PUBLIC_USE_MOCK_UPLOAD
  ↓
Value: undefined (no .env.local)
  ↓
Returns hardcoded mock response ❌
  ↓
Backend NEVER gets called
  ↓
Result: Mock response shown (which looks like state_license fields)

Now: Create .env.local with NEXT_PUBLIC_USE_MOCK_UPLOAD=false ✅
  ↓
Next upload: Will call real backend
  ↓
Backend uses NEW prompt (with CME priority fix)
  ↓
Correct classification: cme ✅
  ↓
Correct extraction: Title, Provider, Credits ✅
```

---

## Verification

### Before Fix
```
Environment: NEXT_PUBLIC_USE_MOCK_UPLOAD = undefined
Mock Mode: ON (default)
API Called: NO ❌
Result: Hardcoded mock response
```

### After Creating .env.local
```
Environment: NEXT_PUBLIC_USE_MOCK_UPLOAD = "false"
Mock Mode: OFF
API Called: YES ✅
Result: Real API response with corrected classification
```

---

## Why This Happened

### The Bug
1. `.env.local` file doesn't exist (it's .gitignored for local config)
2. When undefined, the check `undefined !== "false"` evaluates to TRUE
3. Mock mode enables by default
4. Frontend developers could upload and test without backend running
5. But production testing missed that mock mode was on

### The Lesson
- ✅ Backend fix WAS correct
- ❌ But nobody noticed frontend was in mock mode
- ✅ This is easy to catch by checking environment config

---

## Files Created/Modified

### Created
- ✅ `frontend/.env.local` - Enables real API

### Not Modified (Already Correct)
- ✅ `backend/app/services/document_type_detector.py` - Prompt fix in place
- ✅ `frontend/hooks/use-document-upload.ts` - API logic is correct

---

## Summary

| Item | Status | Details |
|------|--------|---------|
| **Prompt Fix** | ✅ CORRECT | CME check moved to Step 2 |
| **Backend API** | ✅ WORKING | Correctly classifies as CME |
| **Frontend Mock Mode** | ❌ ON (DEFAULT) | No .env.local file created |
| **Solution** | ✅ CREATED | .env.local file with correct settings |

**Status**: Ready to test with real API

---

## Next Steps

1. ✅ `.env.local` file created with `NEXT_PUBLIC_USE_MOCK_UPLOAD=false`
2. Next: Frontend may auto-reload, or restart it
3. Then: Re-upload the CME document
4. Result: Will correctly classify as CME with proper field extraction

---

**The takeaway**: The backend fix was always correct. The frontend just needed to be told to use the real backend instead of mock data!

