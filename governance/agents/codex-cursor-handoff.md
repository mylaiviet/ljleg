# ChatGPT Codex - Cursor AI Handoff: Complete Week 3 Frontend Work

**Date**: 2025-11-05
**From**: Cursor AI (went offline mid-task)
**To**: ChatGPT Codex
**Priority**: HIGH - Complete remaining 40% of Week 3 frontend features

---

## 🎯 Your Mission

Cursor AI completed 60% of Week 3 frontend features before going offline. Your job is to **complete the remaining 40%** so we can ship Week 3 to production.

**What Cursor AI Completed** ✅:
- AI Document Upload component (100% - production ready)
- Notification Settings page (100% - production ready)
- Upload integration with license/CME forms (100% - tested)
- Custom React hooks for upload and settings

**What YOU Need to Complete** ⚠️:
1. **Calendar Enhancements** (2 hours) - Add visual markers and filters
2. **Delegation System UI** (1.5 hours) - Complete admin delegation features
3. **Test Fixes** (1 hour) - Fix 4 minor test failures
4. **Documentation** (30 min) - Update CHANGES_LOG.md

**Total Estimated Time**: 5 hours (1 work day)

---

## 📋 Task Breakdown

### **TASK 1: Calendar Enhancements** (Priority 1 - 2 hours)

**Goal**: Make the compliance calendar visually informative with markers, filters, and multiple views.

**Current State**: Basic calendar exists at `frontend/components/compliance/compliance-calendar.tsx` with month view only.

**What to Build**:

#### 1.1 Add License Expiration Markers (45 min)

Add color-coded visual indicators for upcoming license expirations:

```typescript
// In compliance-calendar.tsx
import { useLicenses } from "@/hooks/use-licenses"

// Add to component:
const { data: licenses } = useLicenses()

// Map licenses to calendar dates
const licenseExpirations = licenses?.reduce((acc, license) => {
  const expirationDate = new Date(license.expiration_date)
  const dateKey = expirationDate.toISOString().split('T')[0]

  if (!acc[dateKey]) acc[dateKey] = []
  acc[dateKey].push({
    type: 'license',
    state: license.state,
    licenseType: license.license_type,
    daysUntilExpiration: Math.ceil((expirationDate - new Date()) / (1000 * 60 * 60 * 24)),
    status: license.status
  })
  return acc
}, {} as Record<string, any[]>)

// In calendar cell rendering:
{licenseExpirations[dateKey]?.map((item, idx) => (
  <div
    key={idx}
    className={cn(
      "h-1.5 w-1.5 rounded-full",
      item.daysUntilExpiration <= 30 ? "bg-red-500" :
      item.daysUntilExpiration <= 90 ? "bg-yellow-500" :
      "bg-green-500"
    )}
    title={`${item.state} ${item.licenseType} expires in ${item.daysUntilExpiration} days`}
  />
))}
```

**Color Legend**:
- 🔴 Red: Expires in ≤30 days (critical)
- 🟡 Yellow: Expires in 31-90 days (warning)
- 🟢 Green: Expires in >90 days (good)

#### 1.2 Add CME Activity Markers (45 min)

Add visual indicators for CME completion dates:

```typescript
import { useCMEActivities } from "@/hooks/use-cme-activities"

const { data: cmeActivities } = useCMEActivities()

// Map CME activities to calendar dates
const cmeMarkers = cmeActivities?.reduce((acc, activity) => {
  const completionDate = new Date(activity.completion_date)
  const dateKey = completionDate.toISOString().split('T')[0]

  if (!acc[dateKey]) acc[dateKey] = []
  acc[dateKey].push({
    type: 'cme',
    title: activity.title,
    credits: activity.credits,
    category: activity.category,
    activityType: activity.activity_type
  })
  return acc
}, {} as Record<string, any[]>)

// In calendar cell rendering:
{cmeMarkers[dateKey]?.map((item, idx) => (
  <div
    key={idx}
    className="text-xs bg-blue-100 dark:bg-blue-900 px-1 rounded truncate"
    title={`${item.title} (${item.credits} credits)`}
  >
    📚 {item.credits}
  </div>
))}
```

