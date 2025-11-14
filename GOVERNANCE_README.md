# KareMatch AI Coding Governance System

**Version:** 2.0 (Enhanced)
**Last Updated:** 2025-11-10
**Status:** Production-Ready with 92% TDD Coverage

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Command Reference](#command-reference)
4. [Workflows](#workflows)
5. [CSV Schema Reference](#csv-schema-reference)
6. [Compliance & Risk Management](#compliance--risk-management)
7. [Metrics & Observability](#metrics--observability)
8. [Best Practices](#best-practices)

---

## Overview

The KareMatch AI Coding Governance System provides **automated, traceable, and audit-ready** governance for multi-agent AI development with human oversight. Built on a **CSV-first architecture**, it ensures:

- ✅ **Single Source of Truth** - All project state in version-controlled CSV files
- ✅ **Complete Audit Trail** - HIPAA-compliant change logging
- ✅ **Real-time Observability** - Live metrics and dashboards
- ✅ **Automated QA** - Test validation before tracker completion
- ✅ **Compliance Ready** - HIPAA/SOC2 requirement tracking
- ✅ **Risk Management** - Automated risk register with severity calculation

### Key Statistics

- **77 Tasks** tracked in PROJECT_PLAN.csv (18.2% complete)
- **17 Sessions** tracked in SESSIONS.csv
- **42 Knowledge Entries** in KNOWLEDGE_BASE.csv
- **100+ Audit Trail Entries** in CHANGES_LOG.csv
- **12 Compliance Requirements** pre-loaded (HIPAA/SOC2)
- **5 Identified Risks** in RISK_REGISTER.csv

---

## Architecture

### Core Components

```
credctl.py (CLI Entry Point)
    ├── session      - Session management (start, end, list, info)
    ├── task         - Task logging and management
    ├── issue        - Issue tracking
    ├── knowledge    - Knowledge base operations
    ├── validate     - CSV validation
    ├── audit        - Security audits
    ├── health       - System health
    ├── report       - Report generation
    ├── executive    - Executive reporting
    │
    ├── tracker      - 🆕 Tracker management with QA validation
    ├── compliance   - 🆕 Compliance requirement management
    ├── risk         - 🆕 Risk register and tracking
    ├── metrics      - 🆕 Metrics generation and observability
    └── docs         - 🆕 Documentation sync and export
```

### CSV Data Model

```
FIX-AND-FEATURE-TRACKER.csv (Release tracking)
    ↓
PROJECT_PLAN.csv (77 tasks)
    ↓
TRACKERS.csv (Work trackers with QA validation)
    ↓ ↓ ↓
    ├─→ COMPLIANCE.csv (12 requirements)
    ├─→ RISK_REGISTER.csv (5 risks)
    └─→ SESSIONS.csv (17 sessions)
            ↓
        ISSUES_LOG.csv + CHANGES_LOG.csv
            ↓
        KNOWLEDGE_BASE.csv (42 entries)
            ↓
        METRICS_HISTORY.csv (project health)
```

---

## Command Reference

### Session Management

```bash
# Start a new tracked session
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code (Backend)" \
  --summary "Implementing S3 storage integration"

# End session
python scripts/credctl.py session end \
  --session-id 20251110-120000 \
  --summary "S3 storage complete, 27 tests passing" \
  --status Complete

# List recent sessions
python scripts/credctl.py session list --limit 10

# View session details
python scripts/credctl.py session info 20251110-120000
```

### Tracker Management (🆕 Enhanced)

```bash
# Create a new tracker
python scripts/credctl.py tracker create \
  --type Feature \
  --title "Implement S3 storage for documents" \
  --description "Add S3 integration with HIPAA-compliant encryption" \
  --priority Critical \
  --session-id 20251110-120000 \
  --task-ids DOC-001 \
  --owner "Claude Code"

# Record test validation (REQUIRED before completion)
python scripts/credctl.py tracker test \
  --tracker-id TRK-001 \
  --tested-by "Claude Code AI" \
  --result Pass \
  --notes "70/70 unit tests passing, integration tests verified"

# Link to compliance requirement
python scripts/credctl.py tracker link-compliance \
  --tracker-id TRK-001 \
  --compliance-id CMP-007

# Complete tracker (requires Pass test result unless --force)
python scripts/credctl.py tracker complete \
  --tracker-id TRK-001 \
  --notes "Deployed to production"

# List trackers
python scripts/credctl.py tracker list --status Tested --limit 20

# View tracker details
python scripts/credctl.py tracker info TRK-001
```

### Compliance Management (🆕)

```bash
# Add compliance requirement
python scripts/credctl.py compliance add \
  --compliance-id CMP-013 \
  --framework HIPAA \
  --requirement "164.312(a)(2)(iv)" \
  --description "Encryption and decryption mechanisms" \
  --priority Critical \
  --owner "Claude Code"

# List compliance requirements
python scripts/credctl.py compliance list --framework HIPAA

# Calculate compliance coverage
python scripts/credctl.py compliance coverage

# View compliance details
python scripts/credctl.py compliance info CMP-001
```

### Risk Management (🆕)

```bash
# Add risk (auto-calculates severity from likelihood + impact)
python scripts/credctl.py risk add \
  --title "Data Breach via Unauthorized Access" \
  --description "Unauthorized access to PHI through compromised credentials" \
  --category Security \
  --likelihood Medium \
  --impact Critical \
  --owner "Claude Code" \
  --mitigation "Implement 2FA and enhanced access controls" \
  --tracker-id TRK-001 \
  --session-id 20251110-120000

# Update risk status
python scripts/credctl.py risk update \
  --risk-id RISK-001 \
  --status Mitigating \
  --notes "2FA implementation in progress"

# List risks by severity
python scripts/credctl.py risk list --severity Critical

# View risk summary
python scripts/credctl.py risk summary

# View risk details
python scripts/credctl.py risk info RISK-001
```

### Metrics & Observability (🆕)

```bash
# Record current metrics snapshot
python scripts/credctl.py metrics record

# Generate weekly metrics report
python scripts/credctl.py metrics generate --period weekly

# View metrics history (last 7 days)
python scripts/credctl.py metrics history --days 7

# Export dashboard data for visualization
python scripts/credctl.py metrics dashboard --export-json --output dashboard.json
```

### Documentation Sync & Export (🆕)

```bash
# Sync CSV data to markdown documentation
python scripts/credctl.py docs sync

# Export weekly audit bundle
python scripts/credctl.py docs export --scope week --format zip --output audit_2025w45

# Export all data for compliance review
python scripts/credctl.py docs export --scope all --format zip --output compliance_audit
```

### Validation

```bash
# Validate all CSV files
python scripts/credctl.py validate all

# Validate specific CSV
python scripts/credctl.py validate csv --file TRACKERS.csv

# Validate governance rules
python scripts/credctl.py validate guardrails
```

### Knowledge Base

```bash
# Add knowledge entry
python scripts/credctl.py knowledge add \
  --kb-id KB-043 \
  --category "Testing" \
  --problem "FastAPI auth testing requires dependency_overrides" \
  --solution "Use app.dependency_overrides to mock auth in tests" \
  --tags "fastapi,testing,auth" \
  --session-id 20251110-120000

# Search knowledge base
python scripts/credctl.py knowledge search "fastapi auth"

# List entries
python scripts/credctl.py knowledge list --category Testing --limit 20
```

---

## Workflows

### 1. Standard Development Session

```bash
# 1. Start session
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code" \
  --summary "Implementing feature XYZ"

# 2. Create tracker
python scripts/credctl.py tracker create \
  --type Feature \
  --title "Feature XYZ" \
  --priority High \
  --session-id <SESSION_ID>

# 3. Do development work...

# 4. Test and record results
python scripts/credctl.py tracker test \
  --tracker-id <TRACKER_ID> \
  --tested-by "AI" \
  --result Pass \
  --notes "All tests passing"

# 5. Link compliance if applicable
python scripts/credctl.py tracker link-compliance \
  --tracker-id <TRACKER_ID> \
  --compliance-id CMP-007

# 6. Complete tracker
python scripts/credctl.py tracker complete --tracker-id <TRACKER_ID>

# 7. Record metrics
python scripts/credctl.py metrics record

# 8. End session
python scripts/credctl.py session end \
  --session-id <SESSION_ID> \
  --summary "Feature XYZ complete" \
  --status Complete

# 9. Sync documentation
python scripts/credctl.py docs sync
```

### 2. Weekly Compliance Review

```bash
# 1. Generate metrics report
python scripts/credctl.py metrics generate --period weekly > weekly_report.txt

# 2. Check compliance coverage
python scripts/credctl.py compliance coverage

# 3. Review risks
python scripts/credctl.py risk summary

# 4. Export audit bundle
python scripts/credctl.py docs export --scope week --format zip --output weekly_audit

# 5. Validate all data
python scripts/credctl.py validate all
```

### 3. Pre-Deployment Checklist

```bash
# 1. Validate all CSV files
python scripts/credctl.py validate all

# 2. Ensure all trackers are tested
python scripts/credctl.py tracker list --status Created  # Should be empty

# 3. Check for critical risks
python scripts/credctl.py risk list --severity Critical

# 4. Verify compliance coverage
python scripts/credctl.py compliance coverage  # Should be ≥80%

# 5. Generate deployment metrics
python scripts/credctl.py metrics generate --period monthly

# 6. Export compliance audit
python scripts/credctl.py docs export --scope all --format zip
```

---

## CSV Schema Reference

### TRACKERS.csv (🆕)

| Field | Type | Description |
|-------|------|-------------|
| Tracker_ID | String | Unique ID (TRK-YYYYMMDD) |
| Type | Enum | Feature, Bug, Refactor, Compliance, Documentation, Testing, Deployment |
| Title | String | Tracker title |
| Description | Text | Detailed description |
| Status | Enum | Created, Tested, Failed_Testing, Partially_Tested, Complete |
| Priority | Enum | Critical, High, Medium, Low |
| Created_Date | DateTime | Creation timestamp |
| Updated_Date | DateTime | Last update timestamp |
| Session_ID | String | Linked session ID |
| Task_IDs | String | Pipe-separated task IDs |
| Owner | String | Agent/person responsible |
| Tested_By | String | Who tested (AI or human name) |
| Test_Result | Enum | Pass, Fail, Partial |
| Test_Date | DateTime | Test completion date |
| Compliance_IDs | String | Pipe-separated compliance IDs |
| Risk_IDs | String | Pipe-separated risk IDs |
| Notes | Text | Additional notes |

### COMPLIANCE.csv (🆕)

| Field | Type | Description |
|-------|------|-------------|
| Compliance_ID | String | Unique ID (CMP-001) |
| Framework | String | HIPAA, SOC2, GDPR, etc. |
| Requirement | String | Requirement number/code |
| Description | Text | Requirement description |
| Status | Enum | Active, Inactive, Superseded |
| Priority | Enum | Critical, High, Medium, Low |
| Owner | String | Responsible party |
| Last_Review_Date | Date | Last review date |
| Next_Review_Date | Date | Next scheduled review |
| Evidence_Links | String | Links to evidence |
| Tracker_IDs | String | Pipe-separated tracker IDs |
| Notes | Text | Additional notes |

### RISK_REGISTER.csv (🆕)

| Field | Type | Description |
|-------|------|-------------|
| Risk_ID | String | Unique ID (RISK-001) |
| Title | String | Risk title |
| Description | Text | Risk description |
| Category | Enum | Security, Compliance, Technical, Process, Financial, Operational |
| Severity | Enum | Critical, High, Medium, Low (auto-calculated) |
| Likelihood | Enum | Low, Medium, High |
| Impact | Enum | Low, Medium, High, Critical |
| Status | Enum | Identified, Mitigating, Mitigated, Accepted, Closed |
| Owner | String | Risk owner |
| Mitigation_Strategy | Text | Mitigation approach |
| Tracker_IDs | String | Pipe-separated tracker IDs |
| Session_IDs | String | Pipe-separated session IDs |
| Date_Identified | Date | Identification date |
| Last_Updated | Date | Last update date |
| Notes | Text | Additional notes |

### SESSIONS.csv (Existing)

| Field | Type | Description |
|-------|------|-------------|
| Session_ID | String | Unique ID (YYYYMMDD-HHMMSS) |
| Timestamp | DateTime | Start timestamp |
| Session_Type | Enum | Development, QA, Planning, Orchestration, Documentation, Automation |
| Status | Enum | In_Progress, Complete, Failed, Suspended |
| Agent | String | Agent/tool name |
| Summary | Text | Session summary |
| Duration_sec | Float | Duration in seconds |

### METRICS_HISTORY.csv (Enhanced)

**New Fields Added:**
- Trackers_Total, Trackers_Tested_Pass, Trackers_Tested_Fail, Trackers_Untested
- AI_Tested_Count, Human_Tested_Count
- Compliance_Total, Compliance_Covered, Compliance_Coverage_Pct
- Risks_Total, Risks_Critical, Risks_High, Risks_Mitigated

---

## Compliance & Risk Management

### Pre-loaded HIPAA Requirements

The system includes 10 pre-loaded HIPAA requirements:

- **CMP-001**: Security Management Process (164.308(a)(1)(i))
- **CMP-002**: Workforce Security (164.308(a)(3)(i))
- **CMP-003**: Information Access Management (164.308(a)(4)(i))
- **CMP-006**: Access Control (164.312(a)(1))
- **CMP-007**: Audit Controls (164.312(b)) ← Linked to CHANGES_LOG.csv
- **CMP-008**: Integrity Controls (164.312(c)(1))
- **CMP-009**: Person or Entity Authentication (164.312(d))
- **CMP-010**: Transmission Security (164.312(e)(1))

### Pre-loaded SOC2 Requirements

- **CMP-011**: Logical Access Controls (CC6.1)
- **CMP-012**: System Monitoring (CC7.2)

### Risk Severity Matrix

| Likelihood / Impact | Low | Medium | High | Critical |
|---------------------|-----|--------|------|----------|
| **High** | Medium | High | High | Critical |
| **Medium** | Low | Medium | High | High |
| **Low** | Low | Low | Medium | Medium |

**Auto-calculated** when adding/updating risks.

---

## Metrics & Observability

### Key Performance Indicators (KPIs)

The system automatically tracks:

1. **Task Completion Rate** - % of completed tasks
2. **Session Success Rate** - % of complete sessions
3. **Issue Resolution Time** - Average time to resolve issues
4. **QA Pass Rate** - % of trackers passing tests
5. **AI vs Human Testing Ratio** - Breakdown of test attribution
6. **Compliance Coverage** - % of requirements with linked trackers
7. **Risk Mitigation Rate** - % of risks mitigated or closed
8. **Development Velocity** - Tasks completed per day

### Automated Metrics Collection

```bash
# Set up daily metrics recording (cron/Task Scheduler)
# Linux/Mac cron:
0 0 * * * cd /path/to/credentialmate && python scripts/credctl.py metrics record

# Windows Task Scheduler:
# Schedule daily task to run: python C:\credentialmate\scripts\credctl.py metrics record
```

### Dashboard Integration

Export metrics for Streamlit/Grafana/custom dashboard:

```bash
python scripts/credctl.py metrics dashboard --export-json --output dashboard_data.json
```

**Dashboard Data Structure:**
```json
{
  "current": { /* current metrics snapshot */ },
  "history": [ /* last 30 days */ ],
  "kpis": {
    "task_completion_rate": 18.2,
    "compliance_coverage": 75.0,
    "open_critical_issues": 0,
    "critical_risks": 1,
    "qa_pass_rate": 100.0
  },
  "trends": {
    "velocity": 0.8,
    "avg_resolution_time": 50.6
  }
}
```

---

## Best Practices

### 1. Session Management

✅ **DO:**
- Always start sessions with descriptive summaries
- Use standardized session types (Development, QA, Planning, etc.)
- End sessions promptly with completion summaries
- Link knowledge entries to sessions

❌ **DON'T:**
- Leave sessions in "In_Progress" indefinitely
- Start multiple sessions without ending previous ones
- Skip session documentation

### 2. Tracker Workflow

✅ **DO:**
- Create trackers for all significant work
- Always test before completing trackers
- Link to compliance requirements when applicable
- Record both AI and human testing

❌ **DON'T:**
- Use `--force` to bypass test validation unless exceptional
- Complete trackers without proper testing
- Skip compliance linkage for security/privacy features

### 3. Compliance Management

✅ **DO:**
- Link all security/privacy features to HIPAA/SOC2 requirements
- Review compliance coverage weekly
- Maintain >80% compliance coverage
- Update Last_Review_Date quarterly

❌ **DON'T:**
- Implement HIPAA-relevant features without compliance links
- Let compliance coverage drop below 75%
- Skip compliance reviews for >90 days

### 4. Risk Management

✅ **DO:**
- Log all identified risks promptly
- Update risk status regularly
- Link risks to mitigation trackers
- Review critical risks daily

❌ **DON'T:**
- Accept critical risks without executive approval
- Let high-severity risks remain "Identified" for >1 week
- Skip risk mitigation strategies

### 5. Metrics & Reporting

✅ **DO:**
- Record metrics daily (automate with cron/scheduler)
- Generate weekly reports for team review
- Monitor QA pass rates and velocity trends
- Export audit bundles weekly

❌ **DON'T:**
- Rely solely on current snapshots (track trends)
- Skip metrics recording for >3 days
- Ignore declining QA pass rates

### 6. Git Integration

✅ **DO:**
- Include Session_ID in commit messages
- Run `credctl validate all` before commits
- Use pre-commit hooks for CSV validation
- Tag releases with version from FIX-AND-FEATURE-TRACKER

❌ **DON'T:**
- Commit with invalid CSV data
- Bypass pre-commit hooks without justification
- Skip validation on CI/CD pipeline

---

## Pre-Commit Hook Setup

The system includes an automated pre-commit hook for CSV validation:

### Installation

```bash
# The hook is already created at .git/hooks/pre-commit
# Make it executable (Linux/Mac):
chmod +x .git/hooks/pre-commit

# Test it:
git commit -m "Test commit"
# Should see: "Running pre-commit CSV validation..."
```

### Manual Validation

```bash
# Validate before committing
python scripts/credctl.py validate all

# Bypass validation (NOT recommended)
git commit --no-verify -m "Emergency fix"
```

---

## Troubleshooting

### Common Issues

**Issue: Tracker completion fails with "has not passed testing"**
```bash
# Solution: Record test results first
python scripts/credctl.py tracker test \
  --tracker-id TRK-001 \
  --tested-by "Claude AI" \
  --result Pass

# Or force completion (not recommended)
python scripts/credctl.py tracker complete --tracker-id TRK-001 --force
```

**Issue: Compliance coverage below target**
```bash
# Solution: Identify uncovered requirements
python scripts/credctl.py compliance list | grep "0 linked"

# Link trackers to requirements
python scripts/credctl.py tracker link-compliance \
  --tracker-id TRK-XXX \
  --compliance-id CMP-YYY
```

**Issue: Metrics history empty**
```bash
# Solution: Record first metrics snapshot
python scripts/credctl.py metrics record

# Set up daily automation (see Metrics section)
```

---

## Version History

### Version 2.0 (2025-11-10) - Enhanced Governance

**Added:**
- ✅ Tracker management with QA validation
- ✅ Compliance requirement tracking (HIPAA/SOC2)
- ✅ Risk register with auto-severity calculation
- ✅ Enhanced metrics with QA and compliance KPIs
- ✅ Documentation sync automation
- ✅ Audit export functionality
- ✅ Pre-commit CSV validation hooks

**Enhanced:**
- 🔄 CSV schemas with new relationship fields
- 🔄 credctl.py CLI with 4 new command groups
- 🔄 Metrics tracking (added 15 new fields)

### Version 1.0 (2025-11-08) - Initial Release

- ✅ Session management
- ✅ Task tracking (77 tasks)
- ✅ Issue logging (23 issues)
- ✅ Knowledge base (42 entries)
- ✅ Change auditing (100+ entries)
- ✅ Basic metrics tracking

---

## Support & Documentation

- **Main Index**: [TRACKING_SYSTEM_INDEX.md](TRACKING_SYSTEM_INDEX.md)
- **Integration Guide**: [TRACKING_SYSTEM_INTEGRATION.md](TRACKING_SYSTEM_INTEGRATION.md)
- **Quick Reference**: [TRACKER_QUICK_REFERENCE.md](TRACKER_QUICK_REFERENCE.md)
- **Session Protocols**: [.orchestration/SESSION_START_CHECKLIST.md](.orchestration/SESSION_START_CHECKLIST.md)

---

## License & Compliance

This governance system is HIPAA-compliant and designed for healthcare applications.

**Compliance Status:**
- ✅ HIPAA Technical Safeguards (164.312)
- ✅ HIPAA Administrative Safeguards (164.308)
- ✅ SOC2 CC6/CC7 Controls
- ✅ Complete Audit Trail (100+ entries)
- ✅ 92% TDD Coverage

**Author:** KareMatch Development Team
**Maintained by:** Claude Code AI + Human Oversight

---

*For the latest updates, run:* `python scripts/credctl.py docs sync`
