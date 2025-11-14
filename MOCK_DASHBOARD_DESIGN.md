# Mock Dashboard Design Documentation
**Session:** MOCK-DASH-001
**Date:** 2025-11-12
**Agent:** Claude Code (Frontend/Design)
**Status:** In Progress

---

## Tech Stack Verification ✓

### Frontend Stack (CONFIRMED INSTALLED)
- **Next.js**: v14.2.0 ✓
- **React**: v18.2.0 ✓
- **TypeScript**: v5.3.3 ✓
- **Tailwind CSS**: v3.4.1 ✓
- **shadcn/ui Components**: ✓ (via Radix UI)
- **Storybook**: v10.0.6 ✓ (scripts: `npm run storybook`)
- **TanStack Query**: v5.56.0 ✓
- **Recharts**: v3.3.0 ✓ (for data visualization)
- **React Big Calendar**: v1.19.4 ✓ (for calendar views)
- **Vitest**: v1.2.0 ✓ (for TDD)

### Backend Stack (CONFIRMED INSTALLED)
- **FastAPI**: v0.104.1 ✓
- **SQLAlchemy**: v2.0.23 ✓
- **PostgreSQL**: psycopg2-binary v2.9.9 ✓
- **Pydantic**: v2.5.0 ✓
- **Alembic**: v1.12.1 ✓ (migrations)

---

## Data Schema Analysis

### Core Entities

#### 1. **User** (PHI - HIPAA Protected)
```typescript
interface User {
  id: UUID
  email: string
  npi_encrypted: Binary  // National Provider Identifier
  ssn_encrypted: Binary  // Social Security Number
  first_name: string
  last_name: string
  role: 'provider' | 'admin' | 'delegate'
  is_active: boolean
  is_verified: boolean
  created_at: DateTime
  updated_at: DateTime
  last_login: DateTime
  user_metadata: JSONB
}
```

**Key Metrics for Dashboards:**
- Total users count
- Active vs inactive users
- Role distribution (provider/admin/delegate)
- Recent registrations (last 7/30/90 days)
- Last login activity

---

#### 2. **License** (Multi-State Medical Licenses)
```typescript
interface License {
  id: UUID
  user_id: UUID
  state: string  // 2-letter code (CA, TX, NY, etc.)
  license_number: string
  license_type: 'MD' | 'DO' | 'NP' | 'PA'
  issue_date: Date
  expiration_date: Date
  status: 'active' | 'expired' | 'inactive' | 'suspended'
  renewal_cycle_months: number
  created_at: DateTime
  updated_at: DateTime
  license_metadata: JSONB
}
```

**Key Metrics for Dashboards:**
- Total licenses by state (geographic distribution)
- Licenses expiring in 30/60/90 days
- License status breakdown (active/expired/suspended)
- License type distribution (MD/DO/NP/PA)
- Average licenses per provider
- States with most activity

---

#### 3. **Document** (Uploaded Credentials)
```typescript
enum DocumentType {
  STATE_LICENSE = 'state_license',
  BOARD_CERTIFICATION = 'board_certification',
  CME = 'cme',
  DEA = 'dea',
  CONTROLLED_SUBSTANCE = 'controlled_substance',
  DRIVERS_LICENSE = 'drivers_license',
  DIPLOMA = 'diploma',
  OTHER = 'other'
}

enum DocumentStatus {
  UPLOADED = 'uploaded',
  PARSING = 'parsing',
  PARSED = 'parsed',
  REVIEW = 'review',
  APPROVED = 'approved',
  REJECTED = 'rejected',
  ERROR = 'error'
}

interface Document {
  id: UUID
  user_id: UUID
  document_type: DocumentType
  document_status: DocumentStatus
  original_filename: string
  stored_filename: string
  file_path: string
  file_size_bytes: number
  mime_type: string
  extracted_data: JSONB  // AI-parsed data
  confidence_score: number  // 0.0-1.0
  parsing_method: string
  uploaded_by_name: string
  uploaded_at: DateTime
  parsed_at: DateTime
  reviewed_at: DateTime
  created_at: DateTime
  updated_at: DateTime
  document_metadata: JSONB
}
```

**Key Metrics for Dashboards:**
- Total documents uploaded
- Documents by type (state_license, cme, dea, etc.)
- Document status pipeline (uploaded → parsed → approved)
- AI confidence scores (average, distribution)
- Documents needing review
- Upload trends (daily/weekly/monthly)
- Parsing success rate
- Processing time metrics

---