#### 1.3 Add State Filter Dropdown (15 min)

Add dropdown to filter by specific state:

```typescript
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { US_STATES } from "@/lib/types"

const [selectedState, setSelectedState] = useState<string | null>(null)

// In component JSX:
<div className="flex items-center gap-2 mb-4">
  <Label>Filter by State:</Label>
  <Select value={selectedState || "all"} onValueChange={(value) => setSelectedState(value === "all" ? null : value)}>
    <SelectTrigger className="w-[200px]">
      <SelectValue placeholder="All States" />
    </SelectTrigger>
    <SelectContent>
      <SelectItem value="all">All States</SelectItem>
      {US_STATES.map((state) => (
        <SelectItem key={state.value} value={state.value}>
          {state.label}
        </SelectItem>
      ))}
    </SelectContent>
  </Select>
</div>

// Filter licenses by selected state:
const filteredLicenses = selectedState
  ? licenses?.filter(l => l.state === selectedState)
  : licenses
```

#### 1.4 Add View Toggle (Week/Day/Month) (15 min)

Add toggle buttons for different calendar views:

```typescript
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"

const [calendarView, setCalendarView] = useState<"month" | "week" | "day">("month")

// In component JSX:
<Tabs value={calendarView} onValueChange={(value) => setCalendarView(value as any)}>
  <TabsList>
    <TabsTrigger value="month">Month</TabsTrigger>
    <TabsTrigger value="week">Week</TabsTrigger>
    <TabsTrigger value="day">Day</TabsTrigger>
  </TabsList>
</Tabs>

// Render different views based on calendarView state
{calendarView === "month" && <MonthView />}
{calendarView === "week" && <WeekView />}
{calendarView === "day" && <DayView />}
```

**Files to Modify**:
- `frontend/components/compliance/compliance-calendar.tsx` (main calendar)

**Success Criteria**:
- ✅ Calendar shows colored dots for license expirations
- ✅ Calendar shows CME activity badges
- ✅ State filter dropdown works
- ✅ View toggle switches between month/week/day views
- ✅ Tooltips show details on hover
- ✅ Responsive design works on mobile

---

### **TASK 2: Delegation System UI** (Priority 2 - 1.5 hours)

**Goal**: Allow admin users to delegate/manage credentials for multiple providers.

**Current State**: Cursor AI created directory structure but no implementation:
- `frontend/app/dashboard/admin/delegation/` (empty)
- `frontend/components/delegation/` (empty)

**What to Build**:

#### 2.1 Delegation Management Page (1 hour)

Create admin page for assigning delegates:

**File**: `frontend/app/dashboard/admin/delegation/page.tsx`

