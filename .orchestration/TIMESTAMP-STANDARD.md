# Timestamp Standard for CredentialMate

**Purpose**: Standardize timestamps across all documentation
**Rationale**: Work happens in bursts; temporal context is critical for understanding changes
**Created**: 2025-11-04 16:15 CST
**Last Updated**: 2025-11-04 16:15 CST

---

## Why Timestamps Matter

**Problem**: We work in bursts (sessions separated by hours/days)
- Without timestamps: Can't tell if change is recent or old
- Without timestamps: Can't track progress over time
- Without timestamps: Can't debug "when did this break?"

**Solution**: Every document, task, and change gets a timestamp

---

## Timestamp Formats

### Format 1: File-Level Header
```markdown
**Last Updated**: YYYY-MM-DD HH:MM CST
```

**Example**:
```markdown
# My Document

**Last Updated**: 2025-11-04 16:15 CST

Content here...
```

**Use for**:
- Agent config files (`.ai/agents/*.md`)
- Core documentation (`CLAUDE.md`, `README.md`)
- Orchestration files (`.orchestration/*.md`)

---

### Format 2: Section-Level Timestamp
```markdown
### [HH:MM-HH:MM CST] - Agent Name
```

**Example**:
```markdown
### [14:00-16:00 CST] - Claude Code
#### Feature: Multi-Agent Coordination System
```

**Use for**:
- CHANGES_LOG.md (session entries)
- Session summaries (`docs/sessions/`)

---

### Format 3: Task Lock Timestamp
```markdown
**Status**: 🔒 LOCKED by [Agent Name] at YYYY-MM-DD HH:MM CST
```

**Example**:
```markdown
**Status**: 🔒 LOCKED by Claude Code at 2025-11-04 14:30 CST

**Progress**:
- [x] Phase 1 complete (2025-11-04 14:45 CST)
- [ ] Phase 2 in progress
```

**Use for**:
- TASKS.md (task status updates)

---

### Format 4: Handoff Notice Timestamp
```markdown
**Timestamp**: YYYY-MM-DD HH:MM CST
```

**Example**:
```markdown
### 📢 Handoff Notice

**From**: Claude Code
**To**: Cursor AI
**Timestamp**: 2025-11-04 16:00 CST
**Task**: AUTH-001 completed
```

**Use for**:
- TASKS.md (handoff section)
- Agent coordination messages

---

### Format 5: Git Commit Timestamp
```
[Agent] Category: Description (YYYY-MM-DD HH:MM CST)
```

**Example**:
```
[Claude Code] Feature: Multi-Agent Coordination System (2025-11-04 16:00 CST)
```

**Use for**:
- Git commit messages (optional, Git has built-in timestamps)

---

### Format 6: Session Metadata
```markdown
**Date**: YYYY-MM-DD
**Time**: HH:MM-HH:MM CST
**Duration**: X hours
```

**Example**:
```markdown
**Date**: 2025-11-04
**Time**: 14:00-16:00 CST
**Duration**: 2 hours
```

**Use for**:
- docs/sessions/ files

---

## Timezone Standard

**Always use CST (Central Standard Time)**:
- User is in Central timezone
- Consistency across all documentation
- Format: `HH:MM CST` or `YYYY-MM-DD HH:MM CST`

---

## Files Requiring Timestamps

### ✅ Must Have "Last Updated" Header:

1. **Agent Config Files**:
   - `.ai/agents/claude-code-config.md`
   - `.ai/agents/cursor-ai-config.md`
   - `.ai/agents/codex-config.md`

2. **Core Documentation**:
   - `CLAUDE.md`
   - `README.md`
   - `DOCUMENTATION-STANDARDS.md`

3. **Orchestration Files**:
   - `.orchestration/AGENT-OWNERSHIP.yaml`
   - `.orchestration/CONTRACT-VERSIONS.yaml`
   - `.orchestration/TASK-COORDINATION.md`

4. **Module Documentation**:
   - `modules/*/MODULE-README.md`
   - `modules/*/API-CONTRACT.md`

### ✅ Must Have Section Timestamps:

1. **CHANGES_LOG.md**: Each change entry
2. **ISSUES_LOG.md**: Each issue entry
3. **KNOWLEDGE_BASE.md**: Each lesson learned

### ✅ Must Have Task Timestamps:

1. **TASKS.md**:
   - File header: "Last Updated"
   - Each task lock: "LOCKED by [Agent] at [timestamp]"
   - Each handoff notice: "Timestamp: [timestamp]"

