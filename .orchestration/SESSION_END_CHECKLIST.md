# Session End Protocol

**Purpose**: Clean exit, proper handoffs, documentation, and close tracked session

**Time Limit**: 3-5 minutes maximum

---

## Step 1: Log Knowledge Learned (1 minute)

**Action**: Document any lessons, patterns, or discoveries from this session

**Only if you learned something valuable**:

```bash
python scripts/credctl.py knowledge add \
  --category "[Architecture|Testing|Debugging|Performance|Security|DevOps]" \
  --lesson "[Brief lesson learned]" \
  --context "[What was the situation]" \
  --impact "[High|Medium|Low]"
```

**Example**:
```bash
python scripts/credctl.py knowledge add \
  --category "Testing" \
  --lesson "PIL type hints need TYPE_CHECKING guard to prevent runtime errors" \
  --context "CI pipeline failed due to optional dependency import" \
  --impact "Medium"
```

**Log if you**:
- [ ] Discovered a bug pattern or root cause
- [ ] Found a workaround or solution to a blocker
- [ ] Identified a performance optimization
- [ ] Learned about system architecture or design
- [ ] Uncovered a security issue or best practice

**Skip if**:
- Session was routine work with no new discoveries
- Session was <5 minutes
- Read-only research with no insights

---

## Step 2: Release Task Locks (30 seconds)

**Action**: Update task status in `.orchestration/PROJECT_PLAN.csv` using credctl

**Required**:
- [ ] **Complete tasks** - Update status from `In Progress` to `✅ Completed`
- [ ] **Abandon tasks** - Update status from `In Progress` back to `Planned`
- [ ] **Update progress** - Add notes if task partially complete

```bash
# Update task status to completed
python scripts/credctl.py task update \
  --task-id [TASK-ID] \
  --status "Completed" \
  --notes "[Brief completion notes]"

# Or manually edit PROJECT_PLAN.csv if needed
```

**Note**: Tasks are tracked in `PROJECT_PLAN.csv`, not in a separate `TASKS.md` file

---

## Step 3: Document Changes (1 minute)

**Action**: Add entry to `.orchestration/CHANGES_LOG.md` (detailed) and `.orchestration/CHANGES_LOG.csv` (tracking)

**Required if you**:
- Changed any APIs, schemas, or interfaces
- Modified configuration files
- Added new dependencies
- Completed a significant feature

**Primary Documentation** - Add detailed entry to `.orchestration/CHANGES_LOG.md`:
```markdown
### [timestamp] - [Agent Name] (Session: [Session_ID])

#### [Feature/Fix/Refactor] - Brief Title

**Module**: [Module/Component affected]
**Status**: ✅ COMPLETED
**Agent Specialization**: [Frontend|Backend|AI/ML|QA|Data|Orchestration]

**Problem/Context**: What was the issue or requirement

**Solution Implemented**: What was done

**Files Modified**: List of changed files

**Testing/Impact**: How to verify or what changed
```

**CSV Tracking** - Entry will be added to `CHANGES_LOG.csv` automatically, or use:
```bash
# Future command (if implemented)
python scripts/credctl.py change log \
  --module "[Module]" \
  --summary "[Brief summary]" \
  --session-id [Session_ID]
```

**Note**: Both `.md` (detailed) and `.csv` (tracking) files are maintained in parallel

---

## Step 4: Log Issues (30 seconds)

**Action**: Log to `.orchestration/ISSUES_LOG.csv` using credctl if you discovered new issues

**Log if you encountered**:
- [ ] **Blockers** - Unresolved issues that prevent progress
- [ ] **Bugs** - New bugs discovered
- [ ] **Technical debt** - Code that needs refactoring
- [ ] **Workarounds** - Temporary solutions that need permanent fixes

```bash
# Log a new issue
python scripts/credctl.py issue log \
  --title "[Issue title]" \
  --module "[Affected module]" \
  --severity "[Critical|High|Medium|Low]" \
  --description "[Detailed description]" \
  --session-id [Session_ID]
```

**Optional Detailed Documentation** - For complex issues, also add to `.orchestration/ISSUES_LOG.md`:
```markdown
### ISSUE-XXX: Issue Title

**Date**: [timestamp]
**Session ID**: [Session_ID]
**Agent**: [Your name] ([Specialization])
**Module**: [Affected module]
**Severity**: [Critical|High|Medium|Low]
**Status**: [🔴 OPEN|⚠️ INVESTIGATING|✅ RESOLVED]

**Symptoms**:
- What you observed

**Root Cause**:
- What's causing it (if known)

**Next Steps**:
- What needs to happen to resolve
```

