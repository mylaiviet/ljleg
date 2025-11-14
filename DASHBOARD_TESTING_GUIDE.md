# Dashboard Real Data Testing Guide

## Quick Start - Local Testing

### Prerequisites
1. Backend running at `http://localhost:8000`
2. Frontend running at `http://localhost:3000`
3. PostgreSQL database with real data
4. Authenticated user (admin or provider)

### Step 1: Start Backend

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Start server
python -m uvicorn app.main:app --reload --port 8000
```

Expected output:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Step 2: Verify Backend Endpoints

Open in browser or curl:

```bash
# Check health
curl http://localhost:8000/health

# View API docs (requires auth for dashboard endpoints)
curl http://localhost:8000/api/docs
```

### Step 3: Start Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Expected output:
```
▲ Next.js 14.0.0
- Local: http://localhost:3000
```

### Step 4: Login

1. Navigate to `http://localhost:3000/login`
2. Login with test credentials:
   - **Admin User**: email: `admin@test.com`, password: `TempPass123!`
   - **Provider User**: email: `provider@test.com`, password: `TempPass123!`

### Step 5: Access Dashboards

**For Admin Users**:
- Navigate to `/dashboard/admin`
- You should see:
  - Portfolio summary cards (5 cards)
  - Top states by license count
  - CME compliance breakdown
  - Provider table with all users

**For Provider Users**:
- Navigate to `/dashboard/provider`
- You should see:
  - Overview cards (4 cards)
  - Collapsible sections for:
    - Licenses
    - CME Progress by State
    - Documents
    - Upcoming Deadlines

---

## API Endpoint Testing

### Admin Dashboard Endpoints

#### 1. Get All Providers with Metrics
```bash
curl -X GET http://localhost:8000/api/admin/dashboard/providers \
  -H "Cookie: access_token=YOUR_JWT_TOKEN"
```

Expected Response:
```json
[
  {
    "id": "uuid",
    "name": "John Smith",
    "email": "john@example.com",
    "specialty": "Cardiology",
    "complianceScore": 85,
    "activeLicenses": 3,
    "totalCMECredits": 150,
    "statesLicensed": ["CA", "TX", "NY"],
    "licensesByStatus": {
      "active": 3,
      "expiringSoon": 0,
      "expired": 0
    },
    "cmeDeficitCount": 0,
    "lastLogin": "2025-11-12T10:30:00Z"
  }
]
```

#### 2. Get Licenses Aggregated by State
```bash
curl -X GET http://localhost:8000/api/admin/dashboard/licenses \
  -H "Cookie: access_token=YOUR_JWT_TOKEN"
```

Expected Response:
```json
[
  {
    "state": "CA",
    "total": 25,
    "active": 23,
    "expiringSoon": 2,
    "expired": 0
  },
  {
    "state": "TX",
    "total": 18,
    "active": 17,
    "expiringSoon": 1,
    "expired": 0
  }
]
```

#### 3. Get CME by State
```bash
curl -X GET http://localhost:8000/api/admin/dashboard/cme \
  -H "Cookie: access_token=YOUR_JWT_TOKEN"
```

Expected Response:
```json
[
  {
    "state": "CA",
    "required": 40,
    "earned": 3500,
    "percentage": 100
  },
  {
    "state": "TX",
    "required": 40,
    "earned": 2800,
    "percentage": 92
  }
]
```

#### 4. Get All Documents
```bash
curl -X GET http://localhost:8000/api/admin/dashboard/documents \
  -H "Cookie: access_token=YOUR_JWT_TOKEN"
```

Expected Response:
```json
[
  {
    "id": "uuid",
    "documentType": "Medical License",
    "documentStatus": "approved",
    "originalFilename": "california-md-license.pdf",
    "uploadedAt": "2025-11-10T14:30:00Z",
    "parsedAt": "2025-11-10T14:35:00Z",
    "confidenceScore": 0.98
  }
]
```

### Provider Dashboard Endpoints

#### 1. Get Current User's Licenses
```bash
curl -X GET http://localhost:8000/api/provider/dashboard/licenses \
  -H "Cookie: access_token=YOUR_JWT_TOKEN"
```

Expected Response:
```json
[
  {
    "id": "uuid",
    "state": "CA",
    "licenseNumber": "A12345",
    "licenseType": "MD",
    "issueDate": "2021-01-15",
    "expirationDate": "2026-01-15",
    "status": "active",
    "renewalCycleMonths": 24,
    "daysUntilExpiration": 425,
    "urgencyLevel": "good"
  }
]
```

#### 2. Get CME Activities and Requirements
```bash
curl -X GET http://localhost:8000/api/provider/dashboard/cme \
  -H "Cookie: access_token=YOUR_JWT_TOKEN"
```

Expected Response:
```json
{
  "activities": [
    {
      "id": "uuid",
      "title": "Advanced Cardiac Surgery",
      "provider": "American Board of Surgery",
      "activityType": "conference",
      "category": "medical",
      "credits": 20,
      "completionDate": "2025-11-01",
      "state": "CA",
      "complianceStatus": "valid"
    }
  ],
  "stateRequirements": {
    "CA": { "required": 40, "state": "CA" },
    "TX": { "required": 40, "state": "TX" }
  }
}
```

#### 3. Get Documents
```bash
curl -X GET http://localhost:8000/api/provider/dashboard/documents \
  -H "Cookie: access_token=YOUR_JWT_TOKEN"
```

Expected Response:
```json
[
  {
    "id": "uuid",
    "documentType": "Medical License",
    "documentStatus": "approved",
    "originalFilename": "ca-md-license.pdf",
    "uploadedAt": "2025-11-10T14:30:00Z",
    "parsedAt": "2025-11-10T14:35:00Z",
    "confidenceScore": 0.98
  }
]
```

