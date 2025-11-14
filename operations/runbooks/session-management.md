# Session Management Quick Reference Guide

**Purpose**: Help you quickly start agents with optimal onboarding time
**Last Updated**: 2025-11-04
**Related Files**:
- `.orchestration/AGENT-SESSION-STATE.yaml` - Session state tracking
- `.orchestration/TASKS.md` - Task coordination (includes session protocol)

---

## 🚀 Quick Start: How to Use Session Management

### For You (Human Orchestrator)

**When starting an agent (Claude Code, Cursor AI, or Codex)**:

1. **Check session state** (5 seconds):
   ```bash
   # Look at .orchestration/AGENT-SESSION-STATE.yaml
   # Find the agent's section
   # Check: last_active timestamp
   ```

2. **Decide which prompt to use**:
   - **First time today** (>24h ago)? → Give FULL prompt
   - **Same session** (<4h ago)? → Give QUICK prompt
   - **Agent confused**? → Give FULL prompt

3. **Copy the appropriate prompt** from this guide below

4. **Agent updates session state** automatically

---

## 📋 Three Prompt Types

### 1. FULL ONBOARDING PROMPT (10 min) - First time / New day

```
You are [Agent Name] working on CredentialMate MVP development.

BEFORE starting work, follow this onboarding process:

📚 STEP 1: Read Configuration Files (10 min)

Read these files in order:
1. CLAUDE.md - Section 2 (TDD Red-Green-Refactor cycle)
2. .orchestration/TASKS.md - Your assigned tasks + TDD rules
3. .ai/agents/[your-agent]-config.md - Your specific workflow
4. [Additional technical docs as needed]

📝 STEP 2: Update Session State

After reading, update `.orchestration/AGENT-SESSION-STATE.yaml`:

```yaml
[your_agent]:  # claude_code, cursor_ai, or chatgpt_codex
  last_active: [CURRENT_TIMESTAMP]  # e.g., 2025-11-04T14:30:00-06:00
  session_start: [CURRENT_TIMESTAMP]
  current_ide: "[Your IDE]"  # "Claude Code", "Cursor AI", "ChatGPT", etc.

  last_config_read:
    CLAUDE.md: [CURRENT_TIMESTAMP]
    TASKS.md: [CURRENT_TIMESTAMP]
    [your-agent]-config.md: [CURRENT_TIMESTAMP]

  onboarding_complete: true
  current_task: "[TASK-ID]"  # e.g., "LICENSE-001"
  current_module: "[module]"  # e.g., "licenses"

  workflow_knowledge:
    tdd_workflow: true
    task_locking: true
    file_ownership: true
    handoff_protocol: true
    three_strike_rule: true
    # [agent-specific flags...]

  session_notes: "Starting [TASK-ID] with TDD approach"
```

✅ ONBOARDING COMPLETE - Proceed to your assigned task

[THEN ADD THE SPECIFIC TASK INSTRUCTIONS]
```

---

### 2. QUICK REFRESH PROMPT (2 min) - Same session

```
You are [Agent Name] continuing work on CredentialMate.

⚡ QUICK REFRESH (2 min):

You worked on this project <4 hours ago. Quick refresh only:

1. Read .orchestration/TASKS.md (check for conflicts, new tasks)
2. Read recent .orchestration/CHANGES_LOG.md entries (last 24h)
3. Update session state:

```yaml
[your_agent]:
  last_active: [CURRENT_TIMESTAMP]
  current_task: "[TASK-ID]"
  last_config_read:
    TASKS.md: [CURRENT_TIMESTAMP]
  session_notes: "Continuing [TASK-ID]"
```

✅ REFRESH COMPLETE - Proceed to your assigned task

[THEN ADD THE SPECIFIC TASK INSTRUCTIONS]
```

---

### 3. TARGETED RE-READ PROMPT (30 sec - 2 min) - Agent confused

```
You are [Agent Name] and you seem confused about [SPECIFIC PROTOCOL].

🎯 TARGETED RE-READ:

You violated a protocol. Re-read this specific section:

**If forgot TDD workflow**:
- Re-read: CLAUDE.md Section 2 (TDD Red-Green-Refactor)
- Re-read: .orchestration/TASKS.md (TDD Rules section)

**If forgot file ownership**:
- Re-read: .orchestration/AGENT-OWNERSHIP.yaml
- Re-read: .ai/agents/[your-agent]-config.md (What You Own section)

**If forgot task locking**:
- Re-read: .orchestration/TASKS.md (Task Coordination section)

**If forgot handoff protocol**:
- Re-read: .ai/agents/agent-handoff-rules.md

After re-reading, update session state with corrected understanding.

[THEN REMIND THEM OF THE CORRECT PROTOCOL]
```

