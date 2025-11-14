# TDD Enforcement Summary

**Created**: November 12, 2025
**Purpose**: Prevent AI agents from skipping TDD workflow

---

## What Was Added

### 1. Pre-Commit Hook Enforcement
**File**: [.pre-commit-config.yaml](.pre-commit-config.yaml) (lines 132-141)

- **Hook**: `enforce-tdd-workflow`
- **Triggers on**: Production code changes in `backend/app/*.py`
- **Blocks commits if**: No TDD activity detected (no session, no phase logs, no trackers)

### 2. TDD Enforcement Script
**File**: [scripts/enforce_tdd_workflow.py](scripts/enforce_tdd_workflow.py)

**Checks**:
- ✅ Recent TDD phase activity (within 24 hours)
- ✅ Active session in SESSIONS.csv
- ✅ Recent trackers in TRACKERS.csv

**Excludes** (no TDD required):
- Test files (`test_*.py`)
- Migrations (`alembic/versions/`)
- Scripts (`scripts/*.py`)
- Config files (`config.py`, `__init__.py`)

### 3. Mandatory Agent Acknowledgement
**File**: [.claude/commands/start.md](.claude/commands/start.md) (lines 18-26)

**Requirement**: Agent must acknowledge TDD workflow BEFORE proceeding with any work

**Acknowledgement text**:
> I will follow TDD workflow (RED → GREEN → REFACTOR).
> I will write failing tests FIRST before any production code.
> I will NOT skip TDD phases.

### 4. AI Governance Documentation
**File**: [.claude/AI_GOVERNANCE_INSTRUCTIONS.md](.claude/AI_GOVERNANCE_INSTRUCTIONS.md) (lines 223-360)

**Added**:
- TDD workflow marked as MANDATORY
- Pre-commit hook behavior explained
- "How to Fix TDD Workflow Violation" instructions
- File exclusion rules

---

## How It Works

### When Agent Uses `/start`:
1. Agent sees **MANDATORY ACKNOWLEDGEMENT** section
2. Agent must acknowledge TDD workflow before proceeding
3. Agent follows TDD workflow throughout session

### When Agent Tries to Commit:
1. Pre-commit hook `enforce-tdd-workflow` runs automatically
2. Script checks for TDD evidence:
   - TDD phase logs in `.tdd_reports/tdd_phase_state.json`
   - Active session in `SESSIONS.csv`
   - Recent trackers in `TRACKERS.csv`
3. If NO evidence found → **COMMIT BLOCKED**
4. If evidence found → Commit allowed

### Error Message (if TDD skipped):
```
❌ TDD WORKFLOW VIOLATION DETECTED
🚨 COMMIT BLOCKED: Production code changes without TDD workflow

Required steps BEFORE committing production code:
  1. Start a session: /start
  2. View TDD dashboard: python scripts/tdd_dashboard.py --open
  3. Write failing tests FIRST (RED phase)
  4. Log RED phase: /phase
  5. Implement code to pass tests (GREEN phase)
  6. Log GREEN phase: /phase
  7. Refactor code (REFACTOR phase)
  8. Log REFACTOR phase: /phase
```

---

## How to Test

### Test 1: Verify Hook is Installed
```bash
# Check if hook is in config
grep "enforce-tdd-workflow" .pre-commit-config.yaml

# Install hooks
pre-commit install

# Verify installation
pre-commit run --all-files
```

### Test 2: Verify Blocking Behavior
```bash
# Make a production code change WITHOUT TDD
echo "# test change" >> backend/app/services/test_service.py

# Try to commit (should BLOCK)
git add backend/app/services/test_service.py
git commit -m "test: verify TDD enforcement"

# Expected: ❌ TDD WORKFLOW VIOLATION DETECTED
```

### Test 3: Verify Allowance with TDD
```bash
# Start session
/start

# Create TDD phase log
/phase

# Now commit should work
git commit -m "test: verify TDD allows commit"

# Expected: ✅ TDD workflow followed - commit allowed
```

---

## Bypass (Emergency Only)

If you need to bypass TDD enforcement (NOT RECOMMENDED):
```bash
git commit --no-verify -m "fix: emergency hotfix"
```

**Warning**: Only use for true emergencies. All commits should follow TDD.

---

## Files Modified

1. [.pre-commit-config.yaml](.pre-commit-config.yaml) - Added `enforce-tdd-workflow` hook
2. [scripts/enforce_tdd_workflow.py](scripts/enforce_tdd_workflow.py) - Created enforcement script
3. [.claude/commands/start.md](.claude/commands/start.md) - Added mandatory acknowledgement
4. [.claude/AI_GOVERNANCE_INSTRUCTIONS.md](.claude/AI_GOVERNANCE_INSTRUCTIONS.md) - Added TDD enforcement docs

---

## Next Steps

1. **Install pre-commit hooks** (if not already installed):
   ```bash
   pre-commit install
   ```

2. **Test the enforcement** (see "How to Test" above)

3. **Monitor agent behavior** - Ensure agents acknowledge TDD at start of sessions

4. **Review commits** - Verify agents are following TDD workflow

---

## Questions?

- **Why is TDD mandatory?** - Ensures code quality, reduces bugs, maintains test coverage
- **What if I need to skip TDD?** - Use `--no-verify` (emergency only)
- **What files require TDD?** - Production code in `backend/app/` (excludes tests, scripts, configs)
- **How long is TDD activity valid?** - 24 hours (after that, you need to log new TDD phases)

---

**Status**: ✅ TDD Enforcement ACTIVE
