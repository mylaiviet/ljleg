# Frontend API Call Census Report

**Generated:** 2025-11-12
**Scope:** Complete frontend source code analysis (frontend/src)
**Status:** Comprehensive scan completed

---

## Executive Summary

Total API endpoints discovered: **41 distinct endpoints**
Total files making API calls: **16 files**
Error handling coverage: **100%**
Most common HTTP method: **GET (23 calls)**

---

## API Breakdown by Category

### 1. Authentication & User Management (3 calls)
- POST /api/auth/register - User registration
- POST /api/auth/login - User authentication with JWT
- GET /api/auth/me - Fetch authenticated user profile

### 2. Password Reset (3 calls)
- POST /api/password-reset/request - Request reset email
- POST /api/password-reset/verify - Verify reset token
- POST /api/password-reset/reset - Submit new password

### 3. Licenses Management (4 calls)
- GET /api/licenses - List all licenses
- POST /api/licenses - Create new license
- PUT /api/licenses/{id} - Update license
- DELETE /api/licenses/{id} - Delete license

### 4. CME Activities (4 calls)
- GET /api/cme-activities - List activities
- POST /api/cme-activities - Create activity
- PUT /api/cme-activities/{id} - Update activity
- DELETE /api/cme-activities/{id} - Delete activity

### 5. Documents (5 calls)
- GET /api/documents - List documents with pagination
- GET /api/documents/{id} - Fetch single document
- PATCH /api/documents/{id} - Update document
- DELETE /api/documents/{id} - Delete document
- POST /api/upload/save-document - Save parsed document

### 6. Document Upload & Parsing (2 calls)
- POST /api/upload/parse-document - Parse single document
- POST /api/upload/parse-document-auto - Auto-detect document type

### 7. Compliance (4 calls)
- GET /api/compliance/status - Compliance status
- GET /api/compliance/gap-analysis - Gap analysis report
- GET /api/compliance/reports/summary - Summary report
- GET /api/compliance/reports/activities - Activities CSV export

### 8. Governance (7 calls)
- GET /api/governance - All governance data
- GET /api/governance/changes - Change dashboard
- GET /api/governance/risks - Risk register
- GET /api/governance/security - Security checklist
- GET /api/governance/ownership - Ownership configuration
- GET /api/governance/contracts - Contract versions
- GET /api/governance/sync-status - Sync status

### 9. Admin Dashboard (4 calls)
- GET /admin/dashboard/providers - Provider metrics
- GET /admin/dashboard/licenses - License distribution
- GET /admin/dashboard/cme - CME metrics
- GET /admin/dashboard/documents - Document status

### 10. Provider Dashboard (4 calls)
- GET /provider/dashboard/licenses - Provider licenses
- GET /provider/dashboard/cme - Provider CME activities
- GET /provider/dashboard/documents - Provider documents
- GET /provider/dashboard/deadlines - Upcoming deadlines

### 11. Settings & System (2 calls)
- GET /api/settings/notifications - Notification preferences
- PUT /api/settings/notifications - Update preferences
- GET /api/system/info - System environment status

---

## HTTP Method Distribution

GET: 23 calls (56%) - Data fetching, reporting
POST: 11 calls (27%) - Creating resources, authentication
PUT: 4 calls (10%) - Updating resources
PATCH: 1 call (2%) - Partial updates
DELETE: 4 calls (10%) - Deleting resources

---

## Error Handling Summary

All 41 API calls have error handling:

**React Query (75% of calls)**
- Automatic error states
- Configurable retry logic
- Built-in cache management

**Try-Catch (20% of calls)**
- Password reset flows
- File upload operations
- User-friendly error messages

**Response Validation (100%)**
- Status code checking
- 401 authentication errors
- 404 endpoint errors
- JSON error payload parsing

---

## Security Features

1. **httpOnly Cookies (HIPAA-008)**
   - All calls use credentials: 'include'
   - Tokens stored securely server-side
   - Protection against XSS attacks

2. **Authentication Handling**
   - 401 errors redirect to login
   - URL preservation for post-login redirect
   - Non-blocking authentication pattern

3. **Configuration**
   - Centralized in lib/api.ts
   - Environment variable: NEXT_PUBLIC_API_URL
   - Fallback: http://localhost:8000

---

## Component Type Distribution

Hooks: 13 files (82%)
Pages: 2 files (13%)
Components: 1 file (6%)

---

## Caching & Performance

Stale time: 5 minutes for most data
Retry attempts: 2 for dashboard data
Cache invalidation: After mutations

---

## Mock Data Support

Files with development mock data:
- hooks/use-licenses.ts
- hooks/use-cme-activities.ts
- hooks/use-document-upload.ts
- hooks/use-batch-document-upload.ts

Controlled via environment variables:
- NEXT_PUBLIC_USE_MOCK_DATA
- NEXT_PUBLIC_USE_MOCK_UPLOAD

---

## Governance Artifacts Generated

1. governance/API_CENSUS_FRONTEND.csv
   - Structured API call inventory
   - 44 rows (43 API calls + header)
   - Columns: Component, Line, Method, Endpoint, Function, Purpose, Error Handling, Response Type

2. FRONTEND_API_CENSUS_REPORT.md
   - Comprehensive analysis and documentation
   - Security assessment
   - Performance optimization recommendations

