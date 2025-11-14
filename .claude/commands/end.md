---
description: Quick session close - Minimal fallback to end tracked session
---

# Quick Session End

**Use this for fast session closure. For comprehensive cleanup, use /summary first.**

## Required Steps (30 seconds):

### 1. End tracked session (MANDATORY)
```bash
python scripts/credctl.py session end \
  --session-id [SESSION_ID] \
  --summary "[Brief: what was accomplished]" \
  --status [Complete|Failed|Suspended]
```

**Status guide:**
- `Complete` - Work finished successfully (use 90% of the time)
- `Failed` - Hit blocker, couldn't complete
- `Suspended` - Paused, will resume later

### 2. Commit changes (if code was modified)
```bash
git add .
git commit -m "[Session: SESSION_ID] Brief description

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

## When to Skip This Command

You can skip `/end` ONLY if:
- Read-only session < 5 minutes
- No code changes made
- No trackers/issues/knowledge created
- No tasks locked
- No CSV updates

**Otherwise, you MUST close the session** (compliance requirement).

---

## For Comprehensive Documentation

If your session was complex (>60 min, multiple phases, handoff needed):
1. Run `/summary` first to generate full documentation
2. `/summary` will automatically call `/end` for you

**Don't use both** - `/summary` includes session closure.
