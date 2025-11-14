# Governance System Quick Start Guide

**⏱️ Time to Complete:** 10 minutes
**Prerequisites:** Python 3.10+, credctl.py installed

---

## 🔒 Automated Enforcement (NEW!)

The governance system now includes **automated enforcement** through Claude Code hooks:

**What's Automated:**
- ✅ **SessionStart Hook**: Reminds you to run `/start` before any work
- ✅ **UserPromptSubmit Hook**: Blocks work prompts if no active session exists
- ✅ **SessionEnd Hook**: Reminds you to run `/end` when closing session
- ✅ **PreToolUse Hook**: Blocks file edits (Edit/Write) without active session
- ✅ **Pre-Commit Hook**: Prevents git commits without active session

**What This Means:**
- You **can't forget** to start sessions - the system will remind you
- You **can't accidentally** work without tracking - prompts will be blocked
- You **can't commit** without a session - git hook enforces it

**Read-Only Queries Allowed**: Short questions and read-only exploration don't require a session.

**See**: [GOVERNANCE_GAP_ISSUE_034.md](GOVERNANCE_GAP_ISSUE_034.md) for full details on automated enforcement.

---

## 🚀 Getting Started in 5 Steps

### Step 1: Verify Installation (30 seconds)

```bash
python scripts/credctl.py --help
```

**Expected Output:** Should show 15 commands including tracker, compliance, risk, metrics

---

### Step 2: Start Your First Session (1 minute)

```bash
python scripts/credctl.py session start \
  --type Development \
  --agent "Your Name or AI Tool" \
  --summary "Learning the governance system"
```

**Expected Output:**
```
✓ Session started successfully
Session ID: 20251110-180000
Type: Development
Agent: Your Name or AI Tool
```

**💡 Save this Session ID!** You'll need it later.

---

### Step 3: Create a Tracker (2 minutes)

```bash
python scripts/credctl.py tracker create \
  --type Feature \
  --title "Test Feature Implementation" \
  --description "Testing the governance tracker system" \
  --priority Medium \
  --session-id 20251110-180000 \
  --owner "Your Name"
```

**Expected Output:**
```
✓ Tracker created successfully
Tracker ID: TRK-18000001
Type: Feature
Priority: Medium
Title: Test Feature Implementation
```

**💡 Save this Tracker ID!**

---

### Step 4: Test and Complete Tracker (3 minutes)

```bash
# First, record test results
python scripts/credctl.py tracker test \
  --tracker-id TRK-18000001 \
  --tested-by "Human" \
  --result Pass \
  --notes "Manual testing completed successfully"

# Link to compliance (optional)
python scripts/credctl.py tracker link-compliance \
  --tracker-id TRK-18000001 \
  --compliance-id CMP-001

# Complete the tracker
python scripts/credctl.py tracker complete \
  --tracker-id TRK-18000001 \
  --notes "First tracker completed!"
```

**Expected Output:**
```
✓ Test recorded successfully
✓ Compliance linkage created
✓ Tracker marked as complete
```

---

### Step 5: View Results and End Session (3 minutes)

```bash
# View your tracker
python scripts/credctl.py tracker list --limit 5

# Check compliance coverage
python scripts/credctl.py compliance coverage

# Generate metrics
python scripts/credctl.py metrics generate --period weekly

# End your session
python scripts/credctl.py session end \
  --session-id 20251110-180000 \
  --summary "Successfully completed governance quickstart" \
  --status Complete
```

---

## 📊 What You Just Accomplished

✅ Started a tracked session
✅ Created a work tracker
✅ Recorded QA test validation
✅ Linked to compliance requirement
✅ Completed a full tracker lifecycle
✅ Generated metrics report
✅ Ended session with audit trail

**All actions are now recorded in CSV files for HIPAA audit compliance!**

---

## 🎯 Common Use Cases

### Use Case 1: Daily Development Session

```bash
# Morning: Start session
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code" \
  --summary "Implementing user authentication"

# During work: Create tracker
python scripts/credctl.py tracker create \
  --type Feature \
  --title "User Authentication API" \
  --priority Critical \
  --session-id <SESSION_ID>

# After testing: Record results
python scripts/credctl.py tracker test \
  --tracker-id <TRACKER_ID> \
  --tested-by "AI" \
  --result Pass

# End of day: Complete and end
python scripts/credctl.py tracker complete --tracker-id <TRACKER_ID>
python scripts/credctl.py session end --session-id <SESSION_ID> --status Complete
```

