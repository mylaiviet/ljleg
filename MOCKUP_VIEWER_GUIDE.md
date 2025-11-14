# Dashboard Mockup Viewer Guide

## 🎯 Quick Start

### View the HTML Mockup
Simply open **`DASHBOARD_MOCKUP.html`** in your browser:
- **Windows**: Double-click the file in File Explorer
- **Mac/Linux**: Double-click or drag to browser
- **Direct path**: `file:///c:/credentialmate/DASHBOARD_MOCKUP.html`

### What You'll See

The mockup shows the **complete redesigned License Management dashboard** with:

1. **Executive Summary** - Portfolio health score with status
2. **Stats Grid** - Quick metrics (Total, Active, Expiring Soon, States)
3. **Renewal Timeline** - Next 12 months of expirations with urgency indicators
4. **Portfolio Cards** - Visual cards with color-coded urgency
5. **View Toggle** - Switch between portfolio (cards) and table views

---

## 📊 Design Highlights

### Health Score Section
- Large percentage display (87% in mockup)
- Color-coded status: Green (Excellent) / Yellow (Good) / Red (Needs Attention)
- Health bar showing overall portfolio compliance

### Stats Grid
Shows at-a-glance metrics:
- **Total Licenses** (3)
- **Active** (2 - green)
- **Expiring Soon** (1 - yellow)
- **States Licensed** (3)

### Renewal Timeline
Chronologically sorted list showing:
- **Critical** (🔴 red) - < 30 days until expiration
  - TX License: 35 days remaining (Jan 20, 2026)
- **Good** (🟢 green) - > 90 days until expiration
  - CA License: 16 months remaining (Mar 15, 2026)
  - NY License: 20 months remaining (Sep 10, 2027)

Visual timeline line connects items for better scanning.

### Portfolio Cards

Three example cards demonstrating different urgency levels:

#### Card 1: Good Status (🟢 Green)
```
┌─ CA - MD License ────────────────┐
│ License #: A123456               │
│                                  │
│ Expiration Date: Mar 15, 2026    │
│ ✅ 16 months remaining           │
│                                  │
│ Issue Date: Mar 15, 2020         │
│ Renewal Cycle: 24 months         │
│                                  │
│ [Edit] [Delete]                  │
└──────────────────────────────────┘
```

#### Card 2: Warning Status (🟡 Yellow)
```
┌─ TX - MD License (EXPIRING SOON) ──┐
│ License #: TX98765                  │
│                                     │
│ Expiration Date: Jan 20, 2026      │
│ ⏰ 35 days remaining                │
│                                     │
│ Issue Date: Jun 01, 2021           │
│ Renewal Cycle: 12 months           │
│                                     │
│ [Set Reminder] [Edit] [Delete]     │
└─────────────────────────────────────┘
```

#### Card 3: Good Status (🟢 Green - for NY)
```
┌─ NY - MD License ────────────────┐
│ License #: NY54321               │
│                                  │
│ Expiration Date: Sep 10, 2027    │
│ ✅ 20 months remaining           │
│                                  │
│ Issue Date: Sep 10, 2019         │
│ Renewal Cycle: 36 months         │
│                                  │
│ [Details] [Edit] [Delete]        │
└──────────────────────────────────┘
```

---

## 🎨 Color Coding System