---

## 🤖 Agent-Specific Quick Prompts

### Claude Code (Backend Developer)

#### FULL ONBOARDING:
```
You are Claude Code, Lead Backend Developer for CredentialMate.

📚 ONBOARDING (10 min):
1. Read CLAUDE.md (Section 2: TDD)
2. Read .orchestration/TASKS.md (find LICENSE-001, CME-001)
3. Read .ai/agents/claude-code-config.md
4. Read backend/DATABASE-SCHEMA.md (License & CME schemas)

Update .orchestration/AGENT-SESSION-STATE.yaml:
- Set claude_code.onboarding_complete: true
- Set all workflow_knowledge flags: true
- Set current_task: "LICENSE-001"

Then start work on LICENSE-001 using TDD (Red-Green-Refactor).
```

#### QUICK REFRESH:
```
You are Claude Code continuing backend work.

⚡ QUICK REFRESH (2 min):
1. Read .orchestration/TASKS.md
2. Update claude_code.last_active in AGENT-SESSION-STATE.yaml

Continue with your current task.
```

---

### Cursor AI (Frontend Developer)

#### FULL ONBOARDING:
```
You are Cursor AI, Frontend Developer for CredentialMate.

📚 ONBOARDING (10 min):
1. Read CLAUDE.md (Section 2: TDD - applies to frontend too!)
2. Read .orchestration/TASKS.md (find LICENSE-002, CME-002)
3. Read .ai/agents/cursor-ai-config.md
4. Read modules/auth/API-CONTRACT.md (API pattern reference)

Update .orchestration/AGENT-SESSION-STATE.yaml:
- Set cursor_ai.onboarding_complete: true
- Set all workflow_knowledge flags: true
- Set current_task: "LICENSE-002"

Then start work on LICENSE-002 with mock data using TDD.
```

#### QUICK REFRESH:
```
You are Cursor AI continuing frontend work.

⚡ QUICK REFRESH (2 min):
1. Read .orchestration/TASKS.md (check for backend handoff notices)
2. Update cursor_ai.last_active in AGENT-SESSION-STATE.yaml

Continue with your current task.
```

---

### ChatGPT Codex (Test Orchestrator)

#### FULL ONBOARDING:
```
You are ChatGPT Codex, Test Orchestrator & Data Engineer for CredentialMate.

📚 ONBOARDING (10 min):
1. Read .orchestration/TASKS.md (find SEED-001, TEST-INFRA-001)
2. Read CLAUDE.md (Section 2: Understand TDD to support it)
3. Read .orchestration/workflows/MULTI-AGENT-WORKFLOW.md
4. Read backend/DATABASE-SCHEMA.md (models you'll seed)

Update .orchestration/AGENT-SESSION-STATE.yaml:
- Set chatgpt_codex.onboarding_complete: true
- Set all workflow_knowledge flags: true
- Set current_task: "SEED-001"

Then start state requirements research + test infrastructure.
```

#### QUICK REFRESH:
```
You are ChatGPT Codex continuing test orchestration work.

⚡ QUICK REFRESH (2 min):
1. Read .orchestration/TASKS.md
2. Update chatgpt_codex.last_active in AGENT-SESSION-STATE.yaml

Continue with your current task.
```

---

## 📊 Decision Flow Chart

```
START: Need to start agent
         ↓
    ┌────────────────────────┐
    │ Check session state:   │
    │ last_active timestamp  │
    └────────┬───────────────┘
             │
      ┌──────┴──────┐
      │ >24h ago?   │
      │ or null?    │
      └──────┬──────┘
             │
     ┌───────┴────────┐
     │                │
    YES              NO
     │                │
     ↓                ↓
FULL ONBOARDING    ┌──────────────┐
 (10 min)          │ Same IDE &   │
                   │ <4h ago?     │
                   └──────┬───────┘
                          │
                   ┌──────┴──────┐
                   │             │
                  YES           NO
                   │             │
                   ↓             ↓
              QUICK REFRESH  FULL ONBOARDING
               (2 min)        (10 min)
```

---

## 🔄 Typical Workflow

