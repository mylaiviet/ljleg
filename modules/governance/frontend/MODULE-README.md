# Governance Dashboard Frontend Module

**Module**: governance  
**Agent**: Cursor AI  
**Status**: Completed  
**Created**: 2025-11-04

---

## Overview

The Governance Dashboard provides real-time visibility into multi-agent AI development for CredentialMate. It displays changes, risks, security status, agent ownership, API contract versions, and sync status across all AI agents.

## Route

- **Main Route**: `/dashboard/governance`
- **File**: `frontend/app/dashboard/governance/page.tsx`

## Features

### 1. Change Dashboard Tab
- Displays recent changes from all AI agents
- Renders markdown from `/api/governance/changes`
- Shows: Date, Agent, Module, Status, Files Changed

### 2. Risk Register Tab
- Displays tracked risks (security, technical, operational)
- Renders markdown from `/api/governance/risks`
- Shows: Risk ID, Category, Probability, Impact, Score, Status
- Color-coded by severity (High=Red, Medium=Yellow, Low=Green)

### 3. Security Checklist Tab
- Displays HIPAA compliance & security status
- Renders markdown from `/api/governance/security`
- Shows checklist items grouped by category
- Progress bars for completion percentage

### 4. Ownership Tab
- Displays agent ownership configuration
- Parses YAML from `/api/governance/ownership`
- Shows what each agent owns, can read, cannot touch
- Highlights protected resources

### 5. Versions Tab
- Displays API contract versions
- Parses YAML from `/api/governance/contracts`
- Shows: Module, Backend Version, Frontend Expected, Status
- Alerts if versions don't match (drift detection)

### 6. Sync Tab
- Displays sync check results
- Fetches from `/api/governance/sync-status`
- Shows: Passed/Failed status, Output, Errors
- Refresh button to re-run sync check

## Architecture

### Components

```
frontend/
├── app/
│   └── dashboard/
│       └── governance/
│           └── page.tsx              # Main dashboard page
├── components/
│   ├── dashboard/
│   │   └── governance/
│   │       ├── change-dashboard-table.tsx
│   │       ├── risk-register-table.tsx
│   │       ├── security-checklist-table.tsx
│   │       ├── ownership-summary.tsx
│   │       ├── version-summary.tsx
│   │       └── sync-status-panel.tsx
│   └── ui/                           # shadcn/ui components
└── hooks/
    └── use-governance.ts             # API hooks
```

### Data Flow

1. **User visits** `/dashboard/governance`
2. **Dashboard page** renders tabbed interface
3. **Tab components** fetch data using TanStack Query hooks
4. **API hooks** (`use-governance.ts`) call backend endpoints
5. **Backend** (`backend/app/routers/governance.py`) returns data
6. **Components** render markdown (for text) or structured data (for YAML)
7. **User interacts** with tabs, refresh buttons, etc.

## API Integration

### Backend Endpoints

All endpoints are consumed from `http://localhost:8000/api/governance`:

- `GET /api/governance` - All governance data
- `GET /api/governance/changes` - Change dashboard (markdown)
- `GET /api/governance/risks` - Risk register (markdown)
- `GET /api/governance/security` - Security checklist (markdown)
- `GET /api/governance/ownership` - Agent ownership (YAML)
- `GET /api/governance/contracts` - API contract versions (YAML)
- `GET /api/governance/sync-status` - Run sync checker

### Data Types

See `frontend/hooks/use-governance.ts` for TypeScript interfaces:

- `GovernanceData` - All governance data structure
- `SyncStatus` - Sync check results

## Styling

- **Framework**: Tailwind CSS
- **Components**: shadcn/ui (Radix UI primitives)
- **Theme**: Custom theme with design tokens
- **Responsive**: Mobile-first approach (mobile → tablet → desktop)

### Colors

- **High risk/errors**: `text-red-600 bg-red-50`
- **Medium risk/warnings**: `text-yellow-600 bg-yellow-50`
- **Low risk/success**: `text-green-600 bg-green-50`
- **Info**: `text-blue-600 bg-blue-50`

## Accessibility

All components meet WCAG 2.1 AA standards:

- ✅ ARIA labels for all interactive elements
- ✅ Keyboard navigation support
- ✅ Focus states visible
- ✅ Color contrast compliant
- ✅ Screen reader friendly

## Testing

### Manual Testing Checklist

- [x] Dashboard accessible at `/dashboard/governance`
- [x] All 6 tabs render correctly
- [x] Data fetched from backend API
- [x] Markdown content displays properly
- [x] YAML data parsed and displayed
- [x] Loading states work
- [x] Error states work
- [x] Responsive design (mobile, tablet, desktop tested)
- [x] Accessibility (keyboard navigation, ARIA labels)
- [x] No console errors

### Component Tests (Planned)

- [ ] ChangeDashboardTable component tests
- [ ] RiskRegisterTable component tests
- [ ] SecurityChecklistTable component tests
- [ ] OwnershipSummary component tests
- [ ] VersionSummary component tests
- [ ] SyncStatusPanel component tests

## Dependencies

### Production

- `next` - Next.js 15 framework
- `react` - React 19
- `react-dom` - React DOM
- `@tanstack/react-query` - Server state management
- `react-markdown` - Markdown rendering
- `remark-gfm` - GitHub Flavored Markdown
- `@radix-ui/react-tabs` - Tab primitives
- `lucide-react` - Icons
- `tailwind-merge` - Class merging utility
- `clsx` - Conditional class names

### Development

- `typescript` - TypeScript compiler
- `tailwindcss` - Tailwind CSS
- `postcss` - PostCSS
- `autoprefixer` - Autoprefixer
- `eslint` - ESLint

## Future Enhancements

1. **Real-time Updates**: WebSocket connection for live updates
2. **Filtering**: Filter changes by agent, module, date
3. **Export**: Export data as CSV/PDF
4. **Search**: Search across all governance documents
5. **Notifications**: Alert when risks or sync failures detected
6. **Analytics**: Charts showing trends over time

## Known Issues

None currently.

## Related Documentation

- [Backend API](../backend/MODULE-README.md) - Governance API documentation
- [Phase Plan](../../../docs/planning/08-PHASE-PLAN.md) - Implementation roadmap
- [Cursor AI Config](../../../.ai/agents/cursor-ai-config.md) - Agent configuration

---

**Last Updated**: 2025-11-04  
**Maintained By**: Cursor AI
