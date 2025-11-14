# Cursor AI - Week 3 Feature Implementation Prompt

**Date**: 2025-11-05
**Agent**: Cursor AI (Frontend Developer & UI Specialist)
**Current Status**: Week 1-2 MVP Complete (85%)
**Next Phase**: Week 3 Enhanced Features

---

## Context

You are Cursor AI, the frontend developer for CredentialMate. Week 1-2 core features are complete and functional:

✅ **Completed**:
- Authentication UI (login/register)
- License Management UI (table, forms)
- CME Activity Tracking UI (list, forms)
- Compliance Dashboard (status cards, gap analysis, timeline)
- Admin Dashboard (provider list, compliance overview)

**Your Mission**: Implement Week 3 enhanced features to make CredentialMate production-ready and delightful to use.

---

## Priority Tasks

### **Task 1: Fix Dashboard Test Environment (30 minutes) - URGENT**

**Issue**: Dashboard tests failing with "createRoot(...): Target container is not a DOM element"

**Problem**:
- 19 tests in `app/dashboard/__tests__/page.test.tsx` failing
- Tests are written correctly - issue is React 18 + Next.js App Router compatibility
- Simpler tests (auth, licenses, CME) pass successfully
- Production code works fine - just test environment issue

**Root Cause**:
- Dashboard page uses Next.js 13+ App Router (`"use client"`)
- `DashboardLayout` or `ProtectedRoute` wrapper may need DOM before React 18 `createRoot`
- Need to refactor test setup for Next.js App Router components

**Solution Options**:

**Option A: Refactor Test Setup** (Recommended - 30 min):
```typescript
// Instead of:
render(<DashboardPage />, { wrapper: createWrapper() })

// Try:
function AllTheProviders({ children }: { children: React.ReactNode }) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } }
  })
  return (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  )
}

const customRender = (ui: React.ReactElement, options = {}) =>
  render(ui, { wrapper: AllTheProviders, ...options })

// Then in tests:
customRender(<DashboardPage />)
```

**Option B: Use Next.js Testing Utilities** (Alternative - 45 min):
- Install `@testing-library/react` utilities for Next.js
- Use `renderWithProviders` helper
- Update all dashboard tests

**Option C: Temporarily Skip Dashboard Tests** (Quick workaround - 5 min):
```typescript
describe.skip('DashboardPage', () => {
  // Tests here - production code works, will fix later
})
```

**Deliverables**:
- [ ] All 19 dashboard tests passing OR properly skipped with explanation
- [ ] Document solution in CHANGES_LOG.md
- [ ] Update ISSUE-002 in ISSUES_LOG.md with resolution

---

### **Task 2: AI Document Upload Feature (3-4 hours) - HIGH PRIORITY**

**Goal**: Let users upload license PDFs and CME certificates, and auto-populate forms using AI

**Backend API Status**: ✅ Claude Code will create `/api/upload/parse-document` endpoint

**Your Responsibilities**:

#### **Phase 1: Upload UI Component** (1 hour)

Create `frontend/components/upload/document-upload.tsx`:

```typescript
interface DocumentUploadProps {
  documentType: 'license' | 'cme_certificate'
  onUploadSuccess: (extractedData: any) => void
}

export function DocumentUpload({ documentType, onUploadSuccess }: DocumentUploadProps) {
  // Features:
  // - Drag-and-drop file upload
  // - File type validation (PDF, JPG, PNG only)
  // - Loading state during AI parsing
  // - Progress indicator
  // - Error handling
  // - Preview of uploaded document
  // - "Parse with AI" button
  // - Display extracted data in review modal
}
```

**UI/UX Requirements**:
- Use shadcn/ui `Dialog` and `Button` components
- Drag-and-drop zone with `react-dropzone` or HTML5 API
- Show thumbnail/preview of uploaded document
- Loading spinner during AI processing (can take 5-10 seconds)
- Display extracted fields in editable form before submitting
- User can correct AI mistakes before final submission

#### **Phase 2: Integration with Forms** (1 hour)

**License Form Integration** (`components/licenses/license-form.tsx`):
```typescript
// Add "Upload License Document" button
// On successful parse:
// - Auto-fill state, license_type, license_number, issue_date, expiration_date
// - User reviews and can edit before submission
// - Still use existing form submission logic
```

**CME Activity Form Integration** (`components/cme/cme-activity-form.tsx`):
```typescript
// Add "Upload CME Certificate" button
// On successful parse:
// - Auto-fill title, credits, completion_date, activity_type, provider
// - User reviews and can edit before submission
```

