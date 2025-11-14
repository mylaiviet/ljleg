---
description: Start tracked session - TDD first, document in CSV immediately, address issues, log everything real-time
---

# 🚀 Start Development Session (Action-Oriented)

**YOU MUST follow this workflow exactly. Every action logs to CSV immediately. No batching allowed.**

## ⚡ CORE PRINCIPLES (Read This First)

1. **TDD FIRST** - Write failing tests BEFORE any code
2. **DOCUMENT IN CSV IMMEDIATELY** - Log to governance CSVs within 60 seconds of any event
3. **CONTEXT-AWARE RESOLUTION** - Research existing issues/knowledge BEFORE attempting fixes
4. **LOG EVERYTHING REAL-TIME** - No batching, no delays, no exceptions

---

## 🔴 MANDATORY ACKNOWLEDGEMENT (RESPOND BEFORE PROCEEDING)

**AI Agent: You MUST acknowledge the following BEFORE starting any work:**

> I will follow TDD workflow (RED → GREEN → REFACTOR).
> I will write failing tests FIRST before any production code.
> I will NOT skip TDD phases.

**Do not proceed to Step 1 until you provide this acknowledgement.**

---

## 🎯 PHASE 1: Session Initialization (5 min)

**DO THIS FIRST - You cannot proceed without SESSION_ID**

### Step 1: Declare specialization (REQUIRED)
```
Agent: [Your Name/Role]
Specialization: Frontend | Backend | AI/ML | QA | Data | Orchestration | DevOps
```

### Step 2: Start tracked session
```bash
python scripts/credctl.py session start \
  --type Development \
  --agent "[name] ([Specialization])" \
  --summary "[work focus]"
```
⚠️ **SAVE the SESSION_ID returned** - use it in ALL subsequent commands

### Step 3: Review current state FIRST
- Check TASKS.md for active tasks
- Review PROJECT_PLAN.csv for phase/priority
- Scan ISSUES_LOG.csv for known blockers
- Look at KNOWLEDGE_BASE.csv for relevant context

### Step 4: Load RELEVANT context (optional)
```bash
# Only if you need to see recent activity for your specific work area:
python scripts/credctl.py session list --limit 5
python scripts/credctl.py issue list --status Open --limit 10
python scripts/credctl.py knowledge list --limit 10
```

**Note:** Don't blindly load all recent data - focus on what's relevant to your current work.

---

## 🏗️ Infrastructure & Database Context (READ FIRST for database/Docker work)

### Current Production Database Setup
- **Container**: `credentialmate-postgres` (docker-compose managed)
- **Port**: `5434` (standardized)
- **PostgreSQL Version**: 15.8 (exact RDS match)
- **Image**: `credentialmate-postgres:CM-20251112-2100-with-extensions`
- **Volume**: `credentialmate-postgres-data` (named volume, persistent)

### Resource Naming Convention (MANDATORY)
**All Docker images, backups, containers use CM naming format:**
- **Format**: `CM-YYYYMMDD-HHMM-description`
- **Examples**:
  - Docker images: `credentialmate-postgres:CM-20251112-2100-with-extensions`
  - Backups: `backups/CM-20251112-2056-pre-migration.dump`
  - Special tags: `CM-CURRENT-PROD`, `CM-ROLLBACK-SAFE`, `latest`

**Full specification**: [database-mgmt/CM_NAMING_CONVENTION.md](database-mgmt/CM_NAMING_CONVENTION.md)

### Quick Database Commands
```bash
# Start database
docker-compose up -d postgres

# Verify ready
docker exec credentialmate-postgres pg_isready -U credentialmate

# View schema
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c '\dt'

# Create CM-timestamped backup
TIMESTAMP=$(date +%Y%m%d-%H%M)
docker exec credentialmate-postgres pg_dump -U credentialmate -Fc credentialmate_dev > "backups/CM-$TIMESTAMP-manual.dump"
```

### Key Documentation for Database Work
- **[DOCKER_DATABASE_REFERENCE.md](DOCKER_DATABASE_REFERENCE.md)** - Current database setup
- **[database-mgmt/ai_prompt_postgres_rds_parity.md](database-mgmt/ai_prompt_postgres_rds_parity.md)** - RDS parity requirements
- **[database-mgmt/CM_NAMING_CONVENTION.md](database-mgmt/CM_NAMING_CONVENTION.md)** - Naming standard
- **[KB-064](.orchestration/KNOWLEDGE_BASE.csv)** - Post-HIPAA database configuration

