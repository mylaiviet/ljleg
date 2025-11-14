# Dashboard Components Guide

**Created:** 2025-11-12
**Author:** Claude Code
**Session:** MOCK-DASH-001

---

## 🎯 Overview

All the dashboards you're viewing in Storybook are built from **reusable React components** that can be mixed, matched, and rearranged to create any dashboard layout you need!

---

## 📦 Reusable Components

### 1. **MetricCard** - Summary Metrics
**Location:** `frontend/components/dashboard/MetricCard.tsx`

Displays a single metric with optional icon, hover tooltip, and click handler.

```tsx
import { MetricCard } from '@/components/dashboard/MetricCard'

<MetricCard
  title="Active Licenses"
  value={5}
  subtitle="across 5 states"
  icon="📜"
  color="green"
  tooltip={<div>Hover details here</div>}
  onClick={() => alert('Clicked!')}
/>
```

**Props:**
- `title` - Card title
- `value` - Main metric (string or number)
- `subtitle` - Optional subtitle text
- `icon` - Optional emoji or icon
- `color` - Color theme: `green`, `yellow`, `blue`, `purple`, `red`, `gray`
- `tooltip` - React node to show on hover
- `onClick` - Click handler function

---

### 2. **LicenseCard** - License Display
**Location:** `frontend/components/dashboard/LicenseCard.tsx`

Displays a license with color-coded urgency and expandable details.

```tsx
import { LicenseCard } from '@/components/dashboard/LicenseCard'

<LicenseCard
  state="CA"
  licenseType="MD"
  licenseNumber="A123456"
  expirationDate={new Date('2026-03-15')}
  status="active"
  expandedContent={<div>CME requirements here</div>}
  onClick={() => console.log('License clicked')}
/>
```

**Props:**
- `state` - 2-letter state code
- `licenseType` - MD, DO, NP, PA
- `licenseNumber` - License number
- `expirationDate` - JavaScript Date object
- `status` - `active`, `expired`, `inactive`, `suspended`
- `expandedContent` - React node to show when expanded
- `onClick` - Click handler

**Features:**
- Automatic color coding based on expiration date:
  - 🟢 Green: > 90 days
  - 🟡 Yellow: 30-90 days
  - 🔴 Red: < 30 days
- Click to expand/collapse details
- Hover effects

---

### 3. **CMEActivityList** - CME Activity Feed
**Location:** `frontend/components/dashboard/CMEActivityList.tsx`

Displays a list of CME activities with total credits.

```tsx
import { CMEActivityList } from '@/components/dashboard/CMEActivityList'

<CMEActivityList
  activities={cmeActivities}
  showState={true}
  maxItems={10}
  onActivityClick={(activity) => console.log(activity)}
/>
```

**Props:**
- `activities` - Array of CMEActivity objects
- `showState` - Whether to show state badges (default: true)
- `maxItems` - Maximum items to display (optional)
- `onActivityClick` - Handler when activity is clicked

**Features:**
- Automatic total credits calculation
- Sorted by completion date (newest first)
- Click handler for each activity
- Shows "+ X more" indicator if truncated

---

### 4. **FilterBar** - Advanced Filtering
**Location:** `frontend/components/dashboard/FilterBar.tsx`

Provides search and filter controls.

```tsx
import { FilterBar } from '@/components/dashboard/FilterBar'

<FilterBar
  searchQuery={searchQuery}
  onSearchChange={setSearchQuery}
  filters={[
    {
      label: 'State',
      value: selectedState,
      options: [
        { label: 'All States', value: 'all' },
        { label: 'California', value: 'CA' },
      ],
      onChange: setSelectedState
    }
  ]}
  activeFiltersCount={2}
  onClearFilters={() => {/* clear all */}}
/>
```

**Props:**
- `searchQuery` - Current search string
- `onSearchChange` - Search change handler
- `filters` - Array of filter configurations
- `activeFiltersCount` - Number of active filters
- `onClearFilters` - Handler to clear all filters

---

## 🎨 Alternative Dashboard Layouts