#### **Phase 3: API Integration Hook** (45 minutes)

Create `frontend/hooks/use-document-upload.ts`:

```typescript
export function useDocumentUpload() {
  const uploadMutation = useMutation({
    mutationFn: async (file: File, documentType: string) => {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('document_type', documentType)

      return fetchApi('/api/upload/parse-document', {
        method: 'POST',
        body: formData,
        // Note: Don't set Content-Type header - browser will set multipart/form-data
      })
    }
  })

  return {
    uploadDocument: uploadMutation.mutate,
    uploadAsync: uploadMutation.mutateAsync,
    isUploading: uploadMutation.isPending,
    error: uploadMutation.error,
    data: uploadMutation.data,
  }
}
```

#### **Phase 4: Testing** (30 minutes)

Create tests:
- `__tests__/document-upload.test.tsx` - Component tests
- `__tests__/use-document-upload.test.ts` - Hook tests

**Test Coverage**:
- File upload validation
- AI parsing loading state
- Error handling (unsupported format, AI parsing failure)
- Extracted data display
- Form integration

#### **Phase 5: Polish** (30 minutes)

- Add helpful tooltips ("We'll extract license details from your PDF")
- Show confidence scores for extracted fields (if backend provides)
- Add "Upload Another" button after success
- Mobile-responsive design
- Accessibility (ARIA labels, keyboard navigation)

**Deliverables**:
- [ ] `components/upload/document-upload.tsx` created
- [ ] `hooks/use-document-upload.ts` created
- [ ] License form integrated with upload
- [ ] CME form integrated with upload
- [ ] Tests written (15+ tests)
- [ ] Mobile-responsive and accessible
- [ ] Documentation in CHANGES_LOG.md

---

### **Task 3: Calendar View Enhancements** (2 hours) - MEDIUM PRIORITY

**Current Status**: Basic calendar exists in compliance dashboard

**Goal**: Make calendar production-ready with rich features

#### **Enhancements Needed**:

1. **License Expiration Markers** (30 min):
   - Add red/yellow/green dots on expiration dates
   - Click to view license details
   - Hover tooltip with license info

2. **CME Activity Markers** (30 min):
   - Add blue markers on CME completion dates
   - Different icons for different activity types
   - Click to view/edit activity

3. **State Filtering** (30 min):
   - Dropdown to filter by state (CA, NY, TX, etc.)
   - "All States" option
   - Update calendar when filter changes

4. **Month/Week/Day Views** (30 min):
   - Currently only month view
   - Add week and day views
   - Navigation between views

5. **Export Calendar** (Bonus - 15 min):
   - Export to iCal format
   - Import into Google Calendar, Outlook, etc.

**Libraries to Use**:
- `react-big-calendar` (already installed)
- `date-fns` for date manipulation
- shadcn/ui `Select` for state filter

**Deliverables**:
- [ ] Calendar shows license expirations (color-coded)
- [ ] Calendar shows CME activities (with icons)
- [ ] State filter dropdown working
- [ ] Month/Week/Day view toggle
- [ ] Click handlers for events
- [ ] Tests updated
- [ ] Documentation in CHANGES_LOG.md

---

### **Task 4: Email Notification UI** (2-3 hours) - MEDIUM PRIORITY

**Goal**: Let users configure email notifications for compliance alerts

**Backend API Status**: ⏸️ Claude Code will create notification preferences API

#### **Your Responsibilities**:

1. **Notification Settings Page** (1.5 hours):

Create `frontend/app/dashboard/settings/page.tsx`:

```typescript
interface NotificationSettings {
  email_enabled: boolean
  license_expiration_days: number // Alert X days before expiration
  cme_deadline_days: number
  compliance_status_changes: boolean
  weekly_summary: boolean
  notification_email?: string // Override user's primary email
}

// Features:
// - Toggle switches for each notification type
// - Number inputs for "days before" settings
// - Email input (optional override)
// - Save button
// - Loading/success/error states
```

2. **API Integration** (45 minutes):

Create `frontend/hooks/use-notification-settings.ts`:

```typescript
export function useNotificationSettings() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['notification-settings'],
    queryFn: () => fetchApi('/api/notifications/settings')
  })

  const updateMutation = useMutation({
    mutationFn: (settings: NotificationSettings) =>
      fetchApi('/api/notifications/settings', {
        method: 'PUT',
        body: JSON.stringify(settings)
      })
  })

  return {
    settings: data,
    isLoading,
    error,
    updateSettings: updateMutation.mutate,
    isUpdating: updateMutation.isPending,
  }
}
```