**Note**: CSV is primary tracking, `.md` for detailed context

---

## Step 5: Handoff (if applicable)

**Action**: Only if another agent/developer needs to continue your work

**Required**:
- [ ] Post handoff notice in `.orchestration/CHANGES_LOG.md`
- [ ] Update task assignment in `PROJECT_PLAN.csv` if needed
- [ ] Clearly state what's done and what's next
- [ ] List any blockers or dependencies
- [ ] Tag which specialization should pick up the work

```bash
# Optionally update task assignment
python scripts/credctl.py task update \
  --task-id [TASK-ID] \
  --status "In Progress" \
  --notes "Handoff to [Target Agent]: [Context]"
```

**Handoff Notice Format** - Add to `.orchestration/CHANGES_LOG.md`:
```markdown
### 📢 Handoff Notice - [Session_ID]

**From**: [Your name] ([Your Specialization])
**To**: [Target Specialization - Frontend|Backend|AI/ML|QA|Data|Orchestration]
**Task**: [Task ID/description]
**Status**: [What's complete]
**Next Steps**: [What needs to be done]
**Blockers**: [Any issues]
**Files Changed**: [List of modified files]
**Context**: [Important notes for next agent]
```

**Example**:
```markdown
### 📢 Handoff Notice - 20251108-223312

**From**: Claude Code (Backend)
**To**: Frontend Agent
**Task**: Documents API endpoint created
**Status**: Backend API complete with full CRUD operations
**Next Steps**: Create frontend hooks and UI components to consume `/api/documents`
**Blockers**: None
**Files Changed**: backend/app/routers/documents.py
**Context**: API follows same pattern as licenses and CME endpoints
```

---

## Step 6: Commit and Push (if needed)

**Action**: Ensure code changes are saved with Session_ID and agent specialization

**CRITICAL**: Include Session_ID and specialization in commit message for traceability

```bash
# Review changes
git status

# Commit with Session_ID and specialization
git add .
git commit -m "[Session: SESSION_ID] [Specialization] Brief description

Detailed explanation if needed.

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>"

# Push if on shared branch
git push
```

**Example - Backend Agent**:
```bash
git commit -m "[Session: 20251108-223312] [Backend] Create documents API endpoint

Added CRUD operations for documents in backend/app/routers/documents.py
Registered router in main.py

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>"
```

**Example - AI/ML Agent**:
```bash
git commit -m "[Session: 20251108-143511] [AI/ML] Fix application form misclassification

Updated AWS Bedrock classification prompts to distinguish applications from certificates
Added explicit CRITICAL instructions to prevent false positives

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>"
```

**Checklist**:
- [ ] Review uncommitted changes: `git status`
- [ ] Commit with Session_ID and specialization if work is complete
- [ ] Push if on shared branch
- [ ] OR create stash if work is incomplete: `git stash save "WIP: [Session: SESSION_ID] [Specialization] description"`

---

## Step 7: End Tracked Session (30 seconds) 🚨 REQUIRED

**CRITICAL**: Close the session in tracking system

```bash
python scripts/credctl.py session end \
  --session-id [Session_ID from Step 0 of start] \
  --summary "[Brief summary of what was accomplished]" \
  --status [Complete|Failed|Suspended]
```

**Example**:
```bash
python scripts/credctl.py session end \
  --session-id SES_20251108_143022_DEV \
  --summary "Successfully implemented session tracking hooks and checklists" \
  --status Complete
```

**Status Guidelines**:
- **Complete**: All goals achieved, no blockers
- **Failed**: Hit blockers, couldn't achieve goals
- **Suspended**: Partially complete, will resume later

**Required**:
- [ ] Session ended with proper status
- [ ] Summary accurately reflects work done
- [ ] Session_ID matches the one from session start

**What this does**:
- Updates `.orchestration/SESSIONS.csv` with end timestamp
- Records final status and summary
- Completes audit trail for this session

---

## Done!

**State**: "✅ Session cleanup complete. Session properly closed. Safe to exit."

**Total time**: 3-5 minutes

---

## Quick Reference

**Skip cleanup only if**:
- Session lasted <5 minutes
- No code changes were made
- No tasks were locked
- Read-only research session

**Always cleanup if**:
- You locked any tasks
- You made code changes
- You discovered issues/blockers
- You changed APIs or configs