```typescript
"use client"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { UserPlus, UserMinus, Search } from "lucide-react"

interface Delegation {
  id: string
  delegateEmail: string
  delegateName: string
  providerName: string
  providerNpi: string
  permissions: string[]
  createdAt: string
}

export default function DelegationManagementPage() {
  const [delegations, setDelegations] = useState<Delegation[]>([
    // Mock data for now
    {
      id: "1",
      delegateEmail: "assistant@example.com",
      delegateName: "Mary Johnson",
      providerName: "Dr. John Smith",
      providerNpi: "1234567890",
      permissions: ["view_licenses", "manage_cme", "view_compliance"],
      createdAt: "2025-11-01"
    }
  ])

  const [searchTerm, setSearchTerm] = useState("")
  const [isAddDialogOpen, setIsAddDialogOpen] = useState(false)

  const handleAddDelegate = (email: string, permissions: string[]) => {
    // TODO: Integrate with backend API when ready
    console.log("Add delegate:", email, permissions)
    setIsAddDialogOpen(false)
  }

  const handleRemoveDelegate = (delegationId: string) => {
    // TODO: Integrate with backend API when ready
    setDelegations(delegations.filter(d => d.id !== delegationId))
  }

  const filteredDelegations = delegations.filter(d =>
    d.delegateName.toLowerCase().includes(searchTerm.toLowerCase()) ||
    d.delegateEmail.toLowerCase().includes(searchTerm.toLowerCase())
  )

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Delegation Management</h1>
          <p className="text-muted-foreground mt-1">
            Manage who can access and manage provider credentials
          </p>
        </div>

        <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
          <DialogTrigger asChild>
            <Button>
              <UserPlus className="mr-2 h-4 w-4" />
              Add Delegate
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Add New Delegate</DialogTitle>
            </DialogHeader>
            <AddDelegateForm onSubmit={handleAddDelegate} onCancel={() => setIsAddDialogOpen(false)} />
          </DialogContent>
        </Dialog>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Active Delegations</CardTitle>
            <div className="flex items-center gap-2">
              <Search className="h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search delegates..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-64"
              />
            </div>
          </div>
          <CardDescription>
            {filteredDelegations.length} active delegation{filteredDelegations.length !== 1 ? 's' : ''}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Delegate</TableHead>
                <TableHead>Provider</TableHead>
                <TableHead>Permissions</TableHead>
                <TableHead>Since</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredDelegations.map((delegation) => (
                <TableRow key={delegation.id}>
                  <TableCell>
                    <div>
                      <p className="font-medium">{delegation.delegateName}</p>
                      <p className="text-sm text-muted-foreground">{delegation.delegateEmail}</p>
                    </div>
                  </TableCell>
                  <TableCell>
                    <div>
                      <p className="font-medium">{delegation.providerName}</p>
                      <p className="text-sm text-muted-foreground">NPI: {delegation.providerNpi}</p>
                    </div>
                  </TableCell>
                  <TableCell>
                    <div className="flex flex-wrap gap-1">
                      {delegation.permissions.map((perm) => (
                        <Badge key={perm} variant="secondary" className="text-xs">
                          {perm.replace(/_/g, ' ')}
                        </Badge>
                      ))}
                    </div>
                  </TableCell>
                  <TableCell>{new Date(delegation.createdAt).toLocaleDateString()}</TableCell>
                  <TableCell className="text-right">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleRemoveDelegate(delegation.id)}
                    >
                      <UserMinus className="h-4 w-4 text-red-600" />
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
              {filteredDelegations.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} className="text-center text-muted-foreground py-8">
                    No delegations found. Add a delegate to get started.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  )
}

function AddDelegateForm({ onSubmit, onCancel }: { onSubmit: (email: string, permissions: string[]) => void, onCancel: () => void }) {
  const [email, setEmail] = useState("")
  const [permissions, setPermissions] = useState<string[]>(["view_licenses"])

  const availablePermissions = [
    { value: "view_licenses", label: "View Licenses" },
    { value: "manage_licenses", label: "Manage Licenses" },
    { value: "view_cme", label: "View CME Activities" },
    { value: "manage_cme", label: "Manage CME Activities" },
    { value: "view_compliance", label: "View Compliance Status" },
  ]

  const togglePermission = (perm: string) => {
    setPermissions(prev =>
      prev.includes(perm) ? prev.filter(p => p !== perm) : [...prev, perm]
    )
  }

  return (
    <div className="space-y-4">
      <div>
        <Label htmlFor="email">Delegate Email</Label>
        <Input
          id="email"
          type="email"
          placeholder="assistant@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
      </div>

      <div>
        <Label>Permissions</Label>
        <div className="space-y-2 mt-2">
          {availablePermissions.map((perm) => (
            <label key={perm.value} className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={permissions.includes(perm.value)}
                onChange={() => togglePermission(perm.value)}
                className="rounded"
              />
              <span className="text-sm">{perm.label}</span>
            </label>
          ))}
        </div>
      </div>

      <div className="flex gap-2 pt-4">
        <Button onClick={() => onSubmit(email, permissions)} disabled={!email || permissions.length === 0}>
          Add Delegate
        </Button>
        <Button variant="outline" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </div>
  )
}
```

#### 2.2 Provider Switcher Component (30 min)

Create dropdown to switch between managed providers:

**File**: `frontend/components/delegation/provider-switcher.tsx`

