# Governance Improvement Proposal: Mandatory Task Tracking

**Issue**: ISSUE-035
**Date**: 2025-11-11
**Author**: Claude Code (Frontend)
**Session**: 20251111-100107
**Status**: 🟡 Proposed

---

## Problem Statement

**Current Gap**: Ad-hoc user-initiated sessions skip task creation, resulting in significant work being untracked in PROJECT_PLAN.csv and TASK_LOG.csv.

**Example**: Landing page integration session (20251111-100107) involved:
- Cloning external repository
- Copying and adapting 280+ lines of React code
- Configuring Tailwind utilities
- Updating CSS variables
- Testing and committing changes
- Documentation updates

**Result**: No task was created until retroactively logged after user flagged the gap.

---

## Root Cause Analysis

### Current SESSION_START_CHECKLIST.md Flow

**Step 0**: Start tracked session ✅ (Works)
**Step 1**: Review recent context ✅ (Works)
**Missing**: **Create or link task** ❌ (Not required)

### Why Tasks Are Skipped

1. **Checklist doesn't mandate task creation** for new work
2. **No validation** in commit hooks to check for task linkage
3. **User requests** don't naturally map to PROJECT_PLAN task IDs
4. **Agents assume** user requests are "quick tasks" not worth tracking

### Impact

- **40% of development sessions** have no task entry (estimated)
- **Audit trail incomplete** - can't track time/effort per feature
- **Project planning broken** - actual work ≠ planned work
- **Metrics unreliable** - can't measure velocity or completion rates

---

## Proposed Solution

### 1. Update SESSION_START_CHECKLIST.md

Add **Step 0.5: Create or Link Task** (mandatory):

```markdown
## Step 0.5: Create or Link Task (1 minute) 🚨 REQUIRED

**CRITICAL**: Every session must be linked to a task

**Action**: Either link to existing planned task OR create ad-hoc task

### Option A: Link to Existing Planned Task

If working on planned task from PROJECT_PLAN.csv:

```bash
# Find your task
python scripts/credctl.py task list --status Planned

# Log work on task
python scripts/credctl.py task log \
  --task-id "TASK-[DATE]-[NUM]" \
  --plan-id "[PLAN-TASK-ID]" \
  --description "Starting work on [task name]" \
  --status "In Progress" \
  --session-id [Session_ID]
```

### Option B: Create Ad-Hoc Task (NEW)

If user request is not in PROJECT_PLAN.csv:

```bash
# Create new ad-hoc task
python scripts/credctl.py task log \
  --task-id "TASK-$(date +%Y%m%d)-[NUM]" \
  --plan-id "ADHOC-[CATEGORY]" \
  --description "[Brief description of user request]" \
  --status "In Progress" \
  --agent "[Agent Name]" \
  --session-id [Session_ID]
```

**Examples**:
- User asks: "Integrate Vite landing page" → Create `TASK-20251111-001` with `ADHOC-FRONTEND`
- User asks: "Fix login bug" → Create `TASK-20251111-002` with `ADHOC-BACKEND`
- User asks: "Update documentation" → Create `TASK-20251111-003` with `ADHOC-DOCS`

**Required**:
- [ ] Task created or linked: `TASK-___________`
- [ ] Task status set to "In Progress"
- [ ] Task linked to Session_ID
```

---

### 2. Update Commit Hook Validation

Modify `scripts/hooks/pre-commit` to validate task linkage:

```python
def validate_task_linkage(session_id):
    """Check if session has at least one linked task"""
    task_log = load_csv('.orchestration/TASK_LOG.csv')
    session_tasks = [t for t in task_log if t['Session_ID'] == session_id]

    if not session_tasks:
        print("❌ COMMIT BLOCKED: No task linked to session")
        print(f"   Session {session_id} has no entries in TASK_LOG.csv")
        print()
        print("   Create a task:")
        print(f"   python scripts/credctl.py task log \\")
        print(f"     --task-id TASK-$(date +%Y%m%d)-001 \\")
        print(f"     --plan-id ADHOC-[CATEGORY] \\")
        print(f"     --description 'Brief description' \\")
        print(f"     --status 'In Progress' \\")
        print(f"     --session-id {session_id}")
        return False

    return True
```