### Urgency Indicators
| Status | Color | Icon | Condition |
|--------|-------|------|-----------|
| **Critical** | 🔴 Red (#ef4444) | ⚠️ | < 30 days until expiration |
| **Warning** | 🟡 Yellow (#eab308) | ⏰ | 30-90 days until expiration |
| **Good** | 🟢 Green (#22c55e) | ✅ | > 90 days until expiration |

### Visual Elements
- **Card borders**: Left border matches urgency color
- **Card background**: Subtle tint of urgency color
- **Status badge**: Color-coded pill badge
- **Action buttons**: Primary action color matches urgency level

---

## 📱 Responsive Design

The mockup demonstrates responsive behavior:

### Desktop (1200px+)
- Portfolio grid: 3 columns
- Full button labels visible
- Side-by-side health score layout

### Tablet (768px - 1199px)
- Portfolio grid: 2 columns
- Full button labels visible

### Mobile (< 768px)
- Portfolio grid: 1 column (full width)
- Stacked layout
- Buttons become full-width
- Abbreviated labels

**Try resizing your browser to see responsive behavior!**

---

## 🔄 Comparison: Before vs After

### BEFORE (Old Design)
```
┌─ License Management ──────────────────┐
│ Manage licenses across all states    │
│                                       │
├─ Stats Cards (4 cards) ───────────────┤
│ Total | Active | Expiring Soon | Exp  │
│   3   |   2    |       1       |  0   │
│                                       │
├─ Filters (State, Status) ─────────────┤
│ [State dropdown] [Status dropdown]    │
│                                       │
├─ License Table ───────────────────────┤
│ State | Lic# | Type | Issue | Exp | St│
│ CA    | A123 | MD   | ...  | ... | Ac│
│ TX    | TX98 | MD   | ...  | ... | Ac│
│ NY    | NY54 | MD   | ...  | ... | Ac│
└───────────────────────────────────────┘
```

### AFTER (New Design)
```
┌─ License Management ──────────────────┐
│ Manage licenses across all states    │
│                                       │
├─ Health Score Card ───────────────────┤
│ 87% EXCELLENT                         │
│ [■■■■■■■■░]                          │
│                                       │
├─ Stats Grid (4 cards) ────────────────┤
│ Total | Active | Expiring | States    │
│   3   |   2    |    1     |    3      │
│                                       │
├─ Renewal Timeline ────────────────────┤
│ • TX (URGENT) 35d remaining           │
│ • CA (OK) 16 months remaining         │
│ • NY (OK) 20 months remaining         │
│                                       │
├─ [Portfolio View] [Table View] ───────┤
│                                       │
├─ Portfolio Cards ──────────────────────┤
│ ┌─────────────┐ ┌─────────────┐      │
│ │ 🟢 CA       │ │ 🟡 TX       │      │
│ │ 16 months   │ │ 35 days     │      │
│ │ [Edit]      │ │ [RENEW]     │      │
│ └─────────────┘ └─────────────┘      │
│                                       │
│ ┌─────────────┐                      │
│ │ 🟢 NY       │                      │
│ │ 20 months   │                      │
│ │ [Details]   │                      │
│ └─────────────┘                      │
│                                       │
└───────────────────────────────────────┘
```

---

## ✨ Key Improvements

### 1. **Urgency First**
- Color-coded status immediately visible
- Critical licenses stand out with red background
- Quick visual scanning without reading text

### 2. **Better Metrics**
- Health score gives overall portfolio picture
- Timeline shows renewal schedule at a glance
- Stats cards provide quick context

### 3. **Improved Mobile UX**
- Cards stack nicely on small screens
- No horizontal scrolling needed
- Touch-friendly button sizes

### 4. **Action-Oriented**
- "Renew Now" button only appears for urgent items
- Clear call-to-action on each card
- Secondary actions (Edit, Delete) less prominent

### 5. **Better Scanning**
- Visual hierarchy with size, color, icons
- Cards make it easy to compare licenses
- Timeline shows what's coming next

---

## 🧪 Testing Checklist

When viewing the mockup, check:

- [ ] Health score displays correctly (87% green)
- [ ] Stats grid shows correct numbers
- [ ] Timeline items appear in chronological order
- [ ] Card colors match urgency levels (red/yellow/green)
- [ ] Responsive: Resize browser to see card grid change
- [ ] All buttons are clickable (mock alerts)
- [ ] Dark mode colors look good (if using dark browser theme)

---

## 📋 Next: Test in Development

### 1. Start the Dev Server
```bash
cd frontend
npm run dev
```

### 2. Navigate to Dashboard
Open browser and go to: `http://localhost:3000/dashboard/licenses`

### 3. Test Features
- [ ] Executive Summary renders correctly
- [ ] Timeline shows your actual licenses (if any)
- [ ] Portfolio cards display with proper styling
- [ ] View toggle switches between portfolio and table
- [ ] Filters still work (state, status)
- [ ] Add/Edit/Delete dialogs open
- [ ] Dark mode toggle works
- [ ] Test on mobile device (responsive)

### 4. View Storybook Components
```bash
npm run storybook
```
Then navigate to `Dashboards > Components > License > Portfolio Card`

---

## 💡 Design Notes

### Color Palette Used
- **Critical (Red)**: #ef4444, #fef2f2, #991b1b
- **Warning (Yellow)**: #eab308, #fefce8, #92400e
- **Good (Green)**: #22c55e, #f0fdf4, #065f46
- **Neutral (Gray)**: #666, #999, #d1d5db

### Typography
- **Headers**: 18-24px, Font-weight 600
- **Body**: 14-16px, Font-weight 400
- **Labels**: 12-13px, Font-weight 500

### Spacing
- **Section gaps**: 20-30px
- **Card padding**: 16px
- **Grid gaps**: 16-20px

---

## 📞 Questions or Feedback?

If you notice any discrepancies or have suggestions:
1. Check the React components in `frontend/components/licenses/`
2. Review Storybook stories in `frontend/stories/components/LicensePortfolio.stories.tsx`
3. Compare with the actual app at `http://localhost:3000/dashboard/licenses`

---

**Happy testing! 🚀**
