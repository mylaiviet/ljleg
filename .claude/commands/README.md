# CredentialMate Integrated Development Workflow

Complete guidance for **TDD-driven development with real-time governance tracking**.

Every agent should follow this workflow for complete auditability, issue tracking, and knowledge capture.

## 🚀 Session Lifecycle

### `/start` - Initialize Session (5 min)
**Start integrated development session with TDD, real-time issue tracking, task generation, and knowledge capture**

Phases:
1. Declare agent specialization
2. Start tracked session (get SESSION_ID)
3. Load context and review current state
4. **Run TDD dashboard immediately** (RED/GREEN/REFACTOR baseline)
5. Confirm ready to work

### `/end` - Close Session (10 min)
**End the current session with comprehensive summary**

Phases:
1. Generate final TDD status
2. Create session summary (all issues, tasks, knowledge)
3. Validate all CSVs
4. Close session officially

---

## ⚡ Real-time Development Commands

### `/issue` - Log & Resolve Issues (Immediate)
**Log issues encountered IMMEDIATELY, attempt resolution, mark critical if blocking**
- Log issue within 60 seconds of discovery
- Attempt fix within 15 minutes
- Resolve with solution details
- Mark as Critical if blocking progress
- Issues logged to ISSUES_LOG.csv with full audit trail

**When to use**: Every error, unexpected behavior, or blocker

### `/tracker` - Create Work Items (As needed)
**Create trackers for new tasks discovered during development**
- Create immediately when new work emerges
- Types: Feature | Bug | Refactor | Compliance | Documentation | Testing | Deployment
- Links to session for full traceability
- Returns unique Tracker_ID for reference

**When to use**: New feature/bug/refactor identified, compliance gap found

### `/tdd` - View Test Progress (Frequent)
**View TDD phase (Red/Green/Refactor) dashboard**
- Run BEFORE starting development
- Run AFTER major code changes
- Shows 🔴 RED (failing tests), 🟢 GREEN (passing), or 🔵 REFACTOR status
- Displays test coverage % and pass/fail counts
- Tracks time spent in each phase
- Opens interactive HTML dashboard

**When to use**: Before work, after writing tests, after implementing, after refactoring

### `/phase` - Track TDD Phases (During TDD)
**Update TASKS.md with TDD phase status (Red/Green/Refactor)**
- Phase 1: RED – Failing tests written 🔴
- Phase 2: GREEN – Tests passing 🟢
- Phase 3: REFACTOR – Code optimized 🔵
- Auto-timestamps each phase
- Idempotent (safe to run multiple times)

**When to use**: When moving between RED/GREEN/REFACTOR phases

### `/knowledge` - Capture Learning (Real-time)
**Log important discoveries IMMEDIATELY as you learn them**
- API endpoints, parameters, response formats
- Database schemas, optimization techniques
- Security patterns, testing strategies
- Configuration patterns, DevOps insights
- Categories: Architecture | API | Database | Security | Testing | Performance | DevOps | Config
- Searchable by tags and category

**When to use**: Discover API endpoint, solve a problem, learn optimization, find security pattern

### `/test` - Record QA Results (After testing)
**Record test validation results for trackers**
- Results: Pass | Fail | Partial
- Records who tested (human or "Claude Code")
- Auto-updates tracker status
- Stores test notes and timestamp

**When to use**: After completing QA for a tracker

### `/compliance` - Link Compliance (When relevant)
**Link tracker to compliance requirements**
- Creates bidirectional relationships
- Links CMP_ID to TRK_ID
- Updates compliance coverage metrics
- Enables compliance reporting

**When to use**: When work addresses compliance requirement

### `/metrics` - Record Governance Snapshot (End of session)
**Record governance metrics snapshot**
- Task completion %, compliance coverage %, test status, risks
- Generates weekly/monthly reports
- Shows 7+ day historical trends
- Exports dashboard data as JSON

**When to use**: End of day, end of session, before closure

### `/validate` - Check Data Integrity (Before close)
**Validate all CSVs against schemas**
- Validates 11+ CSV files
- Checks foreign key relationships
- Reports specific errors with locations
- Validates guardrails and governance rules

**When to use**: Before commits, before session end

