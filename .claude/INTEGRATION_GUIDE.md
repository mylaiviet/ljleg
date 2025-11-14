# CredentialMate Integrated Development Workflow - Complete Guide

## Overview

You now have a **complete, integrated development system** that combines:

✅ **Test-Driven Development (TDD)** - Red/Green/Refactor tracking
✅ **Real-time Issue Logging** - Immediate error/blocker capture
✅ **Task Generation** - New tasks logged as they emerge
✅ **Knowledge Capture** - Learning documented in real-time
✅ **Governance Tracking** - Full audit trail of all work
✅ **Session Summaries** - Comprehensive reports at session end

---

## Available Commands

All commands are in `.claude/commands/` and can be invoked with `/[command]`:

### Session Management
- **`/start`** - Initialize session with TDD setup, context loading, agent declaration
- **`/end`** - Close session with comprehensive summary generation

### Real-time Development
- **`/tdd`** - View test dashboard (RED/GREEN/REFACTOR phases)
- **`/phase`** - Track TDD phase in TASKS.md
- **`/issue`** - Log & resolve issues immediately
- **`/tracker`** - Create work items as tasks emerge
- **`/knowledge`** - Capture learning in real-time

### QA & Compliance
- **`/test`** - Record QA validation results
- **`/compliance`** - Link trackers to compliance requirements

### Session Closure
- **`/metrics`** - Record governance metrics snapshot
- **`/validate`** - Check all CSVs for integrity
- **`/summary`** - Generate comprehensive session report

### Reference
- **`/QUICKSTART.md`** - One-page quick reference
- **`/README.md`** - Complete command guide

---

## Workflow Overview

```
SESSION START
  │
  ├─→ Declare specialization
  ├─→ Get SESSION_ID
  ├─→ Load context
  └─→ View TDD baseline

DEVELOPMENT LOOP (repeat for each task)
  │
  ├─→ RED PHASE
  │   ├─→ Write failing tests
  │   ├─→ View /tdd dashboard
  │   └─→ Track with /phase
  │
  ├─→ GREEN PHASE
  │   ├─→ Implement code
  │   ├─→ View /tdd dashboard
  │   └─→ Track with /phase
  │
  ├─→ REFACTOR PHASE
  │   ├─→ Clean code
  │   ├─→ View /tdd dashboard
  │   └─→ Track with /phase
  │
  ├─→ REAL-TIME ACTIONS
  │   ├─→ Hit error? → /issue log + attempt fix
  │   ├─→ New task? → /tracker create
  │   ├─→ Learn something? → /knowledge add
  │   └─→ Fix found? → /issue resolve
  │
  └─→ REPEAT

SESSION END
  │
  ├─→ /summary (generate comprehensive report)
  ├─→ /metrics (record final metrics)
  ├─→ /validate (check data integrity)
  └─→ /end (close session)
```

---

## CSV Files & Tracking

### Files Created/Updated During Session

| File | Purpose | Updated By |
|------|---------|-----------|
| **SESSIONS.csv** | Session records | `/start`, `/end` |
| **ISSUES_LOG.csv** | Issues encountered | `/issue log`, `/issue resolve` |
| **TRACKERS.csv** | Work items created | `/tracker create`, `/test` |
| **KNOWLEDGE_BASE.csv** | Learning captured | `/knowledge add` |
| **TASK_LOG.csv** | Task updates | `/phase` |
| **COMPLIANCE.csv** | Compliance links | `/compliance` |
| **METRICS_HISTORY.csv** | Metrics snapshots | `/metrics` |
| **TASKS.md** | TDD phase tracking | `/phase` |

### Files Generated at Session End

| File | Purpose |
|------|---------|
| **SESSIONS/[SESSION_ID]_SUMMARY.md** | Comprehensive session report |
| **tdd_dashboard.html** | Test progress snapshot |
| **.tdd_reports/tdd_phase_state.json** | TDD phase tracking |

---

## Key Features

### 1. TDD Integration
- View test status dashboard before, during, and after work
- Track RED → GREEN → REFACTOR phases in TASKS.md
- Coverage metrics and test results automatically captured
- Phase duration automatically tracked