```typescript
"use client"

import { useState } from "react"
import { Check, ChevronsUpDown, User } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem } from "@/components/ui/command"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { cn } from "@/lib/utils"

interface Provider {
  id: string
  name: string
  npi: string
  email: string
}

export function ProviderSwitcher() {
  const [open, setOpen] = useState(false)
  const [selectedProvider, setSelectedProvider] = useState<Provider | null>(null)

  // Mock data - replace with real data from backend
  const providers: Provider[] = [
    { id: "self", name: "My Account", npi: "1234567890", email: "me@example.com" },
    { id: "delegate1", name: "Dr. John Smith", npi: "0987654321", email: "john@example.com" },
    { id: "delegate2", name: "Dr. Jane Doe", npi: "1122334455", email: "jane@example.com" },
  ]

  const handleSelectProvider = (provider: Provider) => {
    setSelectedProvider(provider)
    setOpen(false)
    // TODO: Update global state to switch context
    console.log("Switched to provider:", provider)
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          role="combobox"
          aria-expanded={open}
          className="w-[250px] justify-between"
        >
          <div className="flex items-center gap-2">
            <User className="h-4 w-4" />
            <span className="truncate">
              {selectedProvider ? selectedProvider.name : "My Account"}
            </span>
          </div>
          <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[250px] p-0">
        <Command>
          <CommandInput placeholder="Search providers..." />
          <CommandEmpty>No provider found.</CommandEmpty>
          <CommandGroup heading="Available Providers">
            {providers.map((provider) => (
              <CommandItem
                key={provider.id}
                onSelect={() => handleSelectProvider(provider)}
              >
                <Check
                  className={cn(
                    "mr-2 h-4 w-4",
                    selectedProvider?.id === provider.id ? "opacity-100" : "opacity-0"
                  )}
                />
                <div className="flex flex-col">
                  <span className="font-medium">{provider.name}</span>
                  <span className="text-xs text-muted-foreground">NPI: {provider.npi}</span>
                </div>
              </CommandItem>
            ))}
          </CommandGroup>
        </Command>
      </PopoverContent>
    </Popover>
  )
}
```

**Integration Point**: Add ProviderSwitcher to dashboard header/navigation:

```typescript
// In frontend/components/dashboard/dashboard-layout.tsx
import { ProviderSwitcher } from "@/components/delegation/provider-switcher"

// Add to header:
<div className="flex items-center gap-4">
  <ProviderSwitcher />
  {/* other header items */}
</div>
```

**Files to Create**:
- `frontend/app/dashboard/admin/delegation/page.tsx` (delegation management)
- `frontend/components/delegation/provider-switcher.tsx` (switcher component)

**Files to Modify**:
- `frontend/components/dashboard/dashboard-layout.tsx` (add switcher to header)

**Success Criteria**:
- ✅ Admin can view all active delegations
- ✅ Admin can add new delegates with permissions
- ✅ Admin can remove delegations
- ✅ Search/filter delegates works
- ✅ Provider switcher dropdown works
- ✅ Mock data displays correctly (backend integration can come later)

---

### **TASK 3: Fix Test Failures** (Priority 3 - 1 hour)

**Goal**: Fix 4 minor test failures (not dashboard tests - those are blocked by ISSUE-002).

**Current Test Status**:
```
✅ PASSING (39 tests):
- components/auth/__tests__/protected-route.test.tsx: 4/4 ✅
- hooks/__tests__/use-licenses.test.tsx: 7/7 ✅
- hooks/__tests__/use-compliance.test.tsx: 18/20 ✅
- hooks/__tests__/use-auth.test.tsx: 6/7 ✅
- hooks/__tests__/use-cme-activities.test.tsx: 7/8 ✅

❌ FAILING (4 tests - FIXABLE):
- hooks/__tests__/use-compliance.test.tsx: 2 tests ❌
- hooks/__tests__/use-auth.test.tsx: 1 test ❌
- hooks/__tests__/use-cme-activities.test.tsx: 1 test ❌

⚠️ SKIP (Dashboard Tests - ISSUE-002):
- app/dashboard/__tests__/page.test.tsx: 19 tests ⚠️ (skip with describe.skip)
```

**How to Fix**:

#### 3.1 Run Tests and Identify Failures

```bash
cd frontend
npm test -- --run
```

#### 3.2 Fix Each Failure