#### 4. **CMEActivity** (Continuing Medical Education)
```typescript
interface CMEActivity {
  id: UUID
  user_id: UUID
  title: string
  provider: string  // CME provider name
  activity_type: string  // Course, Conference, Self-Study
  category: string  // Clinical, Ethics, Pain Management
  credits: number  // CME hours earned
  completion_date: Date
  state: string | null  // State-specific CME
  certificate_url: string | null
  notes: string | null
  created_at: DateTime
  updated_at: DateTime
  cme_metadata: JSONB
  state_requirement_topic_ids: JSONB
  compliance_last_checked: DateTime
  compliance_status: 'pending' | 'valid' | 'expired' | 'needs_review'
}
```

**Key Metrics for Dashboards:**
- Total CME credits earned (all users, per user)
- CME credits by category (Clinical, Ethics, etc.)
- CME credits by state
- Credits earned over time (trend)
- Top CME providers
- Compliance status breakdown
- Credits expiring soon
- Average credits per provider
- Activities completed this year vs last year

---

#### 5. **CME Requirements** (State-Specific Rules)

##### StateCMEBaseRequirement
```typescript
interface StateCMEBaseRequirement {
  id: UUID
  state_code: string  // "CA-M", "TX", "NY-M"
  state_name: string
  board_type: 'MEDICAL' | 'OSTEOPATHIC' | 'COMBINED'
  provider_type: 'MD' | 'DO' | 'BOTH'
  substantial_cme_required: boolean
  cme_equivalent_accepted: boolean
  total_hours_required: number
  renewal_period_months: number  // 12, 24, 36, 48
  hours_per_year_equivalent: number
  min_category1_hours: number | null
  category1_percentage: number | null
  max_category2_hours: number | null
  rollover_allowed: boolean
  max_rollover_hours: number | null
  accreditation_required: string
  effective_date: Date
  last_updated: Date
  statute_citation: string
  board_guidance_url: string
  notes: string
}
```

##### ContentSpecificCME
```typescript
interface ContentSpecificCME {
  id: UUID
  requirement_id: string  // "AL-MD-OPIOID-001"
  state_code: string
  board_type: string
  provider_type: string
  topic_category: string  // OPIOID_PRESCRIBING, MEDICAL_ETHICS, etc.
  topic_subcategory: string | null
  hours_required: number
  requirement_type: 'ONE_TIME' | 'PER_RENEWAL' | 'PER_YEAR' | 'EVERY_N_YEARS'
  frequency_months: number | null
  frequency_description: string
  conditional: boolean
  condition_type: string | null  // DEA_REGISTRATION, SPECIALTY, etc.
  condition_description: string
  applies_to_new_licensees: boolean
  new_licensee_timeframe: number | null
  effective_date: Date
  statute_citation: string
  notes: string
}
```

**Key Metrics for Dashboards:**
- States with most stringent requirements
- Average hours required by state
- States requiring special topics (opioid, ethics)
- Renewal cycle distribution (1yr, 2yr, 3yr)
- States accepting CME equivalents
- Content-specific requirements by topic

---

## Recommended Mock Dashboards

### Dashboard 1: **Provider Overview Dashboard**
**Target Users:** Providers (physicians managing their own credentials)
**Purpose:** Personal credential status at-a-glance

**Mock Data Requirements:**
- 1 provider user
- 2-3 licenses (multiple states)
- 50-100 CME activities
- 10-20 documents uploaded
- Mix of document statuses

**Widgets:**
1. **Credential Status Cards** (4 cards)
   - Licenses Active: 3
   - Licenses Expiring Soon: 1 (within 60 days)
   - CME Credits This Year: 45.5 hrs
   - Documents Pending Review: 2

2. **License Expiration Timeline** (horizontal timeline)
   - Visual timeline showing licenses with expiration dates
   - Color-coded by urgency (green > 90 days, yellow 30-90 days, red < 30 days)

3. **CME Progress by State** (donut charts)
   - CA: 25/50 hrs (50%)
   - TX: 20/30 hrs (67%)
   - NY: 15/40 hrs (38%)

4. **Recent Activity Feed**
   - Document uploaded: DEA Certificate (2 days ago)
   - CME Activity completed: Opioid Prescribing (5 days ago)
   - License renewed: California (14 days ago)

5. **Upcoming Deadlines** (list with countdown)
   - Texas License Renewal: 45 days
   - California CME Compliance: 120 days
   - DEA Registration Renewal: 180 days

---

### Dashboard 2: **Admin/Delegate Dashboard**
**Target Users:** Admins and delegates managing multiple providers
**Purpose:** Portfolio-level oversight and compliance management

**Mock Data Requirements:**
- 20-50 provider users
- 100-150 licenses across all states
- 500-1000 CME activities
- 200-500 documents

**Widgets:**
1. **Portfolio Summary Cards** (5 cards)
   - Total Providers: 42
   - Active Licenses: 127
   - Licenses Expiring (60 days): 8
   - Documents Pending: 15
   - Compliance Alerts: 3

2. **License Distribution Map** (US choropleth map)
   - Heat map showing licenses by state
   - Hover: State name + license count