#### 4. Get Upcoming Deadlines
```bash
curl -X GET http://localhost:8000/api/provider/dashboard/deadlines \
  -H "Cookie: access_token=YOUR_JWT_TOKEN"
```

Expected Response:
```json
[
  {
    "id": "uuid",
    "title": "CA MD License Renewal",
    "type": "license_expiration",
    "dueDate": "2026-01-15",
    "daysUntilDue": 425,
    "state": "CA",
    "urgencyLevel": "good"
  },
  {
    "id": "uuid",
    "title": "TX MD License Renewal",
    "type": "license_expiration",
    "dueDate": "2025-12-20",
    "daysUntilDue": 38,
    "state": "TX",
    "urgencyLevel": "warning"
  }
]
```

---

## Frontend Testing Checklist

### Admin Dashboard (`/dashboard/admin`)

- [ ] Page loads without errors
- [ ] Portfolio summary cards display correct numbers
- [ ] Top states list shows up to 8 states
- [ ] CME compliance breakdown shows counts
- [ ] License status progress bars render
- [ ] Provider table shows all active providers
- [ ] Table columns: Name, Email, Specialty, Compliance, Licenses, CME Credits, States
- [ ] Compliance score color coding works (green ≥85, yellow 70-84, red <70)
- [ ] Clicking table rows does not break (even without detail view)
- [ ] Responsive design works on mobile/tablet

### Provider Dashboard (`/dashboard/provider`)

- [ ] Page loads without errors
- [ ] Overview cards display correct numbers
- [ ] Collapsible sections expand/collapse
- [ ] License table displays all user's licenses
- [ ] License urgency badges show correct colors
- [ ] CME progress cards show state-specific progress
- [ ] CME progress bars animate correctly
- [ ] Document status summary shows 4 categories
- [ ] Document table shows recent documents
- [ ] Upcoming deadlines list is sorted by urgency
- [ ] Deadline urgency indicators show correct colors
- [ ] List/Card view toggle works
- [ ] Responsive design works on mobile/tablet

---

## Common Issues & Solutions

### Issue 1: CORS Error
**Symptom**: `Access to XMLHttpRequest blocked by CORS policy`

**Solution**:
```bash
# Check CORS_ORIGINS in .env
CORS_ORIGINS=http://localhost:3000,http://localhost:3001
```

### Issue 2: 401 Unauthorized on Dashboard Endpoints
**Symptom**: `{detail: "Not authenticated"}`

**Solution**:
- Ensure you're logged in (JWT token in httpOnly cookie)
- Check that auth middleware is set up correctly
- Verify token is being sent with requests

### Issue 3: 403 Forbidden (Admin Endpoints)
**Symptom**: `{detail: "Admin or delegate access required"}`

**Solution**:
- Use an admin or delegate user account
- Test user: `admin@test.com` with admin role

### Issue 4: Empty Data on Dashboard
**Symptom**: Cards show 0, tables are empty

**Solution**:
- Check database has real data
- Run seeding scripts if needed
- Verify licenses, CME activities, documents exist for test users

### Issue 5: TypeError in Frontend
**Symptom**: `Cannot read property 'map' of undefined`

**Solution**:
- Check console for full error
- Verify API is returning expected data structure
- Check hook is handling null/undefined data

---

## Performance Testing

### Backend Load Test (Admin Dashboard)
```bash
# Using curl in a loop
for i in {1..100}; do
  curl -s -X GET http://localhost:8000/api/admin/dashboard/providers \
    -H "Cookie: access_token=YOUR_JWT_TOKEN" > /dev/null
done
```

Expected: <1s per request with 5-minute cache

### Frontend Load Test
1. Open DevTools (F12)
2. Go to Network tab
3. Navigate to `/dashboard/admin`
4. Observe network requests
5. Verify:
   - All 4 API calls complete
   - Response sizes are reasonable
   - No duplicate requests
   - Cache is being used (304 status)

---

## Debugging Tools

### Backend Debugging

```python
# Add to router function
import logging
logger = logging.getLogger(__name__)
logger.info(f"Dashboard request: {current_user.id}")
```

Run with debug logging:
```bash
python -m uvicorn app.main:app --reload --log-level debug
```

### Frontend Debugging

```typescript
// Add to hooks
console.log('useAdminDashboardData', { data, isLoading, error })

// Or use React DevTools extension
```

Run with React Strict Mode:
```bash
npm run dev
# Check browser console for warnings
```

---

## Data Validation Checklist

- [ ] Provider names are non-empty
- [ ] Email addresses are valid
- [ ] Compliance scores are 0-100
- [ ] License counts are non-negative integers
- [ ] CME credits are non-negative integers
- [ ] States are valid US state codes (2 chars)
- [ ] Dates are valid ISO format (YYYY-MM-DD)
- [ ] Urgency levels are: critical, warning, good
- [ ] Status values are from enum (active, expired, inactive, suspended)

---

## Next Steps After Testing

1. **Fix any bugs** found during testing
2. **Add export functionality** (CSV, PDF)
3. **Add filtering UI** on frontend (currently in API)
4. **Add pagination** for large provider lists
5. **Add real-time updates** with WebSocket
6. **Deploy to production** with load testing

---

## Support

For issues or questions:
1. Check this guide's "Common Issues" section
2. Review test file at `frontend/hooks/__tests__/use-dashboard-data.test.ts`
3. Check API docs at `http://localhost:8000/api/docs`
4. Review implementation guide at `DASHBOARD_REAL_DATA_IMPLEMENTATION.md`

---

**Last Updated**: 2025-11-12
**Session**: 20251112-DASHBOARD-REAL-DATA