### Morning (First Session):
```
9:00 AM - Start Claude Code
  → Check session: last_active was yesterday
  → Use FULL ONBOARDING prompt (10 min)
  → Claude reads all configs
  → Updates session state
  → Starts LICENSE-001

9:10 AM - Claude working on LICENSE-001
  → Every 30 min: updates last_active timestamp

11:00 AM - LICENSE-001 complete
  → Claude updates session state
  → Marks task complete in TASKS.md
  → Posts handoff notice
```

### Afternoon (Same Session):
```
2:00 PM - Start Claude Code again
  → Check session: last_active was 3 hours ago
  → Use QUICK REFRESH prompt (2 min)
  → Claude reads TASKS.md only
  → Updates session state
  → Starts CME-001

2:02 PM - Claude working on CME-001
  → Saves 8 minutes vs full onboarding ✅
```

---

## ⏱️ Time Savings Summary

| Scenario | Without Session Mgmt | With Session Mgmt | Saved |
|----------|---------------------|-------------------|-------|
| First time today | 10 min | 10 min | 0 min |
| Same session (2h later) | 10 min | 2 min | **8 min** ✅ |
| Same session (task switch) | 10 min | 2 min | **8 min** ✅ |
| Agent confused | 10 min | 30 sec - 2 min | **8-9.5 min** ✅ |

**Daily savings** (4-6 task switches): **24-48 minutes** ✅

---

## 🚨 Common Mistakes to Avoid

### ❌ DON'T:
- Skip session state check (always check first!)
- Use FULL prompt when QUICK would work (wastes time)
- Forget to update session state after reading
- Let session state go stale (>7 days = error)

### ✅ DO:
- Always check `last_active` before starting agent
- Use QUICK prompt for same-day repeat sessions
- Have agent update session state timestamps
- Use TARGETED re-read for specific confusion

---

## 📝 Template: Copy-Paste Agent Starter

### For Claude Code (Backend):
```
You are Claude Code, Lead Backend Developer for CredentialMate.

🚦 SESSION CHECK:
Check .orchestration/AGENT-SESSION-STATE.yaml → claude_code.last_active

IF >24h ago OR null:
  → FULL ONBOARDING (read CLAUDE.md, TASKS.md, claude-code-config.md)

IF same session <4h ago:
  → QUICK REFRESH (read TASKS.md only)

Then update session state and start work on [TASK-ID].

YOUR TASK: [Paste specific task here - LICENSE-001, CME-001, etc.]
```

### For Cursor AI (Frontend):
```
You are Cursor AI, Frontend Developer for CredentialMate.

🚦 SESSION CHECK:
Check .orchestration/AGENT-SESSION-STATE.yaml → cursor_ai.last_active

IF >24h ago OR null:
  → FULL ONBOARDING (read CLAUDE.md, TASKS.md, cursor-ai-config.md)

IF same session <4h ago:
  → QUICK REFRESH (read TASKS.md only)

Then update session state and start work on [TASK-ID].

YOUR TASK: [Paste specific task here - LICENSE-002, CME-002, etc.]
```

### For ChatGPT Codex (Test Orchestrator):
```
You are ChatGPT Codex, Test Orchestrator & Data Engineer for CredentialMate.

🚦 SESSION CHECK:
Check .orchestration/AGENT-SESSION-STATE.yaml → chatgpt_codex.last_active

IF >24h ago OR null:
  → FULL ONBOARDING (read TASKS.md, MULTI-AGENT-WORKFLOW.md, DATABASE-SCHEMA.md)

IF same session <4h ago:
  → QUICK REFRESH (read TASKS.md only)

Then update session state and start work on [TASK-ID].

YOUR TASK: [Paste specific task here - SEED-001, TEST-INFRA-001, etc.]
```

---

## 🎯 Key Takeaways

1. **Session state saves time**: 80% reduction in repeat onboarding (10 min → 2 min)
2. **Three prompt types**: FULL (10 min), QUICK (2 min), TARGETED (30 sec - 2 min)
3. **Always check first**: Look at `last_active` before starting agent
4. **Agents self-manage**: They update their own session state
5. **Typical savings**: 24-48 minutes per day

---

**Questions? Issues?**
- Session state not updating? Check agent followed update protocol
- Agent confused? Use TARGETED re-read for specific protocol
- Session state stale (>7 days)? SYNC-CHECK.py will error - do FULL onboarding

---

**Related Documentation**:
- `.orchestration/AGENT-SESSION-STATE.yaml` - Current session state
- `.orchestration/TASKS.md` - Full session protocol documentation
- `CLAUDE.md` - TDD workflow (Section 2)
- `.ai/agents/*.md` - Agent-specific configs