3. **Compliance Risk Matrix** (table/list)
   - Provider | State | Issue | Days Until Expiration | Action
   - Dr. Smith | CA | CME Deficit (5 hrs) | 45 | View Details
   - Dr. Jones | TX | License Expiring | 30 | Renew Now

4. **CME Trends** (line chart - last 12 months)
   - Total credits earned per month
   - Compare to requirements baseline

5. **Document Processing Pipeline** (funnel chart)
   - Uploaded: 245
   - Parsing: 12
   - Review: 28
   - Approved: 205
   - Average processing time: 2.3 days

6. **Top States by Activity** (bar chart)
   - California: 45 licenses
   - Texas: 38 licenses
   - New York: 32 licenses
   - Florida: 28 licenses
   - Pennsylvania: 22 licenses

---

### Dashboard 3: **Compliance Dashboard**
**Target Users:** Both providers and admins
**Purpose:** Deep dive into CME compliance and requirements

**Mock Data Requirements:**
- CME activities with diverse categories
- State requirements for 5-10 states
- Content-specific requirements (opioid, ethics, etc.)

**Widgets:**
1. **Compliance Score** (large gauge/radial chart)
   - Overall: 85% compliant
   - Breakdown by state

2. **CME Categories Breakdown** (stacked bar chart)
   - Clinical: 120 hrs
   - Ethics: 15 hrs
   - Opioid Prescribing: 8 hrs
   - Pain Management: 12 hrs
   - Cultural Competency: 5 hrs

3. **State Requirements vs Earned** (comparison table)
   | State | Required | Earned | Gap | Status |
   |-------|----------|--------|-----|--------|
   | CA    | 50 hrs   | 48 hrs | -2  | ⚠️ Deficit |
   | TX    | 24 hrs   | 28 hrs | +4  | ✅ Complete |
   | NY    | 50 hrs   | 45 hrs | -5  | ⚠️ Deficit |

4. **Content-Specific Requirements** (checklist)
   - ✅ Opioid Prescribing (CA): 8/4 hrs
   - ✅ Medical Ethics (TX): 3/2 hrs
   - ❌ Pain Management (NY): 0/3 hrs NEEDED

5. **CME Activity Timeline** (calendar view)
   - Shows completed activities on calendar
   - Highlights requirement deadlines

---

### Dashboard 4: **Document Management Dashboard**
**Target Users:** Admins and providers uploading credentials
**Purpose:** Track document upload and AI parsing performance

**Mock Data Requirements:**
- 100-200 documents
- Mix of document types
- Various processing statuses
- AI confidence scores

**Widgets:**
1. **Document Summary Cards**
   - Total Uploaded: 187
   - Pending Review: 12
   - AI Confidence High (>0.9): 156
   - Parsing Errors: 3

2. **Document Type Distribution** (pie chart)
   - State Licenses: 45 (24%)
   - CME Certificates: 78 (42%)
   - DEA Registrations: 28 (15%)
   - Board Certifications: 22 (12%)
   - Other: 14 (7%)

3. **Processing Status Pipeline** (horizontal bar/funnel)
   - Uploaded → Parsing → Parsed → Review → Approved
   - With counts at each stage

4. **AI Parsing Performance** (metrics + histogram)
   - Average Confidence: 0.87
   - Success Rate: 95.7%
   - Distribution of confidence scores (histogram)

5. **Recent Uploads** (table)
   | Filename | Type | Status | Confidence | Uploaded | Actions |
   |----------|------|--------|------------|----------|---------|
   | dea_cert.pdf | DEA | Parsed | 0.95 | 2h ago | Review |
   | cme_2024.pdf | CME | Review | 0.82 | 5h ago | Approve |

6. **Upload Trends** (area chart - last 30 days)
   - Daily upload volume

---

### Dashboard 5: **Analytics & Insights Dashboard**
**Target Users:** Admins and system administrators
**Purpose:** System-level metrics and business intelligence

**Mock Data Requirements:**
- Historical data (6-12 months)
- User activity logs
- System performance metrics

**Widgets:**
1. **System Health Cards**
   - Total Users: 127
   - Active This Month: 98 (77%)
   - Documents Processed: 1,247
   - Avg Processing Time: 2.1s

2. **User Growth** (line chart - 12 months)
   - New registrations over time
   - Active users over time

3. **Engagement Metrics** (bar chart)
   - Logins per week
   - Documents uploaded per week
   - CME activities added per week

4. **State Activity Heatmap** (calendar heatmap)
   - Shows activity intensity by day over past year

5. **Provider Demographics** (pie charts)
   - License Type: MD (65%), DO (25%), NP (8%), PA (2%)
   - Role: Provider (85%), Admin (10%), Delegate (5%)