### ⚠️ DO NOT USE (Legacy/Removed)
- ❌ `credentialmate-postgres-temp` (old container on port 5435)
- ❌ Port 5435 or 5436
- ❌ Non-CM named images (e.g., `20251112-195700-hipaa-schema`)

---

## 🔴 PHASE 2: TDD SETUP - ALWAYS START HERE

**MANDATORY: View TDD dashboard BEFORE writing any code**

```bash
# 1. View current test status
python scripts/tdd_dashboard.py --open
```

### If starting new feature/fix:

**YOU MUST write failing tests FIRST (RED phase)**

```bash
# 1. Write failing tests
# 2. Run tests to confirm they fail
# 3. IMMEDIATELY document RED phase in CSV:
python scripts/track_tdd_phase.py \
  [TASK_ID] 1 "RED – Failing tests written 🔴"
```

### If tests exist:
- Review test failures
- Plan implementation approach
- **DO NOT write code until you understand what tests expect**

---

## ⚡ PHASE 3: DEVELOPMENT WORKFLOW (Active Work)

### 🔴 RED PHASE - Write Failing Tests

**Action:** Write tests that fail (test-first development)

**IMMEDIATELY log to CSV (within 60 seconds):**
```bash
python scripts/track_tdd_phase.py [TASK_ID] 1 "RED – Tests written 🔴"
```

---

### 🟢 GREEN PHASE - Implement Code

**Action:** Write minimal code to make tests pass

**After tests pass, IMMEDIATELY log to CSV:**
```bash
python scripts/track_tdd_phase.py [TASK_ID] 2 "GREEN – Tests passing 🟢"
```

**Verify TDD status:**
```bash
python scripts/tdd_dashboard.py --open
```

---

### 🔵 REFACTOR PHASE - Clean Up Code

**Action:** Refactor while keeping tests green

**After refactoring, IMMEDIATELY log to CSV:**
```bash
python scripts/track_tdd_phase.py [TASK_ID] 3 "REFACTOR – Code clean 🔵"
```

**Verify tests still pass:**
```bash
python scripts/tdd_dashboard.py --open
```

---

## 🚨 PHASE 4: REAL-TIME EVENT LOGGING (NO BATCHING)

### Event: Hit an Error/Bug

**STEP 1: Log immediately (within 60 seconds):**

```bash
python scripts/credctl.py issue log \
  --title "[Error description]" \
  --severity ${SEVERITY} \
  --session-id [SESSION_ID]
```
Severity: Critical | High | Medium | Low

---

**STEP 2: Research context BEFORE attempting fix:**

**Check if this issue is known or related to existing work:**

```bash
# Search for similar issues
python scripts/credctl.py issue list --status Open | grep -i "[keyword]"

# Check knowledge base for solutions
python scripts/credctl.py knowledge list | grep -i "[keyword]"

# Review active tasks that might be related
# Check TASKS.md for related work
# Review ISSUES_LOG.csv for similar blockers
```

**Ask yourself:**
- Has someone already encountered this?
- Is there documented knowledge about this area?
- Is there an active task addressing this?
- Are there related open issues?

---

**STEP 3: Attempt fix (within 15 minutes total):**

**Now that you have context, try to resolve:**
- Use knowledge from KNOWLEDGE_BASE.csv
- Reference solutions from similar issues
- Check related tasks in TASKS.md

**If fixed, log resolution immediately:**
```bash
python scripts/credctl.py issue resolve \
  --issue-id [ISSUE_ID] \
  --resolution "[What you did to fix it]"
```

---

**STEP 4: If unfixable after 15 min:**
- Update severity to Critical
- Log as blocker in ISSUES_LOG.csv
- Note related issues/tasks/knowledge in description
- Move on to next task
- Flag in session notes

---

### Event: New Task Emerges

**IMMEDIATE ACTION (no delay):**

**Log to TRACKERS.csv immediately:**
```bash
python scripts/credctl.py tracker create \
  --type ${TYPE} \
  --title "[Task title]" \
  --priority ${PRIORITY} \
  --session-id [SESSION_ID] \
  --description "[Why this task exists]"
```

