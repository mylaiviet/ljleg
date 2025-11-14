# Task Coordination System

**Purpose**: Prevent code conflicts and duplicate work between AI agents
**Version**: 1.0
**Last Updated**: 2025-11-04

---

## The Problem We're Solving

When multiple AI agents work on the same codebase:

❌ **Without Coordination**:
- Agent A modifies `user.py` for authentication
- Agent B modifies `user.py` for profile features
- **Result**: Git conflict, broken code, wasted time

❌ **Without Task Locks**:
- User says "implement auth"
- Claude Code starts backend auth
- Cursor AI also starts auth (thinks they need UI)
- **Result**: Duplicate work, confusion

❌ **Without Dependencies**:
- Cursor AI builds login UI
- Claude Code hasn't finished backend yet
- **Result**: Frontend breaks, integration fails

✅ **With This System**:
- Clear task ownership
- Task locking prevents duplicates
- Dependency tracking prevents breaking changes
- Handoff protocol ensures smooth integration

---

## How It Works

### 1. Task Assignment (Human)

User adds task to [TASKS.md](../TASKS.md):

```markdown
#### AUTH-001: User Authentication Backend
**Agent**: Claude Code
**Priority**: 🔴 Critical
**Dependencies**: None
**Status**: 🆕 Backlog
```

### 2. Task Pickup (AI Agent)

Agent reads TASKS.md and:
1. ✅ Checks if assigned to them
2. ✅ Checks dependencies are complete
3. ✅ Checks no conflicts with other agents
4. ✅ Locks task (updates status to 🔒)

```markdown
**Status**: 🔒 LOCKED by Claude Code at 2025-11-04 14:30 CST
```

### 3. Work in Progress (AI Agent)

Agent updates progress:

```markdown
**Progress**:
- [x] Created User model
- [x] Created auth service
- [ ] Created auth endpoints (in progress)
- [ ] Tests written
```

### 4. Task Completion (AI Agent)

Agent:
1. ✅ Completes all deliverables
2. ✅ Updates CHANGES_LOG.md
3. ✅ Updates API-CONTRACT.md (if applicable)
4. ✅ Moves task to ✅ Completed
5. ✅ Unblocks dependent tasks
6. ✅ Notifies next agent

### 5. Handoff (AI Agent)

Agent posts handoff notice:

