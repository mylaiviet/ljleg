# Session Start Protocol

**Purpose**: Properly initialize tracked session and load project context

**Time Limit**: 3-5 minutes maximum

---

## Step 0: Start Tracked Session (1 minute) 🚨 REQUIRED

**CRITICAL**: Every session MUST be tracked with unique Session_ID

**Action**: Declare your agent specialization and start session tracking

### Agent Specializations

**Required**: Declare which type of agent you are:

- **Frontend** - React, Next.js, UI/UX, client-side code
- **Backend** - FastAPI, APIs, database, server-side code
- **AI/ML** - Document parsing, AWS Bedrock, LLM integration, AI features
- **QA** - Testing, quality assurance, test automation
- **Data** - Database migrations, data seeding, schema changes
- **Orchestration** - Project management, session tracking, infrastructure

### Start Session

```bash
# 1. Declare your identity and specialization
echo "I am [Agent Name], a [Frontend|Backend|AI/ML|QA|Data|Orchestration] agent"

# 2. Start tracked session
python scripts/credctl.py session start \
  --type Development \
  --agent "[Agent Name] ([Specialization])" \
  --summary "[Brief description of session goals]"

# 3. Save the Session_ID returned
# Example output: Session ID: 20251108-143022
```

**Examples**:
```bash
# Frontend agent
echo "I am Claude Code, a Frontend agent"
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code (Frontend)" \
  --summary "Implementing document upload UI components"

# AI/ML agent
echo "I am Claude Code, an AI/ML agent"
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code (AI/ML)" \
  --summary "Optimizing AWS Bedrock document classification prompts"

# Backend agent
echo "I am Claude Code, a Backend agent"
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code (Backend)" \
  --summary "Creating documents API endpoint"
```

**Required Variables**:
- [ ] **Agent Specialization** declared: _________________
- [ ] **Session_ID** saved: _________________
- [ ] **Session Type** confirmed: _________________

**What this does**:
- Creates entry in `.orchestration/SESSIONS.csv` with timestamp
- Assigns unique Session_ID for tracking all changes
- Enables audit trail for all work done this session
- Tags session with agent specialization for better organization

---

## Step 1: Review Recent Context (2 minutes)

**Action**: Load context from tracking system using credctl commands

### Recent Sessions (30 seconds)

```bash
# Review last 5 sessions to understand recent work
python scripts/credctl.py session list --limit 5
```

**Quick scan for**:
- [ ] **Recent work** - What was done in last few sessions? _________________
- [ ] **Patterns** - Any recurring issues or themes? _________________
- [ ] **Agent activity** - Which agents have been active? _________________

### Open Issues (30 seconds)

```bash
# Check for blockers and open issues
python scripts/credctl.py issue list --status Open --limit 10
```

**Quick scan for**:
- [ ] **Blockers** - Any unresolved issues in my domain? _________________
- [ ] **My domain issues** - Frontend/Backend/AI/ML/etc issues? _________________
- [ ] **Dependencies** - Issues that might affect my work? _________________

### Recent Changes (30 seconds)

**Action**: Review `.orchestration/CHANGES_LOG.csv` for recent entries

```bash
# View recent changes (last 10 entries)
python scripts/credctl.py report changes --limit 10
```

**Quick scan for**:
- [ ] **Breaking changes** - API changes, schema changes? _________________
- [ ] **Handoffs** - Any notices for my specialization? _________________
- [ ] **Integration points** - New APIs I need to use? _________________

**Note**: `.orchestration/CHANGES_LOG.md` is still used for detailed documentation, but CSV is the source of truth.

### Task Status (30 seconds)

**Action**: Review `.orchestration/PROJECT_PLAN.csv` to check task assignments

```bash
# List tasks by status
python scripts/credctl.py task list --status "In Progress" --limit 10
python scripts/credctl.py task list --status "Planned" --priority Critical --limit 5
```

**Quick scan for**:
- [ ] **My assignments** - Tasks assigned to my specialization? _________________
- [ ] **Stale locks** - Any tasks locked >4 hours? _________________
- [ ] **Priorities** - What's high priority today? _________________

---

## Done!

**State**: "✅ Session started and context loaded. Ready to work."

**Total time**: 3 minutes

**You now have**:
- ✅ **Agent Specialization** declared (Frontend/Backend/AI/ML/QA/Data/Orchestration)
- ✅ **Unique Session_ID** for tracking all work
- ✅ **Recent context** from sessions, issues, changes, and tasks
- ✅ **Domain awareness** of relevant blockers and dependencies

**You may now**: Lock tasks, write code, run tests, update documentation

---

## Optional: Knowledge Base Review (30 seconds)

If time permits, scan relevant lessons from `.orchestration/KNOWLEDGE_BASE.csv`:

```bash
# List recent knowledge entries
python scripts/credctl.py knowledge list --limit 10

# Search for specific topics
python scripts/credctl.py knowledge search "AWS Bedrock"
python scripts/credctl.py knowledge search "React"
```

**By Specialization**:
- **Frontend**: React patterns, Next.js SSR, hydration issues
- **Backend**: FastAPI patterns, database schemas, API design
- **AI/ML**: AWS Bedrock, prompt engineering, document classification
- **QA**: Testing patterns, CI/CD issues, test automation
- **Data**: Migration patterns, seeding strategies, schema design
- **Orchestration**: Session tracking, workflow enforcement, governance

**Quick scan for**:
- [ ] Lessons from last 7 days relevant to my specialization? _________________
- [ ] Common pitfalls in my domain? _________________

---

## Remember for This Session

**Critical Requirements**:
1. **Include Session_ID in ALL commits**: `[Session: 20251108-223312]`
2. **Document as you go**: Log to CSV files using `credctl` commands
3. **Tag your work**: Include agent specialization in commit messages
4. **Dual tracking**: CSV files are primary, `.md` files provide detailed context

**Next**: Start working on your assigned tasks!