### 2. Real-time Issue Logging
- Log errors/blockers immediately (within 60 seconds)
- Attempt fixes within 15-minute window
- Mark as Critical if unfixable
- Resolution tracked with timestamp and solution details
- Enables velocity metrics and issue tracking

### 3. Task Generation Tracking
- Create trackers immediately when new tasks emerge
- Link to session for full traceability
- Types: Feature, Bug, Refactor, Compliance, Documentation, Testing, Deployment
- All new tasks appear in session summary

### 4. Knowledge Capture
- Log discoveries in real-time (don't batch)
- Categories: Architecture, API, Database, Security, Testing, Performance, DevOps, Config
- Searchable by tags and category
- Builds institutional knowledge over time
- All learning appears in session summary and KNOWLEDGE_BASE.csv

### 5. Governance & Compliance
- Every action linked to SESSION_ID for auditability
- Compliance coverage tracking
- Full audit trail of all work
- Metrics recording for velocity and quality
- CSV validation ensures data integrity

### 6. Session Summaries
- Comprehensive end-of-session reports
- Lists all tasks, issues, trackers, knowledge created
- Includes TDD progress and final coverage
- Handoff notes for next agent
- Permanent record in SESSIONS/ directory

---

## Timing & Frequency

### Immediate (Within 60 seconds)
- Error encountered → `/issue log`
- Solution found → `/issue resolve`
- New task emerges → `/tracker create`
- Important learning → `/knowledge add`

### Frequent (Multiple times during work)
- Test status check → `/tdd`
- Phase transitions → `/phase`
- Code changes → `/tdd` (recheck status)

### At Key Points
- Session start → `/start` (get SESSION_ID)
- Red → Green transition → `/phase 2`
- Green → Refactor transition → `/phase 3`
- QA complete → `/test`
- Compliance relevant → `/compliance`

### Session End (Before closing)
- Comprehensive summary → `/summary`
- Final metrics → `/metrics`
- Data validation → `/validate`
- Session closure → `/end`

---

## Critical Rules

1. **NO BATCHING** - Log issues/tasks/knowledge immediately, not at session end
2. **SAVE SESSION_ID** - Use in all commands throughout session
3. **TDD FIRST** - Always check `/tdd` dashboard at start and after major changes
4. **ATTEMPT FIXES** - Try to resolve issues within 15 minutes
5. **REAL-TIME TRACKING** - Each discovery/task/issue logged right away
6. **COMPREHENSIVE SUMMARY** - Create detailed summary before session closes
7. **VALIDATE BEFORE CLOSE** - Always run `/validate` before `/end`

---

## Quick Command Reference

```bash
# Session lifecycle
/start                           # Begin session
/end                            # Close session

# TDD tracking
/tdd                            # View test dashboard
/phase [TASK] [1|2|3] "[TEXT]"  # Track RED/GREEN/REFACTOR

# Real-time actions
/issue log --title "[...]" --severity [...]
/issue resolve --issue-id [ID] --resolution "[...]"
/tracker create --type [...] --title "[...]" --priority [...]
/knowledge add --title "[...]" --category [...] --content "[...]"

# QA & compliance
/test --tracker-id [...] --result [Pass|Fail|Partial]
/compliance --tracker-id [...] --compliance-id [...]

# Session end
/summary                        # Generate report
/metrics                        # Record metrics
/validate                       # Check integrity
```

---

## File Locations

```
.claude/commands/               ← All slash command documentation
├── start.md                    ← Session initialization
├── end.md                      ← Session closure
├── issue.md                    ← Issue logging & resolution
├── tracker.md                  ← Task/tracker creation
├── tdd.md                      ← TDD dashboard
├── phase.md                    ← TDD phase tracking
├── knowledge.md                ← Knowledge capture
├── test.md                     ← QA results
├── compliance.md               ← Compliance linking
├── metrics.md                  ← Metrics recording
├── validate.md                 ← CSV validation
├── summary.md                  ← Session summaries
├── QUICKSTART.md               ← One-page reference
└── README.md                   ← Complete guide

scripts/credctl.py              ← Main CLI tool
scripts/tdd_dashboard.py        ← TDD visualization
scripts/track_tdd_phase.py      ← Phase tracking

.orchestration/                 ← CSV files
├── SESSIONS.csv               ← Session records
├── ISSUES_LOG.csv             ← Issues
├── TRACKERS.csv               ← Work items
├── KNOWLEDGE_BASE.csv         ← Learning
├── TASK_LOG.csv               ← Task updates
├── METRICS_HISTORY.csv        ← Metrics
└── TASKS.md                   ← Task list with phases

SESSIONS/                       ← Session summaries
└── [SESSION_ID]_SUMMARY.md    ← Comprehensive report

.tdd_reports/                   ← TDD tracking
├── tdd_phase_state.json       ← Phase duration
└── *.json                      ← Test reports
```

---

## Examples

### Example 1: Simple Feature Implementation

```bash
# Start
/start
# Get SESSION_ID: SID-20251112-001

# Write tests (RED)
[Write test code]
/tdd                           # View 🔴 RED
/phase FEAT-001 1 "RED – JWT tests written 🔴"

# Implement (GREEN)
[Write implementation code]
/tdd                           # View 🟢 GREEN
/phase FEAT-001 2 "GREEN – Tests passing 🟢"

# Refactor
[Refactor code]
/tdd                           # View 🔵 REFACTOR
/phase FEAT-001 3 "REFACTOR – Code optimized 🔵"

# QA & Compliance
/test --tracker-id TRK-001 --result Pass
/compliance --tracker-id TRK-001 --compliance-id CMP-003

# End
/summary
/metrics
/validate
/end
```

### Example 2: Hit an Issue

```bash
# Working on feature...
[Encounter database connection error]

# Log immediately
/issue log \
  --title "PostgreSQL connection pool exhausted" \
  --severity Critical \
  --session-id SID-20251112-001

# Attempt fix
[Try increasing pool size]

# Fix successful
/issue resolve \
  --issue-id ISS-20251112-001 \
  --resolution "Increased pool size from 5 to 20 in config.yaml" \
  --time-spent "8 minutes"

# Continue development...
```

### Example 3: New Task Emerges

```bash
# While implementing feature...
[Realize need for email notification system]

# Create tracker immediately
/tracker create \
  --type Feature \
  --title "Email notification system for license changes" \
  --priority High \
  --session-id SID-20251112-001

# TRK_ID created and added to session
# Will appear in session summary at end
```

### Example 4: Learn Something Important

```bash
# While implementing JWT refresh...
[Discover rate limit pattern in FastAPI]

# Log immediately
/knowledge add \
  --title "JWT Refresh Rate Limiting Pattern" \
  --category API \
  --content "Use slowapi library with decorator pattern:
    from slowapi import Limiter
    @limiter.limit('5/minute')
    async def refresh_token(...):" \
  --tags "jwt,rate-limiting,api,fastapi" \
  --session-id SID-20251112-001

# Available in KNOWLEDGE_BASE.csv for future reference
```

---

## Integration with Your Workflow

This system integrates with:
- Your existing `/start` and `/end` slash commands
- `credctl.py` CLI tool
- `tdd_dashboard.py` for test tracking
- `track_tdd_phase.py` for phase management
- All existing CSV tracking infrastructure
- Your compliance and governance framework

Everything is **additive** - no existing functionality removed, only enhanced.

---

## Support & Help

Each slash command has detailed help:
```bash
/[command]
# Detailed instructions and examples provided
```

For quick reference:
```bash
/QUICKSTART
# One-page cheat sheet
```

For complete guide:
```bash
/README
# Comprehensive documentation
```

---

## Success Metrics

After implementing this workflow, you'll have:

✅ **Complete TDD tracking** - Every test cycle documented
✅ **Zero lost issues** - All problems logged immediately
✅ **Task generation visibility** - Every new task captured
✅ **Knowledge preservation** - Institutional learning built
✅ **Full auditability** - Complete SESSION_ID traceability
✅ **Compliance evidence** - All work logged and linkable
✅ **Session summaries** - Comprehensive reports per session
✅ **Velocity metrics** - Accurate measurements of productivity

---

## Next Steps

1. **Start a session** - Use `/start` with your specialization
2. **View baseline** - Run `/tdd` to see current test status
3. **Begin work** - Follow RED → GREEN → REFACTOR cycle
4. **Log immediately** - Every issue, task, and learning
5. **End session** - Create summary with `/summary`

**Every session is now fully tracked, auditable, and compliant.**

🚀 Happy building!
