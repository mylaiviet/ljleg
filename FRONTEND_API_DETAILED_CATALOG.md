# Frontend API Detailed Catalog

**Total Endpoints Analyzed:** 41
**Error Handling Coverage:** 100%
**Files Scanned:** 16

## Authentication (3 endpoints)

1. **POST /api/auth/register**
   - File: hooks/use-auth.ts:30
   - Function: registerMutation
   - Purpose: User registration
   - Auth: Not required
   - Error Handling: Yes

2. **POST /api/auth/login**
   - File: hooks/use-auth.ts:69
   - Function: loginMutation
   - Purpose: User authentication
   - Auth: Not required (sets cookies)
   - Error Handling: Yes
   - Pattern: Non-blocking auth (ADR-005)

3. **GET /api/auth/me**
   - File: hooks/use-auth.ts:100, 123
   - Function: useAuth
   - Purpose: Fetch user profile
   - Auth: httpOnly cookies
   - Error Handling: Yes
   - Cache: 5 min

## Password Reset (3 endpoints)

4. **POST /api/password-reset/request**
   - File: app/forgot-password/page.tsx:31
   - Purpose: Request reset email
   - Error Handling: Yes

5. **POST /api/password-reset/verify**
   - File: app/reset-password/page.tsx:43
   - Purpose: Verify reset token
   - Error Handling: Yes

6. **POST /api/password-reset/reset**
   - File: app/reset-password/page.tsx:106
   - Purpose: Complete password reset
   - Error Handling: Yes

## Licenses (4 endpoints)

7. **GET /api/licenses**
   - File: hooks/use-licenses.ts:71
   - Auth: httpOnly cookies
   - Cache: 5 min

8. **POST /api/licenses**
   - File: hooks/use-licenses.ts:92
   - Purpose: Create license

9. **PUT /api/licenses/{id}**
   - File: hooks/use-licenses.ts:122
   - Purpose: Update license

10. **DELETE /api/licenses/{id}**
    - File: hooks/use-licenses.ts:139
    - Purpose: Delete license

## CME Activities (4 endpoints)

11. **GET /api/cme-activities**
    - File: hooks/use-cme-activities.ts:102

12. **POST /api/cme-activities**
    - File: hooks/use-cme-activities.ts:123

13. **PUT /api/cme-activities/{id}**
    - File: hooks/use-cme-activities.ts:153

14. **DELETE /api/cme-activities/{id}**
    - File: hooks/use-cme-activities.ts:170

## Documents (5 endpoints)

15. **GET /api/documents**
    - File: hooks/use-documents.ts:38
    - Auth: httpOnly cookies
    - With pagination & filters

16. **GET /api/documents/{id}**
    - File: hooks/use-documents.ts:45

17. **PATCH /api/documents/{id}**
    - File: hooks/use-documents.ts:52

18. **DELETE /api/documents/{id}**
    - File: hooks/use-documents.ts:62

19. **POST /api/upload/save-document**
    - File: app/dashboard/documents/upload/BatchUploadPageContent.tsx:235
    - Auth: httpOnly cookies

## Upload & Parsing (2 endpoints)

20. **POST /api/upload/parse-document**
    - File: hooks/use-document-upload.ts:92
    - Auth: httpOnly cookies
    - FormData: file + document_type

21. **POST /api/upload/parse-document-auto**
    - File: hooks/use-batch-document-upload.ts:173
    - Auth: httpOnly cookies
    - FormData: file only (auto-detect type)

## Compliance (4 endpoints)

22. **GET /api/compliance/status**
    - File: hooks/use-compliance.ts:22
    - Cache: 2 min

23. **GET /api/compliance/gap-analysis**
    - File: hooks/use-compliance.ts:39
    - Cache: 5 min

24. **GET /api/compliance/reports/summary**
    - File: hooks/use-compliance.ts:57
    - Cache: 5 min

25. **GET /api/compliance/reports/activities**
    - File: hooks/use-compliance.ts:74
    - Response: CSV Blob
    - Download: Client-side file handling

## Governance (7 endpoints)

26. **GET /api/governance**
    - File: hooks/use-governance.ts:25

27. **GET /api/governance/changes**
    - File: hooks/use-governance.ts:37
    - Response: Markdown content

28. **GET /api/governance/risks**
    - File: hooks/use-governance.ts:49

29. **GET /api/governance/security**
    - File: hooks/use-governance.ts:62

30. **GET /api/governance/ownership**
    - File: hooks/use-governance.ts:75

31. **GET /api/governance/contracts**
    - File: hooks/use-governance.ts:88

32. **GET /api/governance/sync-status**
    - File: hooks/use-governance.ts:111
    - Conditional: enabled parameter

## Admin Dashboard (4 endpoints)

33. **GET /admin/dashboard/providers**
    - File: hooks/use-admin-dashboard-data.ts:79
    - Purpose: Provider metrics & compliance scores

34. **GET /admin/dashboard/licenses**
    - File: hooks/use-admin-dashboard-data.ts:80
    - Purpose: License distribution by state

35. **GET /admin/dashboard/cme**
    - File: hooks/use-admin-dashboard-data.ts:81
    - Purpose: CME compliance metrics

36. **GET /admin/dashboard/documents**
    - File: hooks/use-admin-dashboard-data.ts:82
    - Purpose: Document processing status

## Provider Dashboard (4 endpoints)

37. **GET /provider/dashboard/licenses**
    - File: hooks/use-provider-dashboard-data.ts:103
    - Processed: Adds urgency levels

38. **GET /provider/dashboard/cme**
    - File: hooks/use-provider-dashboard-data.ts:104
    - Aggregation: Progress by state, deficits

39. **GET /provider/dashboard/documents**
    - File: hooks/use-provider-dashboard-data.ts:105
    - Aggregation: Status summary

40. **GET /provider/dashboard/deadlines**
    - File: hooks/use-provider-dashboard-data.ts:106
    - Sorting: By urgency then due date

## Settings (1 endpoint)

41. **GET /api/system/info**
    - File: components/system/mock-data-banner.tsx:33
    - Purpose: System environment & mock data detection
    - Auth: Public endpoint