### `/summary` - Generate Session Report (Before close)
**Create comprehensive end-of-session summary**
- Lists all tasks, issues, trackers, knowledge created
- Includes TDD progress and final coverage
- Creates permanent SESSIONS/[SESSION_ID]_SUMMARY.md
- Includes metrics snapshot and handoff notes

**When to use**: Before running `/end`

---

## 📋 Complete Integrated Workflow Example

```
/start SESSION
  ↓ Declare specialization
  ↓ Get SESSION_ID
  ↓ Load existing context

/tdd
  ↓ View baseline (🔴 RED state)
  ↓ No tests yet

WRITE FAILING TESTS (RED PHASE)
  ↓
/tdd
  ↓ Confirm 🔴 RED status (tests failing)

/phase TASK-001 1 "RED – Tests written 🔴"
  ↓ Update documentation

HIT BUG/ERROR?
  ├─→ /issue log [error details]
  ├─→ Attempt fix within 15 min
  └─→ /issue resolve [fix details] OR mark Critical

DISCOVER NEW TASK?
  ├─→ /tracker create [task details]
  └─→ Link to SESSION_ID

LEARN SOMETHING NEW?
  ├─→ /knowledge add [learning details]
  └─→ Tag appropriately

IMPLEMENT CODE (GREEN PHASE)
  ↓
/tdd
  ↓ Confirm 🟢 GREEN (tests passing)

/phase TASK-001 2 "GREEN – Tests passing 🟢"
  ↓ Update documentation

REFACTOR CODE (REFACTOR PHASE)
  ↓
/tdd
  ↓ Confirm 🔵 REFACTOR status

/phase TASK-001 3 "REFACTOR – Code clean 🔵"
  ↓ Final phase tracking

/test
  ↓ Record QA results: Pass

/compliance
  ↓ Link to compliance (if applicable)

REPEAT FOR NEXT TASK/FEATURE (back to RED phase)

END OF SESSION
  ↓
/summary
  ↓ Generate comprehensive report
  ↓ Lists all tasks, issues, knowledge
  ↓ Creates SESSIONS/[SESSION_ID]_SUMMARY.md

/metrics
  ↓ Record final governance snapshot

/validate
  ↓ Check all CSVs valid

/end SESSION
  ↓ Close session with status Complete
  ↓ Session is now auditable & permanent
```

---

## ⏱️ Daily Usage Pattern

### Morning (Session Start - 5 min)
```bash
/start
  # Declare specialization
  # Save SESSION_ID
  # Review context
/tdd               # View baseline TDD status
```

### During Development (Throughout - Real-time)
```bash
# For each RED/GREEN/REFACTOR cycle:
/tdd               # Check test status frequently
/phase             # Track phase changes

# When something happens:
/issue log         # Hit error/bug → Log immediately
/issue resolve     # Fix found → Resolve immediately
/tracker create    # New task emerges → Create tracker
/knowledge add     # Learn something → Log immediately
```

### End of Day (Session Close - 10 min)
```bash
/summary           # Generate comprehensive report
/metrics           # Record final metrics
/validate          # Check data integrity
/end               # Close session officially
```

---

## 🔄 When to Use Each Command

| Situation | Command | Timing | Output |
|-----------|---------|--------|--------|
| **Error encountered** | `/issue log` | Immediately (< 1 min) | ISSUES_LOG.csv |
| **Issue resolved** | `/issue resolve` | Right after fix | Updated issue record |
| **Before starting** | `/tdd` | At session start | Test status baseline |
| **Wrote failing tests** | `/phase 1 RED` | After RED phase | TASKS.md updated |
| **Tests now pass** | `/phase 2 GREEN` | After GREEN phase | TASKS.md updated |
| **Code refactored** | `/phase 3 REFACTOR` | After REFACTOR phase | TASKS.md updated |
| **After major changes** | `/tdd` | After each phase | Updated dashboard |
| **New task emerges** | `/tracker create` | As discovered | TRACKERS.csv |
| **Learn something** | `/knowledge add` | Immediately | KNOWLEDGE_BASE.csv |
| **QA validation done** | `/test` | After QA | TRACKERS.csv updated |
| **Links compliance** | `/compliance` | When applicable | COMPLIANCE.csv linked |
| **End of session** | `/summary` | Before close | SESSIONS/[ID]_SUMMARY.md |
| **Before close** | `/metrics` | At session end | METRICS_HISTORY.csv |
| **Before close** | `/validate` | Before `/end` | CSV validation report |
| **Final step** | `/end` | Last action | Session closed |