6. **Top Performers** (leaderboard)
   - Providers with most CME credits
   - Most active document uploaders
   - States with best compliance rates

---

## Mock Data Specifications

### User Mock Data (Provider Dashboard)
```typescript
const mockProviderUser = {
  id: "550e8400-e29b-41d4-a716-446655440000",
  email: "dr.smith@example.com",
  first_name: "John",
  last_name: "Smith",
  role: "provider",
  npi_decrypted: "1234567890",
  is_active: true,
  is_verified: true,
  created_at: "2023-01-15T10:30:00Z",
  last_login: "2025-11-11T14:22:00Z"
}
```

### License Mock Data
```typescript
const mockLicenses = [
  {
    id: "license-001",
    user_id: "550e8400-e29b-41d4-a716-446655440000",
    state: "CA",
    license_number: "A123456",
    license_type: "MD",
    issue_date: "2020-03-15",
    expiration_date: "2026-03-15",
    status: "active",
    renewal_cycle_months: 24
  },
  {
    id: "license-002",
    user_id: "550e8400-e29b-41d4-a716-446655440000",
    state: "TX",
    license_number: "TX98765",
    license_type: "MD",
    issue_date: "2021-06-01",
    expiration_date: "2026-01-20",  // Expiring soon!
    status: "active",
    renewal_cycle_months: 12
  },
  {
    id: "license-003",
    user_id: "550e8400-e29b-41d4-a716-446655440000",
    state: "NY",
    license_number: "NY54321",
    license_type: "MD",
    issue_date: "2019-09-10",
    expiration_date: "2027-09-10",
    status: "active",
    renewal_cycle_months: 36
  }
]
```

### CME Activities Mock Data (50 activities)
```typescript
const cmeCategories = [
  'Clinical Practice',
  'Medical Ethics',
  'Opioid Prescribing',
  'Pain Management',
  'Cultural Competency',
  'End of Life Care',
  'Infection Control',
  'Patient Safety'
]

const cmeProviders = [
  'American Medical Association',
  'Johns Hopkins Medicine',
  'Mayo Clinic',
  'Cleveland Clinic',
  'Stanford Medicine',
  'Harvard Medical School'
]

// Generate 50 activities over past 2 years
const mockCMEActivities = generateCMEActivities({
  count: 50,
  dateRange: { start: '2023-01-01', end: '2025-11-12' },
  categories: cmeCategories,
  providers: cmeProviders,
  creditsRange: { min: 0.5, max: 8.0 }
})
```

### Document Mock Data (20 documents)
```typescript
const mockDocuments = [
  {
    id: "doc-001",
    user_id: "550e8400-e29b-41d4-a716-446655440000",
    document_type: "dea",
    document_status: "parsed",
    original_filename: "DEA_Certificate_2024.pdf",
    confidence_score: 0.95,
    uploaded_at: "2025-11-10T09:15:00Z",
    parsed_at: "2025-11-10T09:15:32Z"
  },
  {
    id: "doc-002",
    user_id: "550e8400-e29b-41d4-a716-446655440000",
    document_type: "cme",
    document_status: "review",
    original_filename: "CME_Opioid_Training.pdf",
    confidence_score: 0.82,
    uploaded_at: "2025-11-09T14:30:00Z",
    parsed_at: "2025-11-09T14:30:18Z"
  }
  // ... 18 more
]
```

---

## Implementation Plan

### Phase 1: Mock Data Layer (TDD)
1. Create test file: `frontend/lib/__tests__/mock-data.test.ts`
2. Write tests for mock data generators (RED)
3. Implement mock data generators (GREEN)
4. Refactor and optimize (REFACTOR)

### Phase 2: Storybook Stories
1. Create story: `frontend/stories/dashboards/ProviderOverview.stories.tsx`
2. Create story: `frontend/stories/dashboards/AdminDashboard.stories.tsx`
3. Create story: `frontend/stories/dashboards/ComplianceDashboard.stories.tsx`
4. Create story: `frontend/stories/dashboards/DocumentManagement.stories.tsx`
5. Create story: `frontend/stories/dashboards/Analytics.stories.tsx`

### Phase 3: Dashboard Components
1. Build dashboard layouts with mock data
2. Test in Storybook environment
3. Iterate on designs
4. Share with stakeholders

### Phase 4: Integration
1. Create feature flag for mock mode
2. Wire dashboards to real API
3. Compare mock vs real data
4. Adjust as needed

---

## Next Steps

1. ✅ Tech stack verified
2. ✅ Data schema documented
3. ✅ Dashboard designs recommended
4. ⏳ Write TDD tests for mock data generators
5. ⏳ Implement mock data generators
6. ⏳ Create Storybook stories
7. ⏳ Build dashboard components

---

**Session End Time:** TBD
**Git Commit:** 114d926c0cb9bfe5a6729b02f296c7d21a97a365
