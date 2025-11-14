# Frontend-Backend Integration Testing Guide

**Date**: 2025-11-05
**Status**: Ready for Testing
**Estimated Time**: 15-30 minutes

---

## ✅ Current Status

### Backend: READY ✅
- Server: Running on http://localhost:8000
- Health: http://localhost:8000/health (check this first!)
- API Docs: http://localhost:8000/docs
- Database: Seeded with 15 users, 42 licenses, 126 CME activities
- Tests: 123/123 passing (100%)

### Frontend: READY ✅
- Components: All production-ready
- Pages: `/dashboard/licenses` and `/dashboard/cme-activities` complete
- Hooks: Working with feature flags
- **Action Needed**: Switch from mock data to real API

---

## Step 1: Enable Real API (1 minute)

**File**: `frontend/.env.local`

**Change this**:
```env
NEXT_PUBLIC_USE_MOCK_DATA=true
```

**To this**:
```env
NEXT_PUBLIC_USE_MOCK_DATA=false
NEXT_PUBLIC_API_URL=http://localhost:8000
```

**Why**: This tells the frontend to call the real backend API instead of using mock data.

---

## Step 2: Start Frontend Server (2 minutes)

```bash
cd frontend
npm run dev
```

**Verify**: Open http://localhost:3000

**Expected**: Should see login page

---

## Step 3: Login with Seeded User (1 minute)

**URL**: http://localhost:3000/login

**Credentials**:
- Email: `lauren.chen@example.com`
- Password: `TestPass123!`

**Expected**: Successful login, redirect to dashboard

**If it fails**:
- Check browser console for errors
- Check backend logs for 401/500 errors
- Verify backend is running (`curl http://localhost:8000/health`)

---

## Step 4: Test License Management (5 minutes)

### 4.1 View Licenses
**URL**: http://localhost:3000/dashboard/licenses

**Expected**:
- See 2-5 existing licenses for Lauren Chen
- Stats cards showing totals (active, expiring, expired)
- Filter dropdowns (state, status)
- Table with license details

**What to Check**:
- ✅ Data loads from backend (not mock data)
- ✅ License numbers, states, expiration dates display correctly
- ✅ Status badges show correct colors (active=green, expired=red)
- ✅ Filtering works (try filtering by state/status)

### 4.2 Create License
**Action**: Click "Add License" button

**Fill Form**:
- State: `TX` (Texas)
- License Number: `TX123456`
- License Type: `MD` (Medical Doctor)
- Issue Date: `2024-01-01`
- Expiration Date: `2026-01-01`
- Status: `active`
- Renewal Cycle: `24` months
- Specialty: `Internal Medicine` (optional)

**Expected**:
- Toast notification: "License created successfully"
- New license appears in table
- Stats cards update
- Dialog closes automatically

**If it fails**:
- Check browser console for error details
- Check backend logs for validation errors
- Verify all required fields filled

### 4.3 Edit License
**Action**: Click "Edit" button on any license

**Change**:
- Update expiration date to 1 year later
- Change specialty

**Expected**:
- Toast notification: "License updated successfully"
- Changes reflect in table immediately
- Dialog closes

### 4.4 Delete License
**Action**: Click "Delete" button on the license you just created

**Expected**:
- Confirmation dialog appears
- Click "Delete"
- Toast notification: "License deleted successfully"
- License removed from table
- Stats cards update

---

## Step 5: Test CME Activity Tracking (5 minutes)

### 5.1 View CME Activities
**URL**: http://localhost:3000/dashboard/cme-activities

**Expected**:
- See 8-10 existing CME activities for Lauren Chen
- Summary card showing total credits
- Table with activity details
- Filter dropdowns (state, category, date range)

**What to Check**:
- ✅ Data loads from backend
- ✅ Credits display correctly (decimal format: 5.0, 10.5, etc.)
- ✅ Completion dates in correct format
- ✅ Total credits calculation accurate
- ✅ Category badges show

### 5.2 Create CME Activity
**Action**: Click "Log CME Activity" button

**Fill Form**:
- Title: `Pain Management and Opioid Prescribing`
- Provider: `American Medical Association`
- Activity Type: `Online Course`
- Category: `Clinical`
- Credits: `5.0`
- Completion Date: `2025-01-15`
- State: `TX` (optional)
- Certificate URL: `https://example.com/cert.pdf` (optional)
- Notes: `Excellent course on responsible opioid use` (optional)

**Expected**:
- Toast notification: "CME activity logged successfully"
- New activity appears in table
- Total credits increase by 5.0
- Dialog closes

### 5.3 Edit CME Activity
**Action**: Click "Edit" button on any activity

**Change**:
- Update credits (e.g., 5.0 → 6.0)
- Add notes

**Expected**:
- Toast notification: "CME activity updated successfully"
- Changes reflect immediately
- Total credits recalculate

### 5.4 Delete CME Activity
**Action**: Click "Delete" button on the activity you created

