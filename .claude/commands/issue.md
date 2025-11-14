---
description: Log and resolve issues encountered during development
---

# Issue Tracking - Log & Resolve in Real-time

Log issues **immediately** when encountered. Don't batch at end of session.

## 🚨 Log an Issue (Immediate Action)

When you hit a blocker, error, or unexpected behavior:

```bash
python scripts/credctl.py issue log \
  --title "[Clear issue description]" \
  --status Open \
  --severity ${SEVERITY} \
  --description "[Details about the issue]" \
  --session-id [SESSION_ID]
```

**Severity levels**:
- **Critical** - Blocks all progress, can't workaround
- **High** - Major blocker, found workaround
- **Medium** - Minor issue, doesn't block
- **Low** - Nice-to-fix, not urgent

**Examples**:
```bash
# Critical database issue
python scripts/credctl.py issue log \
  --title "PostgreSQL connection pool exhausted" \
  --status Open \
  --severity Critical \
  --description "Connection limit reached, new queries hang. Attempted restart without success." \
  --session-id SID-20251112-001

# High priority API issue
python scripts/credctl.py issue log \
  --title "JWT refresh token returns 401" \
  --status Open \
  --severity High \
  --description "Token refresh endpoint fails with 401. Workaround: clear cookies and re-login" \
  --session-id SID-20251112-001
```

**Save the ISSUE_ID returned** - you'll need it to resolve or update

---

## ✅ Resolve an Issue (After Fix)

Once you've fixed the issue:

```bash
python scripts/credctl.py issue resolve \
  --issue-id [ISSUE_ID] \
  --resolution "[What you did to fix it]" \
  --time-spent "[X minutes or hours]"
```

**Example**:
```bash
python scripts/credctl.py issue resolve \
  --issue-id ISS-20251112-001 \
  --resolution "Increased connection pool size from 5 to 20 in config.yaml and restarted app server" \
  --time-spent "12 minutes"
```

The issue status auto-updates to "Resolved" with timestamp

---

## 📋 View Issues in Session

**See all issues from this session**:
```bash
python scripts/credctl.py issue list --session-id [SESSION_ID]
```

**Filter by severity**:
```bash
python scripts/credctl.py issue list --severity Critical
```

**See open blockers**:
```bash
python scripts/credctl.py issue list --status Open --sort severity
```

---

## 🔄 Update an Issue

If you need to change severity or add notes:

```bash
python scripts/credctl.py issue update \
  --issue-id [ISSUE_ID] \
  --severity [New severity] \
  --notes "[Additional information]"
```

---

## 📊 What Gets Logged

Each issue record includes:
- **Issue_ID** - Unique identifier (ISS-XXXXXXXX)
- **Title** - Issue summary
- **Description** - Detailed context
- **Status** - Open | Resolved | In Progress | Won't Fix
- **Severity** - Critical | High | Medium | Low
- **Session_ID** - Traced to session
- **Created_Date** - When logged
- **Resolved_Date** - When fixed
- **Time_Spent** - Minutes to resolution
- **Resolution** - What fixed it

---

## 🎯 When to Log Issues

| Situation | Action | Severity |
|-----------|--------|----------|
| Code compile error | Log immediately | High |
| Test failure | Log immediately | Medium |
| API endpoint breaks | Log immediately | Critical |
| Unexpected behavior | Log immediately | Medium |
| Performance degradation | Log immediately | High |
| Database error | Log immediately | Critical |
| Config missing | Log immediately | High |
| Typo in docs | Log when noticed | Low |

---

## 💡 Best Practices

1. **Log IMMEDIATELY** - Within 60 seconds of discovery
2. **Include context** - Error messages, stack traces, reproduction steps
3. **Attempt fix quickly** - Try within 15 minutes
4. **Mark as Critical if blocking** - Don't hide blockers
5. **Resolve promptly** - Log resolution right after fix
6. **Track time** - Helps with velocity calculation
7. **Link to session** - All issues tied to session for auditability

---

## 🔗 Issue Tracking Lifecycle

```
Code execution
  ↓
Error/unexpected behavior detected
  ↓
/issue log
  ↓ [ISSUE_ID created]
  ↓
Attempt fix (15 min max)
  ↓
Fix found?
  ├─ YES → /issue resolve
  │        ↓ [Status: Resolved]
  └─ NO → Mark as Critical
           ↓ [Flagged in session]
           ↓ Continue with next task
```

---

## 📈 Session Summary Integration

At end of session, all logged issues appear in:
- ISSUES_LOG.csv (permanent record)
- Session summary report
- Metrics (resolved % calculation)
- Compliance audit trail

---

## Next Commands

After resolving issues:
- `/tracker` - Create tracker if issue reveals new work
- `/knowledge` - Log solution for future reference
- `/metrics` - Record metrics at end of session
- `/end` - Close session with all issues tracked
