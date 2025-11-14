# Multi-Agent Workflow Summary

**Purpose**: Visual guide for coordinating Claude Code, Cursor AI, and ChatGPT Codex
**Date**: 2025-11-04
**Status**: Active

---

## Quick Start

### As a Human:
1. Open [TASKS.md](TASKS.md)
2. Create tasks with clear assignments
3. Review daily for gridlocks
4. Reassign stalled tasks

### As Claude Code (this agent):
1. Open [TASKS.md](TASKS.md)
2. Find "Agent: Claude Code" tasks
3. Lock task before starting
4. Complete and handoff to next agent

---

## Visual Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                     USER (Orchestrator)                      │
│  • Creates tasks in TASKS.md                                 │
│  • Assigns agents                                            │
│  • Breaks gridlocks                                          │
└──────────────┬──────────────────────────────────────────────┘
               │
               ├─────────────┬─────────────┬─────────────┐
               │             │             │             │
               ▼             ▼             ▼             ▼
    ┌──────────────┐  ┌──────────┐  ┌──────────┐  ┌─────────────┐
    │ Claude Code  │  │Cursor AI │  │  Codex   │  │  TASKS.md   │
    │  (Backend)   │  │(Frontend)│  │ (Scripts)│  │   (Queue)   │
    └──────┬───────┘  └────┬─────┘  └────┬─────┘  └──────┬──────┘
           │               │             │                │
           │               │             │                │
    ┌──────▼────────────────▼─────────────▼────────────────▼──────┐
    │                   Coordination Layer                         │
    │  • AGENT-OWNERSHIP.yaml (file boundaries)                   │
    │  • CONTRACT-VERSIONS.yaml (API versions)                    │
    │  • TASK-COORDINATION.md (rules)                             │
    └──────────────────────────────────────────────────────────────┘
           │               │             │
           │               │             │
    ┌──────▼──────┐  ┌────▼─────┐  ┌────▼─────┐
    │  backend/** │  │frontend/**│  │scripts/**│
    │   (Code)    │  │  (Code)   │  │  (Code)  │
    └─────────────┘  └──────────┘  └──────────┘
```

---

## Decision Tree: Can I Start This Task?

```
START
  │
  ├─→ Read TASKS.md
  │
  ├─→ Is task assigned to me? ────NO──→ STOP (Don't start)
  │                  │
  │                 YES
  │                  │
  ├─→ Is task locked by another agent? ──YES──→ STOP (Choose different task)
  │                  │
  │                 NO
  │                  │
  ├─→ Are dependencies complete? ──NO──→ STOP (Mark as ⏸️ Blocked)
  │                  │
  │                 YES
  │                  │
  ├─→ Do I own the files? ──NO──→ ASK (Post in TASKS.md)
  │                  │
  │                 YES
  │                  │
  ├─→ Am I >90% confident? ──NO──→ ASK (Post question)
  │                  │
  │                 YES
  │                  │
  └─→ ✅ LOCK TASK and START WORK
```

---

## Typical Task Flow

### Week 1 Example: Authentication Feature

```
┌─────────────────────────────────────────────────────────────┐
│ Phase 1: Backend (Claude Code)                              │
│                                                              │
│ AUTH-001: User Authentication Backend                       │
│ Status: 🆕 Backlog → 🔒 Locked → ✅ Completed                │
│ Time: 2-3 hours                                             │
│                                                              │
│ Tasks:                                                       │
│ • Create User model                                         │
│ • Create auth service                                       │
│ • Create API endpoints                                      │
│ • Write API-CONTRACT.md                                     │
│ • Post handoff notice                                       │
└─────────────────────────────────────────────────────────────┘
                       │
                       │ Handoff Notice Posted
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 2: Frontend (Cursor AI)                               │
│                                                              │
│ AUTH-002: Authentication UI                                 │
│ Status: ⏸️ Blocked → 🆕 Backlog → 🔒 Locked → ✅ Completed    │
│ Time: 2-3 hours                                             │
│                                                              │
│ Tasks:                                                       │
│ • Read API-CONTRACT.md                                      │
│ • Build login/register pages                                │
│ • Create auth context                                       │
│ • Test integration                                          │
│ • Post completion notice                                    │
└─────────────────────────────────────────────────────────────┘
                       │
                       │ Both Complete
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Phase 3: Testing (Codex)                                    │
│                                                              │
│ AUTH-003: Integration Tests                                 │
│ Status: ⏸️ Blocked → 🆕 Backlog → 🔒 Locked → ✅ Completed    │
│ Time: 1 hour                                                │
│                                                              │
│ Tasks:                                                       │
│ • Generate test fixtures                                    │
│ • Run all tests                                             │
│ • Generate coverage report                                  │
└─────────────────────────────────────────────────────────────┘
```

---

## Conflict Prevention Examples

### ✅ GOOD: Clear Ownership, No Overlap

```
Claude Code works on:
  backend/app/models/user.py       ✅ Owns backend/**
  backend/app/routers/auth.py      ✅ Owns backend/**

Cursor AI works on:
  frontend/components/login.tsx    ✅ Owns frontend/**
  frontend/hooks/use-auth.ts       ✅ Owns frontend/**

Result: No conflicts, parallel work
```

### ❌ BAD: Shared File, No Coordination

```
Claude Code edits:
  README.md (backend section)      ⚠️ Shared file

Cursor AI edits:
  README.md (frontend section)     ⚠️ Shared file

Result: Git conflict if not coordinated!

Solution: Post coordination notice in TASKS.md
```

### ✅ GOOD: Coordinated Shared File

```
Claude Code posts:
  "🔄 Editing README.md backend section, done in 10 min"

Cursor AI sees notice:
  "👍 Acknowledged, will wait for your completion"

Claude Code completes:
  "✅ README.md backend section updated"

Cursor AI starts:
  "🔒 Now editing README.md frontend section"

Result: No conflicts, sequential edits
```

---

## Gridlock Prevention

### Scenario 1: Circular Dependency (BAD)

```
❌ DON'T DO THIS:

AUTH-001 (backend): Create login API
  Depends on: AUTH-002 (need UI design first)

AUTH-002 (frontend): Create login UI
  Depends on: AUTH-001 (need API first)

Result: GRIDLOCK - Both blocked forever
```

**Solution**:
```
✅ DO THIS:

AUTH-001 (backend): Create login API
  Depends on: None (define API contract first)

AUTH-002 (frontend): Create login UI
  Depends on: AUTH-001 (logical flow)

Result: AUTH-001 → AUTH-002 (clean handoff)
```

### Scenario 2: Agent Unavailable (BAD)

```
❌ DON'T DO THIS:

INFRA-001: Deploy to AWS
  Agent: Claude Code
  Status: 🆕 Backlog

But Claude Code is only in VSCode, not this Cursor session.

Result: Task orphaned, never gets done
```

**Solution**:
```
✅ DO THIS:

Option A: Reassign
INFRA-001: Deploy to AWS
  Agent: ~~Claude Code~~ → User (manual deploy)

Option B: Change IDE
  Switch to VSCode where Claude Code is available
  Claude Code locks and completes task

Result: Task gets done
```

### Scenario 3: Unassigned Task (BAD)

```
❌ DON'T DO THIS:

SECURITY-001: Implement OAuth
  Agent: TBD
  Status: 🆕 Backlog

Result: All agents wait for someone else to pick it up
```

**Solution**:
```
✅ DO THIS:

SECURITY-001: Implement OAuth
  Agent: Claude Code (backend security expert)
  Status: 🆕 Backlog

Result: Claude Code knows it's their responsibility
```

---

## Daily Health Check (5 minutes)

### For Users:

Run this checklist daily:

```markdown
# TASKS.md Health Check - 2025-11-04

## 1. Stalled Tasks (locked >4 hours)
- [ ] None found ✅
- [ ] AUTH-001: Locked by Claude Code for 6 hours ⚠️
  → Action: Ask Claude Code for status update

## 2. Blocked Tasks (>24 hours)
- [ ] None found ✅
- [ ] AUTH-002: Blocked for 30 hours ⚠️
  → Action: Check if AUTH-001 is actually complete

## 3. Unassigned Tasks
- [ ] None found ✅
- [ ] SECURITY-001: Agent TBD ⚠️
  → Action: Assign to Claude Code

## 4. Circular Dependencies
- [ ] None detected ✅
- [ ] AUTH-001 ↔ AUTH-002 circular ⚠️
  → Action: Break circular dependency

## 5. Agent Availability
- [ ] Claude Code: Available ✅
- [ ] Cursor AI: Available ✅
- [ ] Codex: Available ✅

## 6. Completion Progress
- Total tasks: 10
- Completed: 3 (30%)
- In progress: 2 (20%)
- Blocked: 1 (10%)
- Backlog: 4 (40%)
```

---

## Communication Patterns

### Pattern 1: Sequential Handoff (Backend → Frontend)

```markdown
# In TASKS.md

### 📢 Handoff Notice

**From**: Claude Code
**To**: Cursor AI
**Task**: AUTH-001 → AUTH-002
**Timestamp**: 2025-11-04 16:45 CST

**Status**: ✅ AUTH-001 completed, AUTH-002 unblocked

**What I built**:
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/refresh
- GET /api/auth/me

**Integration Details**:
- Base URL: http://localhost:8000
- Auth header: Bearer {access_token}
- Token expiry: 30 minutes
- Full docs: modules/auth/API-CONTRACT.md

**Testing**:
- 72 tests passing
- Coverage: 75%
- Manual test: curl examples in MODULE-README.md

**Notes**:
- User metadata is optional at registration
- NPI is required (exactly 10 digits)
- Password must be 8+ chars with upper/lower/digit
```

### Pattern 2: Parallel Work (Different Modules)

```markdown
# In TASKS.md

### 📢 Parallel Work Notice

**Agents**: Claude Code, Cursor AI
**Timestamp**: 2025-11-04 10:00 CST

**Claude Code**:
- Working on: LICENSE-001 (backend/app/models/license.py)
- ETA: 2 hours
- No conflicts with frontend

**Cursor AI**:
- Working on: CME-002 (frontend/components/cme-list.tsx)
- ETA: 2 hours
- No conflicts with backend

**Coordination**:
- Different modules ✅
- Different files ✅
- No shared dependencies ✅
- Parallel work approved ✅
```

### Pattern 3: Conflict Resolution

```markdown
# In TASKS.md

## ⚠️ CONFLICT DETECTED

**Task**: README-001 (Update README)
**Agents**: Claude Code, Cursor AI (both edited same file)
**File**: README.md
**Detected**: 2025-11-04 17:00 CST

**Conflict Details**:
- Claude Code added backend setup section
- Cursor AI added frontend setup section
- Same time, different sections
- Git merge conflict

**Resolution**:
1. Claude Code: Pushed backend section first
2. Cursor AI: Pull latest, resolve conflict, add frontend section
3. User: Review merged README.md
4. Lesson: Post coordination notice before editing shared files

**Status**: ✅ Resolved at 17:15 CST
```

---

## Key Takeaways

### ✅ DO:
1. **Read TASKS.md first** - Every session, every time
2. **Lock tasks before starting** - Prevent duplicate work
3. **Check dependencies** - Ensure prerequisites complete
4. **Verify file ownership** - Stay in your lane
5. **Post handoff notices** - Enable next agent
6. **Update progress** - Keep TASKS.md current
7. **Ask when unsure** - <90% confidence = escalate

### ❌ DON'T:
1. **Don't skip task coordination** - Causes conflicts
2. **Don't work on locked tasks** - Duplicate work
3. **Don't create circular dependencies** - Causes gridlock
4. **Don't leave tasks unassigned** - Orphaned work
5. **Don't edit other agent's files** - Breaking changes
6. **Don't assume availability** - Check IDE session
7. **Don't guess requirements** - Ask for clarification

---

## System Files Reference

### Core Coordination Files:
- **[TASKS.md](TASKS.md)** - Task queue (read first)
- **[CHANGES_LOG.md](CHANGES_LOG.md)** - Change history
- **[ISSUES_LOG.md](ISSUES_LOG.md)** - Known issues

### Configuration Files:
- **[.orchestration/AGENT-OWNERSHIP.yaml](.orchestration/AGENT-OWNERSHIP.yaml)** - File ownership
- **[.orchestration/CONTRACT-VERSIONS.yaml](.orchestration/CONTRACT-VERSIONS.yaml)** - API versions
- **[.orchestration/TASK-COORDINATION.md](.orchestration/TASK-COORDINATION.md)** - Detailed rules

### Agent Config Files:
- **[.ai/agents/claude-code-config.md](.ai/agents/claude-code-config.md)** - Claude Code config
- **[.ai/agents/cursor-ai-config.md](.ai/agents/cursor-ai-config.md)** - Cursor AI config
- **[.ai/agents/codex-config.md](.ai/agents/codex-config.md)** - Codex config

---

## Success Metrics

Track these weekly:

```markdown
# Week 1 Metrics

## Task Completion
- Total tasks: 10
- Completed: 8 (80%)
- Average time: 2.5 hours per task

## Conflicts
- Git conflicts: 0 ✅
- Task duplicates: 0 ✅
- Blocked tasks: 1 (resolved in 2 hours) ✅

## Coordination Quality
- Handoffs posted: 8/8 (100%) ✅
- Documentation updated: 8/8 (100%) ✅
- API contracts current: 100% ✅

## Agent Performance
- Claude Code: 4 tasks completed
- Cursor AI: 3 tasks completed
- Codex: 1 task completed
```

---

**Last Updated**: 2025-11-04
**Review Frequency**: Weekly
**Owner**: All agents + user