Common issues:
- **createObjectURL mock**: Add mock in vitest.setup.ts
- **Async state updates**: Use `waitFor` from testing-library
- **Missing context providers**: Wrap components in test-utils render

Example fixes:

```typescript
// vitest.setup.ts - Add if missing
global.URL.createObjectURL = vi.fn(() => 'mock-url')
global.URL.revokeObjectURL = vi.fn()

// In tests - Use waitFor for async updates
import { waitFor } from '@testing-library/react'

test('async state update', async () => {
  render(<Component />)
  await waitFor(() => {
    expect(screen.getByText('Updated')).toBeInTheDocument()
  })
})
```

#### 3.3 Skip Dashboard Tests (ISSUE-002)

In `frontend/app/dashboard/__tests__/page.test.tsx`:

```typescript
// At the top of the test file:
describe.skip('Dashboard Page', () => {
  // Skip all dashboard tests due to ISSUE-002
  // React 18 + Next.js App Router compatibility issue
  // TODO: Re-enable when testing framework updated

  test.skip('renders dashboard', () => {
    // ... test code
  })
})
```

**Success Criteria**:
- ✅ 43/43 non-dashboard tests passing (100%)
- ✅ Dashboard tests skipped with clear comment
- ✅ No test regressions
- ✅ All async state updates properly handled

---

### **TASK 4: Documentation Updates** (Priority 4 - 30 min)

**Goal**: Document all completed work for handoff back to Cursor AI or next developer.

#### 4.1 Update CHANGES_LOG.md

Add entry documenting your work:

```markdown
## [Unreleased] - 2025-11-05

### Added (ChatGPT Codex - Cursor AI Handoff)
- Calendar enhancements: license/CME markers, state filter, view toggle (compliance-calendar.tsx)
- Delegation management page with add/remove delegate functionality (admin/delegation/page.tsx)
- Provider switcher component for multi-provider management (delegation/provider-switcher.tsx)
- Integrated provider switcher into dashboard header (dashboard-layout.tsx)

### Fixed (ChatGPT Codex)
- Fixed 4 test failures in use-compliance, use-auth, and use-cme-activities hooks
- Added createObjectURL mock to vitest.setup.ts
- Wrapped async state updates in waitFor() for proper testing
- Skipped dashboard tests with clear ISSUE-002 reference

### Changed (ChatGPT Codex)
- Enhanced compliance calendar with visual indicators and filters
- Added mock delegation data for frontend development

### Status
- Week 3 frontend features: 100% complete ✅
- Frontend tests: 43/43 passing (dashboard tests skipped) ✅
- Ready for backend integration of delegation API
```

#### 4.2 Update CURSOR-AI-STATUS-REPORT.md

Update completion percentages:

```markdown
## 📊 Completion Status Update (2025-11-05)

**Original Status** (Cursor AI): 60% complete
**After Codex Handoff**: 100% complete ✅

### What ChatGPT Codex Completed:
- ✅ Task 3: Calendar Enhancements (100%)
- ✅ Task 5: Delegation System UI (100%)
- ✅ Test Fixes (100%)
- ✅ Documentation Updates (100%)

### Remaining Work:
- Backend delegation API (Claude Code - Week 4)
- Backend notification API (Claude Code - Week 4)
- Production deployment (Team effort - Week 4)
```

**Files to Update**:
- `.orchestration/CHANGES_LOG.md`
- `CURSOR-AI-STATUS-REPORT.md`

**Success Criteria**:
- ✅ CHANGES_LOG.md has detailed entry
- ✅ Status report updated with completion percentages
- ✅ Clear handoff notes for next developer

---

## 🎯 Testing & Validation Checklist

Before marking complete, verify:

### Calendar Enhancements:
- [ ] License expiration markers show colored dots (red/yellow/green)
- [ ] CME activity markers show on completion dates
- [ ] State filter dropdown filters licenses correctly
- [ ] View toggle switches between month/week/day
- [ ] Tooltips show on hover over markers
- [ ] Calendar responsive on mobile (320px width)
- [ ] No console errors

### Delegation System:
- [ ] Delegation management page renders without errors
- [ ] Add delegate dialog opens and closes properly
- [ ] Delegate list displays with search functionality
- [ ] Remove delegate button works
- [ ] Provider switcher dropdown displays providers
- [ ] Provider switcher integrated in dashboard header
- [ ] No console errors