All available in Storybook: **Dashboards → Alternative Layouts**

### Layout 1: Compact Single Column
**Best for:** Mobile, narrow screens, focused workflow

```tsx
<div className="max-w-2xl mx-auto">
  {/* 2-column metric cards */}
  <div className="grid grid-cols-2 gap-3">
    <MetricCard ... />
    <MetricCard ... />
  </div>

  {/* Full-width licenses */}
  <div>
    {licenses.map(l => <LicenseCard ... />)}
  </div>

  {/* CME list */}
  <CMEActivityList activities={cmeActivities} maxItems={5} />
</div>
```

### Layout 2: Wide Horizontal
**Best for:** Large monitors, executive dashboards

```tsx
<div>
  {/* Full-width colored header bar */}
  <div className="bg-gradient-to-r from-blue-600 to-blue-800">
    <div className="grid grid-cols-3">
      {/* Big metrics here */}
    </div>
  </div>

  {/* 2-column content */}
  <div className="grid grid-cols-2">
    <div>{/* Licenses */}</div>
    <div>{/* CME Activities */}</div>
  </div>
</div>
```

### Layout 3: Equal Grid Cards
**Best for:** Modern, Pinterest-style, visual emphasis

```tsx
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
  {/* All cards same size */}
  <MetricCard ... />
  <MetricCard ... />
  <LicenseCard ... />
  <LicenseCard ... />
  {/* Span multiple columns for larger items */}
  <div className="md:col-span-2">
    <CMEActivityList ... />
  </div>
</div>
```

### Layout 4: Sidebar Navigation
**Best for:** Complex workflows, heavy filtering

```tsx
<div className="flex">
  {/* Fixed sidebar */}
  <div className="w-80">
    {/* Navigation by state, category, etc. */}
  </div>

  {/* Scrollable content */}
  <div className="flex-1">
    {/* Metrics, licenses, CME */}
  </div>
</div>
```

---

## 🔧 How to Create Your Own Layout

### Step 1: Import Components
```tsx
import { MetricCard } from '@/components/dashboard/MetricCard'
import { LicenseCard } from '@/components/dashboard/LicenseCard'
import { CMEActivityList } from '@/components/dashboard/CMEActivityList'
import { FilterBar } from '@/components/dashboard/FilterBar'
```

### Step 2: Get Your Data
```tsx
import { generateProviderDashboardData } from '@/lib/mock-data'

const data = generateProviderDashboardData()
// or fetch from real API:
// const data = await fetch('/api/dashboard').then(r => r.json())
```

### Step 3: Arrange Components
```tsx
function MyCustomDashboard() {
  return (
    <div className="p-8">
      {/* Your custom layout */}
      <div className="grid grid-cols-3 gap-4">
        <MetricCard title="Licenses" value={data.licenses.length} />
        <MetricCard title="CME Credits" value={totalCredits} />
        <MetricCard title="Documents" value={data.documents.length} />
      </div>

      <div className="mt-6">
        {data.licenses.map(license => (
          <LicenseCard key={license.id} {...license} />
        ))}
      </div>
    </div>
  )
}
```

---

## 🎯 Common Patterns

### Pattern 1: Filtered Metrics
```tsx
const filteredLicenses = licenses.filter(l => l.state === selectedState)
const activeLicenses = filteredLicenses.filter(l => l.status === 'active')

<MetricCard
  title="Active Licenses"
  value={activeLicenses.length}
  subtitle={`in ${selectedState}`}
/>
```

### Pattern 2: Hover Tooltip with Details
```tsx
<MetricCard
  title="CME Credits"
  value={totalCredits}
  tooltip={
    <div>
      {cmeByState.map(state => (
        <div key={state.state}>
          {state.state}: {state.credits} credits
        </div>
      ))}
    </div>
  }
/>
```

### Pattern 3: Expandable License Details
```tsx
<LicenseCard
  {...license}
  expandedContent={
    <div className="grid grid-cols-2 gap-4">
      <div>
        <h3>CME Status</h3>
        <p>Required: {requirement.required} hrs</p>
        <p>Earned: {earned} hrs</p>
      </div>
      <div>
        <h3>Special Requirements</h3>
        {requirements.map(r => <div>{r.topic}</div>)}
      </div>
    </div>
  }
/>
```