### ✅ Must Have Session Timestamps:

1. **docs/sessions/*.md**: Every session summary file

---

## Timestamp Update Rules

### When to Update File-Level Timestamp:

**Update** "Last Updated" when:
- ✅ Content changed (any edit to instructions/documentation)
- ✅ Structure changed (sections added/removed)
- ✅ Examples updated

**Don't update** "Last Updated" when:
- ❌ Typo fixes only (minor)
- ❌ Formatting changes only (cosmetic)

### When to Add New Section Timestamp:

**Add new timestamp entry** when:
- ✅ New session starts
- ✅ New change/feature/bug entry
- ✅ New task added

**Don't create new entry** when:
- ❌ Updating existing entry (use existing timestamp)

---

## Examples

### Example 1: Agent Config File

```markdown
# Claude Code Configuration

**Last Updated**: 2025-11-04 16:15 CST

## What I Own
...
```

### Example 2: Task Lock

```markdown
#### AUTH-001: User Authentication Backend
**Agent**: Claude Code
**Status**: 🔒 LOCKED by Claude Code at 2025-11-04 14:30 CST

**Progress**:
- [x] Phase 1: RED (tests written) - 2025-11-04 14:45 CST
- [x] Phase 2: GREEN (implementation) - 2025-11-04 15:30 CST
- [ ] Phase 3: REFACTOR (in progress)
```

### Example 3: Handoff Notice

```markdown
### 📢 Handoff Notice

**From**: Claude Code
**To**: Cursor AI
**Task**: AUTH-001 → AUTH-002
**Timestamp**: 2025-11-04 16:00 CST

**Status**: AUTH-001 completed, AUTH-002 unblocked
...
```

### Example 4: CHANGES_LOG Entry

```markdown
### [14:00-16:00 CST] - Claude Code

#### Feature: Multi-Agent Coordination System (Completed)

**Module**: orchestration, task_management
**Branch**: master
**Status**: ✅ Complete
...
```

### Example 5: Session Summary

```markdown
# Session: Multi-Agent Coordination & TDD

**Date**: 2025-11-04
**Time**: 14:00-16:00 CST
**Duration**: 2 hours
**Agent**: Claude Code
...
```

---

## Enforcement

### Agent Responsibility:

**Claude Code**:
- ✅ Update "Last Updated" in files I modify
- ✅ Add timestamps to CHANGES_LOG.md entries
- ✅ Add timestamps when locking tasks in TASKS.md
- ✅ Create session summaries with timestamps

**Cursor AI**:
- ✅ Update "Last Updated" in frontend files
- ✅ Add timestamps to handoff notices
- ✅ Add timestamps when locking tasks

**Codex**:
- ✅ Update "Last Updated" in script documentation
- ✅ Add timestamps to test run reports

---

## Quick Reference

| Document Type | Timestamp Format | Location | When |
|---------------|------------------|----------|------|
| Agent config | `**Last Updated**: YYYY-MM-DD HH:MM CST` | File header | After any edit |
| CHANGES_LOG | `### [HH:MM-HH:MM CST] - Agent` | Section header | Each session |
| Task lock | `🔒 LOCKED by Agent at YYYY-MM-DD HH:MM CST` | Task status | When locking |
| Handoff | `**Timestamp**: YYYY-MM-DD HH:MM CST` | Handoff notice | When posting |
| Session | `**Date**: YYYY-MM-DD` + `**Time**: HH:MM-HH:MM CST` | Session header | Session start |

---

## Migration Plan

### Phase 1: Add Missing Timestamps (Today)
- [ ] Add "Last Updated" to all `.ai/agents/*.md` files
- [ ] Add "Last Updated" to `CLAUDE.md`
- [ ] Add "Last Updated" to `.orchestration/*.md` files
- [ ] Create session summary for today's work

### Phase 2: Enforce Going Forward (Week 1+)
- [ ] All agents update "Last Updated" when editing files
- [ ] All task locks include timestamps
- [ ] All handoffs include timestamps

### Phase 3: Automated Checks (Week 2+)
- [ ] Add timestamp validation to SYNC-CHECK.py
- [ ] Flag files modified without "Last Updated" update
- [ ] Flag tasks locked without timestamps

---

**This standard is now in effect. All agents must follow these timestamp rules.**

---

**Created**: 2025-11-04 16:15 CST
**Created By**: Claude Code
**Version**: 1.0
