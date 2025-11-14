---
description: Generate comprehensive end-of-session summary report
---

# Comprehensive Session Summary

**Use this for complex sessions (>60 min) that need detailed documentation.**

For quick sessions (<60 min), use `/end` instead.

---

## Step 1: View Session Activity (2 min)

```bash
# View TDD progress
python scripts/tdd_dashboard.py --open

# List session artifacts
python scripts/credctl.py tracker list --session-id [SESSION_ID]
python scripts/credctl.py issue list --session-id [SESSION_ID]
python scripts/credctl.py knowledge list --session-id [SESSION_ID]
```

---

## Step 2: Record Metrics (1 min)

```bash
python scripts/credctl.py metrics record
```

---

## Step 3: Create Session Summary Document (5 min)

Create `SESSIONS/[SESSION_ID]_SUMMARY.md` using this template:

```markdown
# Session Summary: [SESSION_ID]

**Agent**: [Name/Specialization]
**Duration**: [X minutes]
**Status**: [Complete/Failed/Suspended]

---

## Tasks Completed
- Task 1: [Title] → [Complete/In Progress/Blocked]
- Task 2: ...

## Issues Logged & Resolved
- Issue #1: [Title] → [Resolution]
- Issue #2: [Title] → [Still Open - Blocker]

## New Trackers Created
- TRK_XXX: [Title] → [Type] → [Priority]

## Knowledge Learned
- **[Topic 1]**: [Key insight]
- **[Topic 2]**: [Solution discovered]

## TDD Progress
- Red Phase: [X tests written]
- Green Phase: [X tests passing]
- Refactor Phase: [Changes made]
- Final Coverage: [X%]

## Files Modified
[List from git status]

## Metrics Snapshot
- Tasks completed: X
- Issues resolved: X
- Knowledge items: X
- Test coverage: X%

## Next Steps
- [ ] TODO 1: [What's next]
- [ ] Blockers: [Critical items]

## Audit Trail
- Commits: [List SHAs]
- CSVs updated: SESSIONS.csv, TRACKERS.csv, ISSUES_LOG.csv, KNOWLEDGE_BASE.csv
```

---

## Step 4: Validate Data (1 min)

```bash
python scripts/credctl.py validate all
```

Fix any validation errors before proceeding.

---

## Step 5: End Session (30 sec)

```bash
python scripts/credctl.py session end \
  --session-id [SESSION_ID] \
  --summary "[One sentence summary]" \
  --status Complete
```

---

## Step 6: Commit Summary (30 sec)

```bash
git add SESSIONS/[SESSION_ID]_SUMMARY.md
git commit -m "[Session: SESSION_ID] Session summary

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

## When to Use `/summary`

**Use this command when:**
- ✅ Session > 60 minutes
- ✅ Multi-phase work (multiple TDD cycles)
- ✅ Created 5+ trackers/issues/knowledge items
- ✅ Major architectural changes
- ✅ Production deployments
- ✅ Handoff needed to another agent

**Skip (use `/end` instead) when:**
- ❌ Session < 60 minutes
- ❌ Single-focus work (1 bug fix, 1 feature)
- ❌ Routine fixes

---

## Quick Reference

| Session Type | Duration | Command |
|--------------|----------|---------|
| Quick fix | <20 min | `/end` |
| Feature work | 20-60 min | `/end` |
| Complex work | >60 min | `/summary` |
| Multi-phase | >90 min | `/summary` |
| Deployment | Any | `/summary` |

**Total time to complete**: ~10 minutes