### Pattern 4: Click to Filter
```tsx
<MetricCard
  title="Active Licenses"
  value={activeLicenses.length}
  onClick={() => {
    setFilteredView('licenses')
    setLicenseStatusFilter('active')
  }}
/>
```

---

## 🚀 Next Steps

### 1. **Mix and Match**
Take any components and create your own layout in `app/dashboard/page.tsx`:

```tsx
import { MetricCard, LicenseCard } from '@/components/dashboard'

export default function DashboardPage() {
  // Your custom arrangement
  return <div>...</div>
}
```

### 2. **Add Custom Components**
Create new components following the same pattern:

```tsx
// components/dashboard/MyNewWidget.tsx
export function MyNewWidget({ data }) {
  return (
    <div className="bg-white rounded-lg shadow p-6">
      {/* Your custom widget */}
    </div>
  )
}
```

### 3. **Integrate with Real API**
Replace mock data with actual API calls:

```tsx
const { data, isLoading } = useQuery({
  queryKey: ['dashboard'],
  queryFn: () => fetch('/api/dashboard').then(r => r.json())
})

if (isLoading) return <Spinner />
return <MetricCard title="Licenses" value={data.licenses.length} />
```

### 4. **Add State Management**
Use React state for filters:

```tsx
const [selectedState, setSelectedState] = useState('all')
const [dateRange, setDateRange] = useState('thisYear')

const filteredActivities = useMemo(() => {
  return cmeActivities.filter(a => {
    if (selectedState !== 'all' && a.state !== selectedState) return false
    // ... more filters
    return true
  })
}, [cmeActivities, selectedState, dateRange])
```

---

## 📚 Component API Reference

### MetricCard Props
| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `title` | `string` | required | Card title |
| `value` | `string \| number` | required | Main metric value |
| `subtitle` | `string` | optional | Subtitle text |
| `icon` | `string` | optional | Emoji or icon |
| `color` | `'green' \| 'yellow' \| 'blue' \| 'purple' \| 'red' \| 'gray'` | `'blue'` | Color theme |
| `tooltip` | `ReactNode` | optional | Hover tooltip content |
| `onClick` | `() => void` | optional | Click handler |

### LicenseCard Props
| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `state` | `string` | required | 2-letter state code |
| `licenseType` | `string` | required | MD, DO, NP, PA |
| `licenseNumber` | `string` | required | License number |
| `expirationDate` | `Date` | required | Expiration date |
| `status` | `'active' \| 'expired' \| 'inactive' \| 'suspended'` | required | Status |
| `expandedContent` | `ReactNode` | optional | Content when expanded |
| `onClick` | `() => void` | optional | Click handler |

### CMEActivityList Props
| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `activities` | `MockCMEActivity[]` | required | Array of activities |
| `showState` | `boolean` | `true` | Show state badges |
| `maxItems` | `number` | optional | Limit displayed items |
| `onActivityClick` | `(activity) => void` | optional | Click handler |

---

## 💡 Tips

1. **Start with existing layouts** - Copy a layout from Alternative Layouts and modify it
2. **Use Tailwind classes** - All components use Tailwind CSS for styling
3. **Add animations** - Use CSS transitions for smooth interactions
4. **Test responsiveness** - Use `grid-cols-1 md:grid-cols-2 lg:grid-cols-4` patterns
5. **Keep components small** - Each component should do one thing well

---

## 🎉 Examples in Storybook

View all these examples live in Storybook:

- **Dashboards → Provider Overview** - Original full dashboard
- **Dashboards → Provider Overview (Interactive)** - With hover tooltips
- **Dashboards → Provider Overview (With Filters)** - With filtering
- **Dashboards → Provider Overview (Complete)** - Everything combined
- **Dashboards → Alternative Layouts** - 4 different arrangements

---

**Questions?** Check the Storybook docs or ask for help!