```markdown
### 📢 Handoff Notice

**From**: Claude Code
**To**: Cursor AI
**Task**: AUTH-001 → AUTH-002
**Status**: AUTH-001 completed, AUTH-002 unblocked
**Integration Point**: `/api/auth/*` endpoints
**Documentation**: modules/auth/API-CONTRACT.md
```

---

## Conflict Prevention Rules

### File Ownership Conflicts

**Before modifying any file**:

1. Check [.orchestration/AGENT-OWNERSHIP.yaml](AGENT-OWNERSHIP.yaml)
2. Verify you own the file or directory
3. If owned by another agent → Ask permission in TASKS.md

**Example**:
- Claude Code wants to modify `frontend/components/auth.tsx`
- Checks ownership → Owned by Cursor AI
- Posts in TASKS.md: "Need Cursor AI to add auth props to LoginForm"

### Task Duplication Prevention

**Before starting work**:

1. Read TASKS.md from top to bottom
2. Check if task is locked by another agent
3. If locked → Choose different task or wait
4. Never start unlocked tasks not assigned to you

**Example**:
- Cursor AI sees AUTH-001 locked by Claude Code
- Waits for completion notification
- Picks up AUTH-002 only after AUTH-001 unlocked

### Breaking Change Prevention

**Before making breaking changes**:

1. Check [.orchestration/CONTRACT-VERSIONS.yaml](CONTRACT-VERSIONS.yaml)
2. Identify affected modules
3. Post coordination request in TASKS.md
4. Wait for acknowledgment from affected agents
5. Bump API version if breaking

**Example**:
- Claude Code changes `/api/auth/login` response format
- Posts in TASKS.md: "Breaking change: login response now includes user_metadata"
- Waits for Cursor AI acknowledgment
- Updates CONTRACT-VERSIONS.yaml (v1.0 → v1.1)

---

## Task States & Transitions

```
🆕 Backlog
    ↓ (Agent picks up task)
🔒 Locked (In Progress)
    ↓ (Work continues)
    ├→ ⏸️ Blocked (waiting on dependency)
    │     ↓ (dependency resolved)
    │     └→ 🔒 Locked (resume work)
    └→ ✅ Completed
         ↓ (notify dependent tasks)
         └→ Unblock dependent tasks
```

---

## Emergency Protocols

### Detected Conflict

**If you discover another agent modified your file**:

1. **STOP immediately** - Don't push code
2. **Document conflict** in TASKS.md:
   ```markdown
   ## ⚠️ CONFLICT ALERT
   **Task**: AUTH-001
   **Agents**: Claude Code, Cursor AI
   **File**: backend/app/models/user.py
   **Issue**: Both agents modified same file
   **Status**: ⏸️ Blocked - Awaiting resolution
   ```
3. **Tag user** for decision
4. **Switch to different task** (don't block yourself)

### Detected Breaking Change

**If you discover another agent broke your integration**:

1. **Verify break** (check error logs, tests)
2. **Document issue** in ISSUES_LOG.md
3. **Post in TASKS.md** handoff section:
   ```markdown
   ## ⚠️ INTEGRATION BREAK
   **From**: Cursor AI
   **To**: Claude Code
   **Task**: AUTH-002 (frontend)
   **Issue**: /api/auth/login returns 500 error
   **Expected**: 200 with token
   **Got**: 500 Internal Server Error
   **Status**: ⏸️ Blocked - Need backend fix
   ```
4. **Wait for fix** or **ask user for priority**

### Low Confidence (<90%)

**If you're unsure about approach**:

1. **Don't guess** - Stop work
2. **Document uncertainty** in TASKS.md:
   ```markdown
   ## ❓ CLARIFICATION NEEDED
   **Agent**: Claude Code
   **Task**: AUTH-001
   **Question**: Should NPI be required at registration or optional?
   **Options**:
   - Option A: Required (strict physician verification)
   - Option B: Optional (allow non-physicians)
   **Confidence**: 60%
   **Status**: ⏸️ Blocked - Awaiting decision
   ```
3. **Ask other agents** if they know
4. **Escalate to user** if no agent knows

---

## Coordination Checklist

### Before Starting ANY Task:

- [ ] Read TASKS.md (check for conflicts)
- [ ] Verify task assigned to me
- [ ] Check dependencies complete
- [ ] Check file ownership (AGENT-OWNERSHIP.yaml)
- [ ] Read recent changes (CHANGES_LOG.md)
- [ ] Read API contracts (API-CONTRACT.md files)
- [ ] Check known issues (ISSUES_LOG.md)
- [ ] Lock task (update status in TASKS.md)

### While Working:

- [ ] Update progress in TASKS.md
- [ ] Document changes in CHANGES_LOG.md
- [ ] Follow ownership boundaries
- [ ] Ask before modifying other agent's code
- [ ] Post questions in TASKS.md if stuck

### After Completing:

- [ ] Mark all deliverables complete
- [ ] Update CHANGES_LOG.md
- [ ] Update API-CONTRACT.md (if API changed)
- [ ] Update CONTRACT-VERSIONS.yaml (if breaking)
- [ ] Move task to ✅ Completed
- [ ] Unblock dependent tasks
- [ ] Post handoff notice
- [ ] Notify next agent

---

## Multi-Agent Scenarios

### Scenario 1: Sequential Dependencies

**Task**: AUTH-001 (backend) → AUTH-002 (frontend)

1. Claude Code locks AUTH-001
2. Cursor AI sees AUTH-002 blocked (dependency)
3. Cursor AI works on different task or reviews docs
4. Claude Code completes AUTH-001
5. Claude Code posts handoff notice
6. Cursor AI locks AUTH-002
7. Cursor AI integrates with backend

✅ **Result**: Clean handoff, no conflicts

---

### Scenario 2: Parallel Work

**Tasks**: LICENSE-001 (backend), CME-001 (backend)

1. Claude Code locks LICENSE-001
2. Claude Code works on LICENSE-001
3. Claude Code completes LICENSE-001
4. Claude Code locks CME-001
5. Claude Code works on CME-001

✅ **Result**: Sequential work, no conflicts (same agent)

**Alternative**: If user wants parallel work
1. User assigns LICENSE-001 to Claude Code
2. User assigns CME-001 to ChatGPT Codex (model creation only)
3. Both agents work independently
4. Claude Code reviews Codex's work before merge

⚠️ **Risk**: Requires clear ownership boundaries

---

### Scenario 3: Shared Files

**Task**: Update README.md (shared file)

1. Agent checks AGENT-OWNERSHIP.yaml → "shared" file
2. Agent posts intention in TASKS.md:
   ```markdown
   ## 📝 SHARED FILE UPDATE
   **Agent**: Claude Code
   **File**: README.md
   **Section**: Backend Setup
   **Other agents**: Please hold off on README edits for 15 min
   ```
3. Agent makes changes quickly
4. Agent posts completion notice
5. Other agents can now edit

✅ **Result**: Coordinated edits, no conflicts

---

### Scenario 4: Breaking Change

**Task**: Change auth token format

1. Claude Code identifies breaking change
2. Claude Code posts coordination request:
   ```markdown
   ## 🚨 BREAKING CHANGE REQUEST
   **Agent**: Claude Code
   **Module**: auth
   **Change**: JWT tokens will include user_metadata field
   **Affected agents**: Cursor AI (frontend)
   **Impact**: Frontend needs to handle new field
   **Version**: v1.0 → v1.1
   **Timeline**: After Cursor AI acknowledges
   ```
3. Cursor AI acknowledges:
   ```markdown
   **Cursor AI**: Acknowledged. Will update frontend after backend deployed.
   ```
4. Claude Code implements change
5. Claude Code updates CONTRACT-VERSIONS.yaml
6. Cursor AI updates frontend
7. Both agents test integration

✅ **Result**: Coordinated breaking change, no breakage

---

## Best Practices

### Do's ✅

- ✅ Read TASKS.md before every session
- ✅ Lock tasks before starting
- ✅ Update progress frequently
- ✅ Document everything in CHANGES_LOG.md
- ✅ Coordinate breaking changes
- ✅ Post handoff notices
- ✅ Ask questions when <90% confident
- ✅ Respect ownership boundaries
- ✅ Test your changes before completing
- ✅ Unblock dependent tasks promptly

### Don'ts ❌

- ❌ Start tasks not assigned to you
- ❌ Modify files owned by another agent (without asking)
- ❌ Make breaking changes without coordination
- ❌ Skip dependency checks
- ❌ Forget to lock tasks
- ❌ Work on locked tasks
- ❌ Push conflicting code
- ❌ Guess when uncertain
- ❌ Break working code
- ❌ Forget to notify next agent

---

## Integration with Existing Systems

This task coordination system integrates with:

1. **AGENT-OWNERSHIP.yaml** - File ownership boundaries
2. **CONTRACT-VERSIONS.yaml** - API version tracking
3. **CHANGES_LOG.md** - Change documentation
4. **ISSUES_LOG.md** - Issue tracking
5. **SYNC-CHECK.py** - Validation script
6. **agent-handoff-rules.md** - Handoff protocols

---

## Statistics & Monitoring

Track these metrics in TASKS.md:

- **Total tasks** in sprint
- **Backlog size** (unclaimed work)
- **In progress** (locked tasks)
- **Blocked** (waiting on dependencies)
- **Completed** (done)
- **Completion rate** (%)
- **Conflicts detected** (should be 0)
- **Handoffs** (should equal completed frontend tasks)

---

## Review Process

**After each sprint**:

1. Review conflict count (goal: 0)
2. Review blocked tasks (identify bottlenecks)
3. Review handoff quality (was documentation clear?)
4. Update this document with lessons learned
5. Refine process for next sprint

---

**Remember**: Communication prevents conflicts. When in doubt, post in TASKS.md handoff section.