3. **Navigation Link** (15 minutes):
   - Add "Settings" link to dashboard sidebar
   - Icon: `Settings` from lucide-react
   - Position: Bottom of nav

4. **Testing** (30 minutes):
   - Component tests for settings page
   - Hook tests for API integration
   - User flow tests (change settings, save, reload)

**Deliverables**:
- [ ] Settings page created
- [ ] Notification preferences hook created
- [ ] Navigation link added
- [ ] Tests written (10+ tests)
- [ ] Mobile-responsive
- [ ] Documentation in CHANGES_LOG.md

---

### **Task 5: Delegation System UI** (Optional - 2 hours) - LOW PRIORITY

**Note**: Delegate role already exists in backend, admin dashboard supports it

**Goal**: Improve UX for delegates managing multiple providers

#### **Enhancements**:

1. **Provider Switcher** (1 hour):
   - Dropdown in header: "Viewing: [Provider Name]"
   - Delegate sees list of assigned providers
   - Switch between providers without re-login
   - Store selected provider in state

2. **Delegation Management Page** (1 hour):
   - Admin can assign delegates to providers
   - Table: Provider | Assigned Delegate | Actions
   - Add/Remove delegate assignments
   - Search and filter

**Deliverables**:
- [ ] Provider switcher component
- [ ] Delegation management page (admin only)
- [ ] Tests written
- [ ] Documentation in CHANGES_LOG.md

---

## Testing Requirements

**Before Marking Complete**:
- [ ] All new components have tests (80%+ coverage)
- [ ] Manual testing in browser (Chrome, Firefox, Safari)
- [ ] Mobile responsive (test on iPhone/Android sizes)
- [ ] Accessibility checked (screen reader, keyboard nav)
- [ ] No TypeScript errors (`npm run type-check`)
- [ ] No console errors in browser
- [ ] Integrates with backend APIs (or uses mocks with feature flag)

---

## Documentation Requirements

**Update These Files**:
1. **.orchestration/CHANGES_LOG.md** - Log all changes
2. **.orchestration/ISSUES_LOG.md** - Log any issues encountered
3. **TASKS.md** - Update task status (🔒 → ✅)
4. **modules/[module]/API-CONTRACT.md** - If API contracts change

---

## Coordination

### **With Claude Code (Backend)**:
- Coordinate on `/api/upload/parse-document` endpoint design
- Confirm notification API structure
- Test backend endpoints before integrating

### **With User**:
- Ask for clarification if requirements unclear
- Request design feedback on UI mockups
- Report blockers immediately

---

## Reference Files

**Read Before Starting**:
- `.cursorrules` - Your configuration and guidelines
- `TASKS.md` - Full task queue and coordination
- `modules/*/API-CONTRACT.md` - Backend API contracts
- `docs/planning/08-PHASE-PLAN.md` - Week 3 roadmap

**Living Documentation**:
- `.orchestration/CHANGES_LOG.md` - Update after each change
- `.orchestration/ISSUES_LOG.md` - Search before solving issues
- `.orchestration/KNOWLEDGE_BASE.md` - Check for patterns

---

## Success Criteria

**Week 3 Complete When**:
- ✅ All 5 tasks above completed (or Task 5 deferred)
- ✅ Dashboard tests fixed (100% passing)
- ✅ AI document upload working end-to-end
- ✅ Calendar view polished and production-ready
- ✅ Email notification settings functional
- ✅ All frontend tests passing (100+ tests)
- ✅ Mobile-responsive across all pages
- ✅ No critical bugs or console errors
- ✅ Documentation updated

---

## Time Estimate

| Task | Estimated Time | Priority |
|------|----------------|----------|
| Task 1: Fix Dashboard Tests | 30 min | URGENT |
| Task 2: AI Document Upload | 3-4 hours | HIGH |
| Task 3: Calendar Enhancements | 2 hours | MEDIUM |
| Task 4: Email Notification UI | 2-3 hours | MEDIUM |
| Task 5: Delegation System | 2 hours | LOW (Optional) |
| **Total** | **9.5-11.5 hours** | **2-3 work days** |

---

## Questions?

- Check TASKS.md for coordination
- Ask Claude Code for backend questions
- Ask user for product/design questions
- Reference `.cursorrules` for your guidelines

---

**Ready to Start? Begin with Task 1 (Fix Dashboard Tests) - it's urgent and unblocks everything else.**

Good luck! 🚀
