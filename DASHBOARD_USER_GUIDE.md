# Dashboard User Guide

**Version:** 2.0
**Last Updated:** 2025-11-10
**Component:** CredentialMate Governance Dashboard

---

## Table of Contents

1. [Overview](#overview)
2. [Getting Started](#getting-started)
3. [Dashboard Components](#dashboard-components)
4. [Features Deep Dive](#features-deep-dive)
5. [VSCode Integration](#vscode-integration)
6. [Search and Filtering](#search-and-filtering)
7. [Auto-Regeneration](#auto-regeneration)
8. [Troubleshooting](#troubleshooting)
9. [Advanced Usage](#advanced-usage)
10. [FAQ](#faq)

---

## Overview

The CredentialMate Governance Dashboard is an interactive, standalone HTML dashboard that provides real-time visualization of your project's orchestration data. It reads from CSV files in the `.orchestration/` directory and presents comprehensive metrics, session tracking, task progress, and issue management in a clean, searchable interface.

### Key Features

- **Real-Time Data**: Reflects current state of all CSV files
- **Interactive Drill-Down**: Click sessions to view detailed information
- **VSCode Integration**: Deep links to open files directly in your IDE
- **Search Functionality**: Fuzzy search across all data tables
- **CSV Viewer**: View CSV data inline without leaving the dashboard
- **Responsive Design**: Works on desktop and tablet browsers
- **Offline-Ready**: Standalone HTML file, no server required

### Technology Stack

- **Frontend**: Tailwind CSS for styling
- **Charts**: Chart.js for visualizations
- **Search**: Fuse.js for fuzzy search
- **Generator**: TypeScript script (scripts/generate-dashboard.ts)

---

## Getting Started

### Prerequisites

- Node.js 18+ and npm installed
- CSV files in `.orchestration/` directory
- Git repository (for commit tracking)

### Generate the Dashboard

```bash
# From project root
npm run dashboard

# Output
[OK] Dashboard generated: dashboard.html (215360 bytes)
```

### Open the Dashboard

**Option 1: Double-click**
- Navigate to project root
- Double-click `dashboard.html`
- Opens in default browser

**Option 2: Command Line**
```bash
# Windows
start dashboard.html

# macOS
open dashboard.html

# Linux
xdg-open dashboard.html
```

**Option 3: VSCode**
```bash
# Install Live Server extension
# Right-click dashboard.html
# Select "Open with Live Server"
```

---

## Dashboard Components

### 1. Overview Panel (Top Section)

Displays high-level metrics in card format:

| Metric | Description | Color Coding |
|--------|-------------|--------------|
| **Active Sessions** | Sessions with "In Progress" status | Orange if > 1, Green if 1, Gray if 0 |
| **Total Tasks** | All tasks in PROJECT_PLAN.csv | Blue background |
| **Active Issues** | Issues not yet resolved | Red background |
| **Task Completion** | Percentage of completed tasks | Green if ≥80%, Yellow if 50-79%, Red if <50% |

**Formula:**
```
Task Completion % = (Completed Tasks / Total Tasks) * 100
```

### 2. Sessions Panel

**Location:** Center-left section

**Features:**
- Table of all sessions, newest first
- Columns: Session ID, Status, Agent, Tasks, Issues, Commits
- Click any row to view session drill-down modal
- Status colors:
  - 🟢 Green: Completed
  - 🟡 Orange: In Progress
  - ⚪ Gray: Paused
  - 🔴 Red: Cancelled

**Drill-Down Modal:**
Clicking a session opens a modal with:
- Session metadata (ID, agent, start/end times)
- Duration calculation
- Tasks completed count
- Issues created count
- Git commit range (start → end)
- Session outcome and notes

### 3. DASH Tasks Progress Panel

**Location:** Center-right section

**Features:**
- Visual progress tracking for Dashboard Enhancement Initiative
- 46 total tasks broken down by status
- Progress bars show completion percentage
- Table view with:
  - Task ID (e.g., DASH-029H)
  - Task name and description
  - Status with emoji indicators
  - Priority level (🔴 Critical, 🟡 High, 🟢 Medium, ⚪ Low)
  - Dependencies

**Progress Calculation:**
```
DASH Progress % = (Completed DASH Tasks / 46) * 100
```

### 4. Issues Panel

**Location:** Bottom section

**Features:**
- All issues from ISSUES_LOG.csv
- Sortable columns
- Severity indicators:
  - 🔴 Critical
  - 🟡 High
  - 🟠 Medium
  - ⚪ Low
- Status tracking (New, In Progress, Resolved)
- Session linkage for audit trail

---

## Features Deep Dive

### Session Drill-Down

**Trigger:** Click any row in the Sessions table

**Modal Contents:**

1. **Session Metadata**
   ```
   Session ID: 20251110-180000
   Agent: Claude Code (Sonnet 4.5)
   Type: Development
   Status: In Progress
   ```

2. **Time Tracking**
   ```
   Started: 2025-11-10T18:00:00Z (6:00 PM CST)
   Ended: 2025-11-11T02:00:00Z (8:00 AM CST next day)
   Duration: 8.0 hours
   ```

3. **Activity Counters**
   ```
   Tasks Completed: 10
   Issues Created: 3
   ```

4. **Git Commit Range**
   ```
   Start Commit: abc1234
   End Commit: def5678
   View Range: [Link to GitHub compare]
   ```

5. **Session Outcome**
   ```
   Outcome: All dashboard tasks completed successfully
   Notes: Implemented TDD for all automation features
   Tags: dashboard, automation, tdd
   ```

**Closing the Modal:**
- Click the ✕ button
- Click outside the modal area
- Press ESC key (planned feature)

### Task Progress Visualization

The DASH Tasks panel includes:

1. **Overall Progress Bar**
   - Visual representation of completion
   - Color changes based on percentage:
     - 0-25%: Red
     - 26-50%: Orange
     - 51-75%: Yellow
     - 76-100%: Green

2. **Status Breakdown**
   ```
   ✅ Completed: 29 tasks
   🟡 In Progress: 1 task
   ⬜ Planned: 16 tasks
   ```

3. **Dependency Tracking**
   - Each task shows dependencies (e.g., "DASH-024")
   - Helps identify blockers
   - Plan work order effectively

---

## VSCode Integration

### Deep Link Protocol

The dashboard uses the VSCode URI protocol for IDE integration:

**Format:**
```
vscode://file/<absolute-path>:<line-number>
```

**Example:**
```
vscode://file/c:/credentialmate/.orchestration/SESSIONS.csv:5
```

This opens SESSIONS.csv at line 5 in VSCode.

### Using VSCode Links

**Step 1: Enable VSCode Protocol Handler**
- Install VSCode (1.70+)
- Protocol handler registered automatically on install
- No additional configuration needed

**Step 2: Click 📝 Buttons**
- Every session, task, and issue has a 📝 button
- Clicking opens the corresponding CSV file at the exact row
- Edit data directly in VSCode
- Save and commit changes

**Step 3: Regenerate Dashboard**
- After editing CSV files
- Run `npm run dashboard` to update
- Refresh browser to see changes

### VSCode Link Locations

| Component | Link Location | Opens |
|-----------|--------------|-------|
| Sessions Table | 📝 next to Session ID | SESSIONS.csv at session row |
| Tasks Table | 📝 next to Task ID | PROJECT_PLAN.csv at task row |
| Issues Table | 📝 next to Issue ID | ISSUES_LOG.csv at issue row |

### Troubleshooting VSCode Links

**Problem:** Clicking 📝 does nothing

**Solutions:**
1. Install VSCode if not already installed
2. Ensure VSCode is in system PATH
3. On Windows: Reinstall VSCode with "Register Code as editor" option
4. On macOS: Run `code --install` from terminal
5. On Linux: Verify `~/.local/share/applications/code.desktop` exists

---

## Search and Filtering

### Global Search Box

**Location:** Top-right of dashboard

**Features:**
- Real-time fuzzy search using Fuse.js
- Searches across all tables simultaneously
- Highlights matching results
- Case-insensitive

### Search Targets

The search indexes the following fields:

**Sessions:**
- Session ID
- Agent name
- Status
- Outcome

**Tasks:**
- Task ID
- Task name
- Description
- Status
- Agent

**Issues:**
- Issue ID
- Title
- Description
- Severity
- Status

### Search Examples

```
# Find all Claude Code sessions
Search: "claude code"

# Find all critical tasks
Search: "critical"

# Find specific session
Search: "20251110"

# Find TDD-related work
Search: "tdd"

# Find all completed items
Search: "completed"
```

### Search Results

- Matching rows highlighted in yellow
- Non-matching rows dimmed
- Results update in real-time as you type
- Clear search (✕) to reset

---

## CSV Viewer Integration

### Using the CSV Viewer

**Step 1: Click 👁 Button**
- Available next to every 📝 button
- Opens CSV viewer modal

**Step 2: View CSV Data**
- Modal displays CSV file name
- Shows formatted table
- Includes all columns and rows
- Scrollable for large files

**Step 3: Close Viewer**
- Click ✕ button
- Click outside modal area

### CSV Viewer Limitations

**Current Version (Static Dashboard):**
- Shows informational message
- Directs users to use 📝 VSCode links instead
- Static HTML cannot fetch CSV files from filesystem

**Future Enhancement (Server Mode):**
- Full CSV rendering in modal
- Sortable columns
- Row filtering
- Cell editing (stretch goal)

---

## Auto-Regeneration

### How It Works

The dashboard automatically regenerates when CSV files change:

**Flow:**
1. You commit changes to any CSV file in `.orchestration/`
2. Git post-commit hook (`scripts/hooks/enhanced_post_commit.py`) runs
3. Hook detects CSV file modifications
4. Triggers `npm run dashboard` (with 60-second debounce)
5. New `dashboard.html` generated
6. Refresh browser to see updates

### Debounce Mechanism

**Purpose:** Prevent spam regeneration during rapid commits

**Settings:**
- Debounce period: 60 seconds
- Timestamp file: `.orchestration/.dashboard_regen_timestamp`
- Check: Compare current time vs last regeneration

**Logic:**
```python
time_since_last = current_time - last_regen_time
if time_since_last >= 60:
    regenerate_dashboard()
else:
    skip_regeneration()
```

### Manual Regeneration

**When to Use:**
- After bulk CSV edits
- To bypass debounce period
- To troubleshoot display issues

**Command:**
```bash
npm run dashboard
```

**Output:**
```
[DASHBOARD] Loading CSV files...
[OK] Loaded 18 sessions, 122 tasks, 0 trackers, 24 issues
[CALC] Metrics calculated
[OK] Dashboard generated: dashboard.html (215360 bytes)
```

### Disabling Auto-Regeneration

**Option 1: Skip Dashboard Trigger**
Edit `scripts/hooks/enhanced_post_commit.py`:
```python
# Line 143: Comment out CSV check
# csv_files = [f for f in files if '.orchestration' in f and f.endswith('.csv')]
csv_files = []  # Disable auto-regen
```

**Option 2: Increase Debounce**
Edit `scripts/core/dashboard_regen.py`:
```python
# Line 8: Change debounce period
DEBOUNCE_SECONDS = 300  # 5 minutes instead of 60 seconds
```

---

## Troubleshooting

### Dashboard Not Generating

**Symptom:** `npm run dashboard` fails

**Diagnosis:**
```bash
# Check if TypeScript files exist
ls scripts/generate-dashboard.ts

# Check if CSV files exist
ls .orchestration/*.csv

# Check Node modules installed
ls node_modules/@types/node
```

**Solutions:**
1. Run `npm install` to install dependencies
2. Verify CSV files exist in `.orchestration/`
3. Check for syntax errors in CSV files

### Dashboard Shows No Data

**Symptom:** Dashboard loads but shows 0 sessions/tasks

**Diagnosis:**
```bash
# Verify CSV files have data
wc -l .orchestration/SESSIONS.csv
head -5 .orchestration/SESSIONS.csv
```

**Solutions:**
1. Ensure CSV files have headers + data rows
2. Check CSV encoding (must be UTF-8)
3. Verify no CSV corruption (open in Excel/VSCode)

### VSCode Links Not Working

**Symptom:** Clicking 📝 does nothing

**Diagnosis:**
1. Check VSCode installed: `code --version`
2. Check protocol handler: Look for "vscode://" in dashboard HTML

**Solutions:**
- See [VSCode Integration > Troubleshooting](#troubleshooting-vscode-links)

### Search Not Working

**Symptom:** Typing in search box shows no results

**Diagnosis:**
```bash
# Check browser console for errors (F12)
# Look for Fuse.js errors
```

**Solutions:**
1. Verify Fuse.js loaded (check browser network tab)
2. Clear browser cache and reload
3. Regenerate dashboard: `npm run dashboard`

### Dashboard Performance Issues

**Symptom:** Dashboard slow to load or interact

**Causes:**
- Too many sessions/tasks/issues (>1000 rows)
- Large CSV files (>10 MB)
- Old browser version

**Solutions:**
1. Archive old sessions to separate CSV file
2. Paginate data (future enhancement)
3. Use modern browser (Chrome 90+, Firefox 88+, Safari 14+)

---

## Advanced Usage

### Embedding Dashboard in Documentation

```html
<!-- Embed in docs website -->
<iframe src="dashboard.html" width="100%" height="800px"></iframe>
```

### Exporting Dashboard Data

```javascript
// Extract data from dashboard (open browser console)
const sessions = JSON.parse(document.querySelector('#sessionsData').textContent);
console.log(sessions);

// Save to file
const dataStr = JSON.stringify(sessions, null, 2);
const blob = new Blob([dataStr], {type: 'application/json'});
const url = URL.createObjectURL(blob);
// Download link would be created here
```

### Custom Dashboard Modifications

**Location:** `scripts/generate-dashboard.ts`

**Common Customizations:**

1. **Change Color Scheme**
```typescript
// Line 50-60: Modify Tailwind classes
const primaryColor = 'blue'; // Change to 'purple', 'green', etc.
```

2. **Add New Metrics**
```typescript
// Line 200: Add custom metric calculation
const customMetric = sessions.filter(s => s.CustomField === 'value').length;
```

3. **Modify Table Columns**
```typescript
// Line 450: Add/remove columns in sessions table
<th>Your Custom Column</th>
```

### Integrating with CI/CD

**GitHub Actions Example:**
```yaml
name: Generate Dashboard

on:
  push:
    paths:
      - '.orchestration/*.csv'

jobs:
  dashboard:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
      - run: npm install
      - run: npm run dashboard
      - uses: actions/upload-artifact@v3
        with:
          name: dashboard
          path: dashboard.html
```

---

## FAQ

### Q: Can I host the dashboard on a web server?

**A:** Yes! The dashboard is a standalone HTML file. Simply copy `dashboard.html` to your web server:

```bash
# Example: AWS S3
aws s3 cp dashboard.html s3://your-bucket/dashboard.html --acl public-read

# Example: GitHub Pages
git checkout gh-pages
cp dashboard.html index.html
git commit -m "Update dashboard"
git push
```

### Q: How often should I regenerate the dashboard?

**A:** The dashboard auto-regenerates after CSV commits (with 60-second debounce). Manual regeneration is only needed for troubleshooting or after bulk edits outside of git commits.

### Q: Can I customize the dashboard appearance?

**A:** Yes! Edit `scripts/generate-dashboard.ts`. The dashboard uses Tailwind CSS classes, so you can modify colors, spacing, and layout. After changes, run `npm run dashboard` to regenerate.

### Q: Does the dashboard work offline?

**A:** Yes! The dashboard is a self-contained HTML file with embedded JavaScript and CSS (via CDN). It works offline except for:
- Chart.js (CDN)
- Tailwind CSS (CDN)
- Fuse.js (CDN)

To make fully offline, download these libraries and embed them.

### Q: Can I filter the dashboard to show only my sessions?

**A:** Currently, use the search box to filter by your agent name. Dedicated filtering UI is planned for v3.0.

### Q: How do I export dashboard data to Excel?

**A:** The dashboard reads from CSV files, which Excel can open directly:

```bash
# Open in Excel
start .orchestration/SESSIONS.csv
```

Alternatively, use the CSV viewer in the dashboard to copy data.

### Q: Can multiple people use the dashboard simultaneously?

**A:** Yes, if hosted on a web server. Each person sees the same data since it's generated from shared CSV files. For real-time updates, each person should refresh their browser after CSV changes.

### Q: What browsers are supported?

**A:**
- ✅ Chrome 90+ (recommended)
- ✅ Firefox 88+
- ✅ Safari 14+
- ✅ Edge 90+
- ⚠️ IE 11 (not supported)

### Q: How do I reset the dashboard?

**A:** Regenerate from scratch:

```bash
# Delete existing dashboard
rm dashboard.html

# Regenerate
npm run dashboard
```

### Q: Can I use the dashboard with non-CSV data sources?

**A:** Not directly. The dashboard generator expects CSV files in `.orchestration/`. To use other data sources:

1. Convert to CSV format
2. Place in `.orchestration/` directory
3. Run `npm run dashboard`

Alternatively, modify `scripts/generate-dashboard.ts` to read from your data source (requires TypeScript knowledge).

---

## Appendix

### Dashboard File Structure

```
credentialmate/
├── dashboard.html              # Generated dashboard (215 KB)
├── scripts/
│   └── generate-dashboard.ts   # Dashboard generator (900 lines)
├── .orchestration/
│   ├── SESSIONS.csv            # Session data
│   ├── PROJECT_PLAN.csv        # Task data
│   ├── ISSUES_LOG.csv          # Issue data
│   ├── KNOWLEDGE_BASE.csv      # KB articles
│   └── CHANGES_LOG.csv         # Commit audit trail
└── tests/
    ├── dashboard-generator.test.ts   # Generator tests
    └── dashboard-deep-links.test.ts  # Deep links tests
```

### Dashboard Metrics Formulas

| Metric | Formula | Example |
|--------|---------|---------|
| Task Completion Rate | `(Completed / Total) * 100` | `(29 / 46) * 100 = 63%` |
| Active Sessions | `COUNT(Status='In Progress')` | `1` |
| Session Duration | `End_DateTime - Start_DateTime` | `8.0 hours` |
| DASH Progress | `(Completed DASH / 46) * 100` | `(29 / 46) * 100 = 63%` |
| Issues Active | `COUNT(Status != 'Resolved')` | `12` |

### Related Documentation

- [GOVERNANCE_QUICKSTART.md](GOVERNANCE_QUICKSTART.md) - Quick start guide
- [GOVERNANCE_README.md](GOVERNANCE_README.md) - Full governance system documentation
- [TRACKING_SYSTEM_INDEX.md](TRACKING_SYSTEM_INDEX.md) - CSV file schemas

### Support

For issues or questions:
1. Check this guide's [Troubleshooting](#troubleshooting) section
2. Review [FAQ](#faq)
3. Check project issues on GitHub
4. Open a new issue with dashboard logs

---

*Dashboard User Guide v2.0 - Generated by CredentialMate Governance System*