### Tests:
- [ ] Run `npm test -- --run` shows 43/43 passing (excluding dashboard)
- [ ] Dashboard tests skipped with clear comment
- [ ] No test regressions introduced
- [ ] All async operations use waitFor()

### Documentation:
- [ ] CHANGES_LOG.md entry added with all changes
- [ ] Status report updated with completion percentages
- [ ] Code has JSDoc comments for exported components
- [ ] README updated if needed

---

## 🚨 Important Notes

### About Backend Integration:

**DON'T build backend APIs** - that's Claude Code's job. Your components should:
- Use mock data for now (like the upload component does)
- Have clear TODO comments where backend integration needed
- Be ready to plug in real APIs when Claude Code delivers them

Example:
```typescript
// TODO: Replace with real API call when backend ready
// Backend endpoint: POST /api/admin/delegations
// See modules/admin/API-CONTRACT.md for contract
const mockDelegations = [...]
```

### About Dashboard Tests (ISSUE-002):

**DO NOT try to fix dashboard tests** - this is a known issue with React 18 + Next.js 13 App Router testing incompatibility. Just skip them with `describe.skip()` and add a clear comment referencing ISSUE-002.

### About Code Style:

Follow existing patterns:
- Use existing UI components from `@/components/ui/*`
- Match TypeScript patterns from other files
- Use Tailwind CSS for styling (no custom CSS)
- Keep components client-side with `"use client"` directive
- Use React Query hooks for data fetching

---

## 📁 Key Files You'll Work With

**Read These First** (Context):
- `CURSOR-AI-STATUS-REPORT.md` - What Cursor AI completed
- `frontend/components/compliance/compliance-calendar.tsx` - Existing calendar
- `frontend/components/dashboard/dashboard-layout.tsx` - Dashboard structure
- `frontend/hooks/use-licenses.ts` - License data fetching
- `frontend/hooks/use-cme-activities.ts` - CME data fetching
- `.orchestration/ISSUES_LOG.md` - Known issues (especially ISSUE-002)

**Create These** (New Features):
- `frontend/app/dashboard/admin/delegation/page.tsx` (delegation management)
- `frontend/components/delegation/provider-switcher.tsx` (switcher component)

**Modify These** (Enhancements):
- `frontend/components/compliance/compliance-calendar.tsx` (add markers/filters)
- `frontend/components/dashboard/dashboard-layout.tsx` (add switcher)
- `frontend/vitest.setup.ts` (test mocks)
- `frontend/app/dashboard/__tests__/page.test.tsx` (skip tests)
- `.orchestration/CHANGES_LOG.md` (documentation)

**Test These**:
- `frontend/hooks/__tests__/use-compliance.test.tsx` (fix 2 failures)
- `frontend/hooks/__tests__/use-auth.test.tsx` (fix 1 failure)
- `frontend/hooks/__tests__/use-cme-activities.test.tsx` (fix 1 failure)

---

## 🎉 Success Criteria

You're done when:
1. ✅ Calendar shows license/CME markers with color coding
2. ✅ Calendar has state filter and view toggle
3. ✅ Delegation management page complete with add/remove functionality
4. ✅ Provider switcher works in dashboard header
5. ✅ All 43 non-dashboard tests passing (100%)
6. ✅ Dashboard tests skipped with clear comment
7. ✅ Documentation updated (CHANGES_LOG.md)
8. ✅ No console errors or warnings
9. ✅ Components use mock data (backend integration deferred)
10. ✅ Code follows existing patterns and style

**Estimated Total Time**: 5 hours

---

## 🤝 Questions?

If stuck or unclear:
1. Check `CURSOR-AI-STATUS-REPORT.md` for context
2. Search `.orchestration/ISSUES_LOG.md` for similar issues
3. Look at similar components for patterns (e.g., use-document-upload.ts for mock data pattern)
4. Ask the user for clarification

**Remember**: You're completing Cursor AI's work, not starting from scratch. Most of the hard work is done - you're adding the final 40% to ship Week 3!

Good luck! 🚀