---

## 📊 CSV Files Updated Throughout Session

| Command | CSV File | What Gets Logged | When |
|---------|----------|------------------|------|
| `/start` | SESSIONS.csv | Session start, agent, time | Session init |
| `/issue log` | ISSUES_LOG.csv | Issue title, severity, session_id | On error |
| `/issue resolve` | ISSUES_LOG.csv | Resolution, time spent | After fix |
| `/tracker create` | TRACKERS.csv | Work item, type, priority, session_id | Task emerges |
| `/tdd` | .tdd_reports/ | Test results, coverage, phase | After tests |
| `/phase` | TASKS.md | RED/GREEN/REFACTOR status | Phase change |
| `/knowledge add` | KNOWLEDGE_BASE.csv | Topic, category, tags, session_id | Real-time |
| `/test` | TRACKERS.csv | Test result (Pass/Fail), tester, date | QA complete |
| `/compliance` | COMPLIANCE.csv | Tracker_ID link, bidirectional | When relevant |
| `/metrics` | METRICS_HISTORY.csv | Completion %, coverage %, metrics | End of session |
| `/validate` | Console | Validation errors (if any) | Before close |
| `/summary` | SESSIONS/[ID]_SUMMARY.md | Comprehensive session report | Before close |
| `/end` | SESSIONS.csv | Session end, status, duration | Session close |

---

## 🎯 Session Artifacts Created

At end of session, you have:
- **SESSIONS.csv** - Session record (start/end, times, status)
- **ISSUES_LOG.csv** - All issues logged and resolved
- **TRACKERS.csv** - All work items created
- **KNOWLEDGE_BASE.csv** - All learning captured
- **TASK_LOG.csv** - All task updates
- **METRICS_HISTORY.csv** - Metrics snapshot
- **SESSIONS/[SESSION_ID]_SUMMARY.md** - Comprehensive report
- **tdd_dashboard.html** - Test progress snapshot
- **.tdd_reports/tdd_phase_state.json** - TDD phase tracking

**All fully auditable and traceable to SESSION_ID**

---

## 💡 Tips & Best Practices

1. **Always start with `/start`** - Never skip session initialization
2. **Use `/tdd` frequently** - After writing tests, after implementing, after refactoring
3. **Record `/test` results** - Ensures QA is tracked and auditable
4. **Link `/compliance` early** - Don't forget compliance tracking
5. **Run `/validate` before commits** - Catch data issues early
6. **Record `/metrics` daily** - Provides governance visibility
7. **Always end with `/end`** - Properly close sessions

---

## 🚨 Common Issues

| Problem | Solution |
|---------|----------|
| Session ID not found | Run `/start` first |
| Tracker ID not found | Run `/tracker` before `/test` |
| Validation errors | Run `/validate` to see specific issues |
| Compliance not found | Check COMPLIANCE.csv for valid CMP_IDs |
| Dashboard won't open | Ensure pytest/npm are installed |

---

## 📚 Related Documentation

- `.orchestration/SESSION_START_CHECKLIST.md` - Session initialization
- `.orchestration/SESSION_END_CHECKLIST.md` - Session closure
- `TASKS.md` - Task tracking (updated by `/phase`)
- `TRACKERS.csv` - Work item tracking (updated by `/tracker`, `/test`)
- `COMPLIANCE.csv` - Requirements (linked by `/compliance`)
- `METRICS_HISTORY.csv` - Metrics history (written by `/metrics`)

---

## 🎯 Quick Reference

```bash
# Start work
/start

# Create work item
/tracker

# View test status
/tdd

# Update task progress
/phase

# Record test results
/test

# Link compliance
/compliance

# Capture metrics
/metrics

# Validate data
/validate

# End work
/end
```

Every command has comprehensive help. Type any command and follow the prompts!