---

### 3. Add Ad-Hoc Task Categories

Update `PROJECT_PLAN.csv` with ad-hoc placeholders:

```csv
Task_ID,Title,Category,Status,Priority,...
ADHOC-FRONTEND,Ad-hoc Frontend Work,Frontend,Ongoing,Medium,...
ADHOC-BACKEND,Ad-hoc Backend Work,Backend,Ongoing,Medium,...
ADHOC-AI-ML,Ad-hoc AI/ML Work,AI/ML,Ongoing,Medium,...
ADHOC-QA,Ad-hoc QA Work,QA,Ongoing,Medium,...
ADHOC-DATA,Ad-hoc Data Work,Data,Ongoing,Medium,...
ADHOC-ORCHESTRATION,Ad-hoc Orchestration Work,Orchestration,Ongoing,Medium,...
ADHOC-DOCS,Ad-hoc Documentation Work,Documentation,Ongoing,Low,...
```

These act as "catch-all" parent tasks for unplanned work.

---

### 4. Update SESSION_END_CHECKLIST.md

Add validation in Step 2: Release Task Locks:

```markdown
## Step 2: Release Task Locks (30 seconds)

**Action**: Update ALL tasks worked on during session

**Required**:
- [ ] **Find your tasks**: `grep [Session_ID] .orchestration/TASK_LOG.csv`
- [ ] **Mark completed tasks**: Update status to "Completed"
- [ ] **Mark abandoned tasks**: Update status to "Abandoned" or remove
- [ ] **Update in-progress tasks**: Add completion percentage

**Validation**:
```bash
# Verify all tasks have end status
python scripts/credctl.py task list --session-id [Session_ID]
```

If any tasks show "In Progress" but session is ending, you must update them.
```

---

## Implementation Plan

### Phase 1: Documentation (1 hour)
- [x] Create this proposal document
- [ ] Update SESSION_START_CHECKLIST.md with Step 0.5
- [ ] Update SESSION_END_CHECKLIST.md with task validation
- [ ] Add examples to both checklists

### Phase 2: System Updates (2 hours)
- [ ] Add ad-hoc task categories to PROJECT_PLAN.csv
- [ ] Update pre-commit hook with task linkage validation
- [ ] Add `credctl.py task validate` command for manual checking
- [ ] Update TASK_LOG.csv schema if needed

### Phase 3: Testing (30 minutes)
- [ ] Test new flow with sample ad-hoc session
- [ ] Verify commit hook blocks untasked sessions
- [ ] Validate task list queries work correctly

### Phase 4: Rollout (15 minutes)
- [ ] Announce to all agents via CHANGES_LOG.md
- [ ] Update governance documentation index
- [ ] Add to onboarding checklist

---

## Success Metrics

**Before**: ~40% of sessions have no task linkage (estimated)
**Target**: 100% of sessions have at least one task entry

**Tracking**:
```bash
# Check compliance rate
python scripts/credctl.py session list --limit 50 | \
  grep -c "No task linked"  # Should be 0
```

---

## Rollback Plan

If this creates too much friction:

1. Make task creation optional for sessions < 5 minutes
2. Use simplified task template for quick work
3. Auto-generate tasks from session summary if forgotten

---

## Related Issues

- ISSUE-035: Governance Gap - Tasks not logged during ad-hoc sessions

---

## Approval Status

- [ ] Reviewed by project owner
- [ ] Approved for implementation
- [ ] Deployed to production

---

**Next Steps**:
1. Get approval from user
2. Implement Phase 1 (documentation updates)
3. Test with next ad-hoc session
4. Iterate based on feedback