---

### Use Case 2: Weekly Compliance Review

```bash
# Check compliance coverage
python scripts/credctl.py compliance coverage

# Review risks
python scripts/credctl.py risk summary

# Generate weekly metrics
python scripts/credctl.py metrics generate --period weekly

# Export audit bundle
python scripts/credctl.py docs export --scope week --format zip
```

---

### Use Case 3: Adding a Security Risk

```bash
# Add new risk
python scripts/credctl.py risk add \
  --title "SQL Injection Vulnerability" \
  --description "Unvalidated user input in search query" \
  --category Security \
  --likelihood High \
  --impact Critical \
  --owner "Security Team" \
  --mitigation "Implement parameterized queries and input validation"

# Later: Update risk status
python scripts/credctl.py risk update \
  --risk-id RISK-006 \
  --status Mitigated \
  --notes "Parameterized queries implemented, security audit passed"
```

---

## 🔍 Where is Everything Stored?

| Data Type | File Location |
|-----------|--------------|
| Sessions | `.orchestration/SESSIONS.csv` |
| Tasks | `.orchestration/PROJECT_PLAN.csv` |
| Trackers | `.orchestration/TRACKERS.csv` |
| Compliance | `.orchestration/COMPLIANCE.csv` |
| Risks | `.orchestration/RISK_REGISTER.csv` |
| Metrics | `.orchestration/METRICS_HISTORY.csv` |
| Changes (Audit) | `.orchestration/CHANGES_LOG.csv` |
| Knowledge Base | `.orchestration/KNOWLEDGE_BASE.csv` |

**All CSV files are Git-versioned for complete audit trail!**

---

## 📊 Using the Dashboard

The governance system includes an interactive HTML dashboard that visualizes all your orchestration data.

### Generating the Dashboard

```bash
# Generate dashboard from CSV data
npm run dashboard

# Or use Python directly
python scripts/generate-dashboard.ts
```

**Output:** `dashboard.html` (open in any browser)

### Dashboard Features

1. **Overview Metrics**
   - Active sessions count
   - Total tasks (with progress breakdown)
   - Active issues count
   - Task completion rates

2. **Sessions Panel**
   - View all sessions with status indicators
   - Click any session to see detailed drill-down:
     - Session metadata (ID, agent, duration)
     - Tasks completed count
     - Issues created count
     - Git commit range
   - **VSCode Integration**: Click 📝 to open session in VSCode
   - **CSV Viewer**: Click 👁 to view CSV data inline

3. **DASH Tasks Progress**
   - Real-time progress tracking for Dashboard Enhancement Initiative
   - 46 total tasks with visual progress bars
   - Status indicators: ✅ Completed, 🟡 In Progress, ⬜ Planned
   - Dependencies and priority levels shown

4. **Issues Tracking**
   - All issues with severity indicators
   - Status tracking (New, In Progress, Resolved)
   - Session linkage for full audit trail

5. **Search Functionality**
   - Real-time fuzzy search across all tables
   - Search by Session ID, Task ID, Issue ID
   - Search by status, agent, or description text

### Deep Link Features

**VSCode Protocol Links:**
- Every CSV row has a 📝 button to open that row in VSCode
- Direct navigation to specific line numbers in CSV files
- Example: `vscode://file/c:/credentialmate/.orchestration/SESSIONS.csv:5`

**CSV Viewer:**
- Click 👁 buttons to view CSV contents inline
- Modal overlay with formatted table display
- Navigate without leaving the dashboard

### Auto-Regeneration

The dashboard automatically regenerates when orchestration CSV files change:

```bash
# After any git commit that modifies CSV files:
# 1. Post-commit hook detects CSV changes
# 2. Dashboard regeneration triggered (with 60-second debounce)
# 3. New dashboard.html generated automatically
```

**Manual Regeneration:**
```bash
npm run dashboard
```

### Dashboard Best Practices