**Expected**:
- Confirmation dialog
- Click "Delete"
- Toast notification: "CME activity deleted successfully"
- Activity removed
- Total credits decrease

---

## Step 6: Verify Data Persistence (2 minutes)

**Action**: Refresh browser (F5)

**Expected**:
- User still logged in (token persists)
- All data from backend loads again
- Your changes from steps 4 & 5 are still there (persisted in database)

**If you get logged out**:
- Normal behavior (tokens may expire)
- Login again with same credentials
- Data should still be there

---

## Step 7: Test Logout (1 minute)

**Action**: Click logout button (if exists) or navigate to `/logout`

**Expected**:
- Redirect to login page
- Cannot access `/dashboard` without logging in again

---

## ✅ Success Criteria

You've successfully completed integration testing if:

1. ✅ Login works with seeded credentials
2. ✅ Licenses page loads data from backend (not mocks)
3. ✅ Can create, edit, delete licenses
4. ✅ CME activities page loads data from backend
5. ✅ Can create, edit, delete CME activities
6. ✅ Data persists after refresh
7. ✅ No console errors (or only warnings)
8. ✅ Toast notifications work for all actions

---

## 🚨 Common Issues & Fixes

### Issue 1: CORS Error
**Symptom**: Browser console shows:
```
Access to fetch at 'http://localhost:8000/api/...' from origin 'http://localhost:3000'
has been blocked by CORS policy
```

**Fix**: Update `backend/app/core/config.py`:
```python
CORS_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
```

Restart backend server.

---

### Issue 2: 401 Unauthorized
**Symptom**: All API calls return 401 errors

**Possible Causes**:
1. Token not sent in request headers
2. Token expired (re-login)
3. Backend JWT secret changed

**Fix**:
- Logout and login again
- Check browser DevTools → Network tab → Request Headers
- Should see: `Authorization: Bearer eyJ...`

---

### Issue 3: 500 Internal Server Error
**Symptom**: API calls return 500 errors

**Fix**:
- Check backend terminal for Python stack trace
- Common causes:
  - Database connection issue
  - Missing required fields
  - Data validation failed
- Fix the specific error shown in backend logs

---

### Issue 4: Data Not Loading
**Symptom**: Empty tables, no data showing

**Possible Causes**:
1. Still using mock data (`.env.local` not updated)
2. Backend not running
3. Wrong API URL

**Fix**:
1. Verify `.env.local` has `NEXT_PUBLIC_USE_MOCK_DATA=false`
2. Check `curl http://localhost:8000/health`
3. Restart frontend: `Ctrl+C` then `npm run dev`

---

### Issue 5: TypeScript Errors
**Symptom**: Build fails with type errors

**Fix**: Should not happen (components already typed correctly)
- If it does, check console for specific error
- Field name mismatch? (shouldn't be - already verified)

---

## 📋 After Testing Checklist

Once testing is complete:

- [ ] Document any issues found in `.orchestration/ISSUES_LOG.md`
- [ ] Update `.orchestration/TASKS.md` (mark LICENSE-002, CME-002 complete)
- [ ] Update `.orchestration/CHANGES_LOG.md` (note integration testing complete)
- [ ] Consider archiving `HANDOFF_TO_CURSOR.md` (now outdated)
- [ ] Move to Week 2 work (compliance dashboard, calendar)

---

## 🎯 What to Do If Issues Found

### Minor Issues (UI glitches, styling)
- Note them in ISSUES_LOG.md
- Mark as "low priority"
- Can fix later

### Major Issues (data corruption, crashes)
- Document in ISSUES_LOG.md with full details
- Report to Claude Code for investigation
- May need backend fixes

### API Contract Mismatches
- Should NOT happen (already verified aligned)
- If found, document exact mismatch
- Check API-CONTRACT.md vs. actual response

---

## 📊 Expected Results

If everything works correctly:

**Licenses**:
- Lauren Chen should have ~2-5 licenses pre-seeded
- You'll add 1 license → 3-6 total
- You'll delete that license → back to 2-5

**CME Activities**:
- Lauren Chen should have ~8-10 activities pre-seeded
- Total credits: ~50-80 hours
- You'll add 1 activity (5.0 credits) → total increases
- You'll delete that activity → total decreases

**Performance**:
- Pages load in <2 seconds
- API calls complete in <500ms
- No lag or freezing

---

## 🚀 Next Steps After Testing

### If All Tests Pass ✅:
1. Mark Week 1 MVP as 100% complete
2. Update phase plan (Week 1 → Week 2)
3. Begin Week 2: Compliance Dashboard & Calendar
4. Schedule Week 3: AI Upload & Document Extraction (in ~2 weeks)

### If Issues Found ❌:
1. Document issues in ISSUES_LOG.md
2. Prioritize: critical → high → medium → low
3. Fix critical/high issues before Week 2
4. Schedule medium/low for future sprints

---

**Good luck with testing! The code quality is excellent thanks to Cursor AI's work. You should see a smooth integration.** 🎉