Task types: Feature | Bug | Refactor | Compliance | Documentation | Testing | Deployment

**Update TASKS.md:**
- Add new task to task list
- Mark initial phase as planned/in-progress
- Link to this session

**Link to parent task** (if applicable):
```bash
# Add task ID to TASK_IDs field in tracker
python scripts/credctl.py tracker update [TRACKER_ID] \
  --task-ids "[PARENT_TASK_ID],[NEW_TASK_ID]"
```

---

### Event: Learn Something Important

**IMMEDIATE ACTION (don't batch!):**

**Log to KNOWLEDGE_BASE.csv immediately:**
```bash
python scripts/credctl.py knowledge add \
  --title "[Topic]" \
  --category ${CATEGORY} \
  --content "[What you learned]" \
  --tags "[tag1,tag2,tag3]" \
  --session-id [SESSION_ID]
```

Categories: Architecture | API | Database | Security | Testing | Performance | DevOps | Config

**What qualifies as "important knowledge":**
- Solutions to problems
- API endpoints discovered
- Database schema insights
- Configuration patterns
- Performance optimizations
- Testing strategies

---

## ✅ CLOSING YOUR SESSION

When you're done with your work:

**For most sessions (<60 min)**:
```bash
/end
```
This will quickly close your session and commit changes.

**For complex sessions (>60 min, multi-phase work)**:
```bash
/summary
```
This will create comprehensive documentation, validate data, and close the session automatically.

---

## 📋 QUICK REFERENCE: When to Log What

| Event | Command | Timing | CSV Updated |
|-------|---------|--------|-------------|
| **Session starts** | `session start` | First action | SESSIONS.csv |
| **Issue encountered** | `issue log` | Within 60 seconds | ISSUES_LOG.csv |
| **Issue resolved** | `issue resolve` | Right after fix | ISSUES_LOG.csv |
| **New task created** | `tracker create` | As it emerges | TRACKERS.csv |
| **TDD phase change** | `track_tdd_phase.py` | After each transition | TASK_LOG.csv + TASKS.md |
| **New knowledge** | `knowledge add` | Real-time, don't batch | KNOWLEDGE_BASE.csv |
| **Test run** | `tdd_dashboard.py` | After every significant change | .tdd_reports/ |
| **Session ends** | `/end` or `/summary` | When done working | SESSIONS.csv |

---

## 📂 Where Things Get Stored

| What | Where | When Updated |
|------|-------|--------------|
| **Session records** | SESSIONS.csv | Start + End |
| **Issues** | ISSUES_LOG.csv | Real-time (< 60 sec) |
| **Tasks/Trackers** | TRACKERS.csv | As they emerge |
| **Task phases** | TASKS.md + TASK_LOG.csv | Each phase change |
| **Learning** | KNOWLEDGE_BASE.csv | Real-time (no batching) |
| **TDD status** | .tdd_reports/ + tdd_dashboard.html | After test runs |
| **Session summary** | SESSIONS/[SESSION_ID]_SUMMARY.md | Via `/summary` (complex sessions) |

---

## 🎯 Complete Workflow Diagram

```
┌─────────────────────────────────────────┐
│ /start SESSION                          │
│ ↓ Get SESSION_ID (SAVE THIS!)          │
└─────────────────────────────────────────┘
                ↓
┌─────────────────────────────────────────┐
│ REVIEW CURRENT STATE                    │
│ ↓ Check TASKS.md, CSVs for context     │
└─────────────────────────────────────────┘
                ↓
┌─────────────────────────────────────────┐
│ VIEW TDD DASHBOARD                      │
│ ↓ Understand baseline test status      │
└─────────────────────────────────────────┘
                ↓
┌─────────────────────────────────────────┐
│ WRITE FAILING TESTS (RED PHASE)         │
│ ↓ Log to CSV immediately                │
└─────────────────────────────────────────┘
                ↓
┌─────────────────────────────────────────┐
│ IMPLEMENT CODE (GREEN PHASE)            │
│ ↓ Log to CSV when tests pass            │
└─────────────────────────────────────────┘
                ↓
┌─────────────────────────────────────────┐
│ REFACTOR CODE (REFACTOR PHASE)          │
│ ↓ Log to CSV after cleanup              │
└─────────────────────────────────────────┘
                ↓
        ┌───────┴───────┐
        │ DURING WORK:  │
        │               │
        │ Hit error? ───┼──→ STEP 1: Log to ISSUES_LOG.csv (< 60 sec)
        │               │    ↓ Get ISSUE_ID
        │               │    ↓
        │               │    STEP 2: Research context
        │               │    ↓ Check ISSUES_LOG.csv for similar
        │               │    ↓ Check KNOWLEDGE_BASE.csv for hints
        │               │    ↓ Check TASKS.md for related work
        │               │    ↓
        │               │    STEP 3: Fix with context (15 min max)
        │               │    ↓ Use existing knowledge
        │               │    ↓
        │               │    STEP 4: Log resolution OR mark Critical
        │               │
        │ New task? ────┼──→ Log to TRACKERS.csv (immediate)
        │               │    ↓ Update TASKS.md
        │               │
        │ Learn sth? ───┼──→ Log to KNOWLEDGE_BASE.csv (immediate)
        │               │    ↓ Don't batch!
        │               │
        │ Phase change?─┼──→ Log to TASK_LOG.csv (immediate)
        │               │    ↓ Update TASKS.md
        └───────────────┘
                ↓
┌─────────────────────────────────────────┐
│ END SESSION                             │
│ ↓ Use /end (quick) OR /summary (full)  │
└─────────────────────────────────────────┘
```

---

## ⚠️ CRITICAL RULES (NON-NEGOTIABLE)

### 1. NO BATCHING
**Log issues/tasks/knowledge IMMEDIATELY**, not at end of session
- Issues: Within 60 seconds
- Tasks: As they emerge
- Knowledge: Real-time, don't batch
- Phases: After each transition

### 2. TDD FIRST
- **View dashboard BEFORE writing any code**
- **Write failing tests FIRST** (RED phase)
- **After major changes**: Run `/tdd` to verify
- **Never skip test-first workflow**

### 3. CONTEXT-AWARE ISSUE RESOLUTION

**When you hit an issue:**
1. **Log it immediately** (< 60 sec) to ISSUES_LOG.csv
2. **Research context BEFORE fixing:**
   - Check ISSUES_LOG.csv for similar issues
   - Search KNOWLEDGE_BASE.csv for related knowledge
   - Review TASKS.md for related work
   - Use keywords to find relevant context
3. **Attempt fix with context** (within 15 minutes total)
4. **Log resolution OR mark Critical**

**DON'T waste time reinventing solutions - use institutional knowledge first!**

### 4. DOCUMENT IN CSV IMMEDIATELY
- **Every event logs to CSV within 60 seconds**
- Use SESSION_ID in all commands
- No exceptions - session integrity depends on real-time logging
- Timestamps prove compliance

### 5. ALWAYS SAVE SESSION_ID
- **Required for all commands**
- **Links all work to this session**
- **Enables audit trail**
- **DO NOT proceed without it**

### 6. ALWAYS END SESSIONS
- **Use `/end` for quick close** (most sessions)
- **Use `/summary` for comprehensive documentation** (>60 min sessions)
- **NEVER leave sessions abandoned** (compliance violation)

---

## 🔗 All Available Commands

| Command | Purpose |
|---------|---------|
| `/start` | Initialize session |
| `/tdd` | View test dashboard |
| `/phase` | Track TDD phases |
| `/issue` | Log & resolve issues |
| `/tracker` | Create work items |
| `/knowledge` | Capture learning |
| `/test` | Record QA results |
| `/compliance` | Link compliance |
| `/metrics` | Record metrics |
| `/validate` | Check data integrity |
| `/summary` | Generate report |
| `/end` | Close session |

Each command has detailed help - use `/[command]` for full details.

---

## ✨ Summary

**Every session is auditable, traceable, and complete.**

You now have:
- ✅ **TDD-first workflow** (write tests before code)
- ✅ **Immediate CSV documentation** (all events logged real-time)
- ✅ **Context-aware issue resolution** (research before fixing)
- ✅ **Real-time tracking** (no batching, no delays)
- ✅ **Complete audit trail** (every action linked to session)

**DO NOT skip any phases. Sessions are compliance-critical records.**

Go build something great! 🚀