1. **Keep Browser Tab Open**: Refresh to see latest data after commits
2. **Use VSCode Links**: Quick navigation to edit CSV data
3. **Search Before Creating**: Check for duplicate tasks/issues
4. **Monitor Progress**: Track task completion rates
5. **Review Active Sessions**: Ensure only one active session at a time

### Dashboard Metrics Explained

| Metric | Description | Formula |
|--------|-------------|---------|
| Task Completion Rate | % of tasks completed | `(Completed / Total) * 100` |
| Active Sessions | Sessions with "In Progress" status | Count of active sessions |
| Total Issues | All issues across all sessions | Sum of all rows in ISSUES_LOG.csv |
| DASH Progress | Dashboard initiative completion | `(Completed DASH tasks / 46) * 100` |

---

## 🛠️ Daily Automation Setup

### Automated Metrics Recording

**Linux/Mac (cron):**
```bash
# Edit crontab
crontab -e

# Add daily metrics at midnight
0 0 * * * cd /path/to/credentialmate && python scripts/credctl.py metrics record
```

**Windows (Task Scheduler):**
1. Open Task Scheduler
2. Create Basic Task
3. Trigger: Daily at 12:00 AM
4. Action: Start a program
5. Program: `python`
6. Arguments: `C:\credentialmate\scripts\credctl.py metrics record`
7. Start in: `C:\credentialmate`

---

## 🚨 Troubleshooting

### Error: "Tracker has not passed testing"

**Problem:** Trying to complete tracker without test validation

**Solution:**
```bash
python scripts/credctl.py tracker test \
  --tracker-id <TRACKER_ID> \
  --tested-by "AI or Human" \
  --result Pass
```

---

### Error: "Compliance ID not found"

**Problem:** Linking to non-existent compliance requirement

**Solution:** List available compliance IDs first
```bash
python scripts/credctl.py compliance list
```

---

### Error: CSV validation failed

**Problem:** Invalid data in CSV files

**Solution:**
```bash
python scripts/credctl.py validate all
```

---

## 📚 Next Steps

1. **Generate Your Dashboard:** `npm run dashboard` and open `dashboard.html`
2. **Read Full Documentation:** [GOVERNANCE_README.md](GOVERNANCE_README.md)
3. **Explore Workflows:** See detailed workflows in documentation
4. **Set Up Automation:** Configure daily metrics recording
5. **Create Pre-Commit Hook:** Validate CSV before commits
6. **Export First Audit Bundle:** Weekly compliance export

---

## 🎓 Pro Tips

**Tip 1:** Use JSON output for scripting
```bash
python scripts/credctl.py tracker list --json > trackers.json
```

**Tip 2:** Filter by status
```bash
python scripts/credctl.py tracker list --status Tested
python scripts/credctl.py risk list --severity Critical
```

**Tip 3:** Link multiple trackers to compliance
```bash
# Repeat for each tracker
python scripts/credctl.py tracker link-compliance \
  --tracker-id TRK-XXX \
  --compliance-id CMP-007
```

**Tip 4:** Check compliance coverage before releases
```bash
python scripts/credctl.py compliance coverage
# Target: ≥80% coverage
```

**Tip 5:** Export metrics for dashboards
```bash
python scripts/credctl.py metrics dashboard --export-json --output dashboard.json
# Import into Streamlit, Grafana, or custom dashboards
```

---

## ✅ Checklist: Are You Governance-Ready?

- [ ] Can start/end sessions successfully
- [ ] Can create trackers with test validation
- [ ] Can link trackers to compliance requirements
- [ ] Can add and update risks
- [ ] Can generate metrics reports
- [ ] Can generate and view dashboard
- [ ] Understand CSV file locations
- [ ] Know how to use VSCode deep links in dashboard
- [ ] Know how to export audit bundles
- [ ] Have daily metrics automation set up

**All checked?** You're ready for production governance! 🎉

---

## 🆘 Need Help?

- **Documentation:** [GOVERNANCE_README.md](GOVERNANCE_README.md)
- **System Index:** [TRACKING_SYSTEM_INDEX.md](TRACKING_SYSTEM_INDEX.md)
- **Command Help:** `python scripts/credctl.py <command> --help`

---

*Generated by CredentialMate Governance System v2.0*
