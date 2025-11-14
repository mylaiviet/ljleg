---
description: Update TASKS.md with current TDD phase status (Red/Green/Refactor)
---

Track your TDD progress by updating TASKS.md with phase status.

**PHASES**:
1. RED – Write failing tests 🔴
2. GREEN – Implement to pass tests 🟢
3. REFACTOR – Optimize and clean up 🔵

**Steps**:

1. **Identify your task ID**: Look in TASKS.md or PROJECT_PLAN.csv (format: TASK-001, AUTH-001, etc)

2. **Determine your current phase**: Use `/tdd` to view the dashboard

3. **Update the phase** in TASKS.md:
   ```bash
   python scripts/track_tdd_phase.py \
     YOUR-TASK-ID \
     1 \
     "RED – Failing tests written 🔴"
   ```

4. **When moving to next phase**:
   ```bash
   python scripts/track_tdd_phase.py \
     YOUR-TASK-ID \
     2 \
     "GREEN – All tests passing 🟢"
   ```

5. **After refactoring**:
   ```bash
   python scripts/track_tdd_phase.py \
     YOUR-TASK-ID \
     3 \
     "REFACTOR – Code optimized 🔵"
   ```

**Options**:
- `--dry-run`: Preview changes without writing
- `--stamp`: Add timestamp to status
- `--task-file custom.md`: Use different file

**Example flow**:
```bash
# Phase 1: Write tests
python scripts/track_tdd_phase.py JWT-001 1 "RED – Tests written 🔴"

# Phase 2: Implement
python scripts/track_tdd_phase.py JWT-001 2 "GREEN – Tests passing 🟢"

# Phase 3: Refactor
python scripts/track_tdd_phase.py JWT-001 3 "REFACTOR – Code clean 🔵"
```

**What it does**:
- Updates TASKS.md with phase status
- Creates pattern: `TASK-ID Phase N (STATUS)`
- Idempotent - safe to run multiple times
- Auto-tracks all three phases

**Next steps**:
- Use `/test` to record QA validation results
- Use `/compliance` to link compliance requirements
- Use `/validate` to run full governance validation
