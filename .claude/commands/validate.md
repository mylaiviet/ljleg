---
description: Validate all governance CSVs against schemas and check data integrity
---

Run full governance validation on all CSV files to ensure data integrity, schema compliance, and foreign key relationships.

**Steps**:

1. **Run full validation**:
   ```bash
   python scripts/credctl.py validate all
   ```

   This checks:
   - All CSV files against defined schemas
   - Foreign key relationships between tables
   - Required fields and data types
   - Consistency and integrity

2. **Validate specific CSV file**:
   ```bash
   python scripts/credctl.py validate csv path/to/file.csv SCHEMA_NAME
   ```

3. **Validate guardrails** (governance rules):
   ```bash
   python scripts/credctl.py validate guardrails
   ```

**What gets validated**:

**CSV Files checked**:
- SESSIONS.csv - Session tracking
- PROJECT_PLAN.csv - Task planning
- TASK_LOG.csv - Task execution log
- ISSUES_LOG.csv - Issues tracking
- CHANGES_LOG.csv - Change tracking
- KNOWLEDGE_BASE.csv - Documentation
- AUTOMATION_LOG.csv - Automation runs
- TRACKERS.csv - Work tracking
- COMPLIANCE.csv - Requirements
- RISK_REGISTER.csv - Risk tracking
- METRICS_HISTORY.csv - Metrics snapshots

**Schema validation**:
- Required columns present
- Data types correct (string, int, date, etc)
- Values within allowed ranges
- Enum values validated

**Foreign key validation**:
- Session IDs referenced exist
- Tracker IDs linked in compliance exist
- Task IDs referenced in tasks exist
- Risk/Issue IDs are unique

**Example workflow**:
```bash
# After daily work, validate everything
python scripts/credctl.py validate all

# If validation passes
✓ All validations passed!

# If validation fails
✗ Validation failed with X errors
  - SESSIONS.csv: Missing Status field in row 5
  - TRACKERS.csv: Invalid priority value "urgent"
  - Foreign key: Tracker TRK-001 not found in COMPLIANCE
```

**Common issues**:

| Issue | Fix |
|-------|-----|
| Missing required field | Add missing column to CSV |
| Invalid enum value | Use valid value from schema |
| Invalid date format | Use YYYY-MM-DD format |
| Foreign key not found | Verify ID exists in referenced file |

**Best practices**:
- Run validation before commits
- Run validation before major work sessions
- Run validation at end of each phase
- Fix issues immediately when found

**Typical usage schedule**:
- **Before commit**: `validate all`
- **End of day**: `validate all`
- **Phase transition**: `validate all`
- **Pre-release**: `validate all`

**Next steps**:
- Fix any validation errors found
- Commit with clean validation
- Proceed with next task
- Use `/end` to close session

**Related commands**:
- `/metrics` - Record metrics
- `/tracker create` - Create tracker
- `/validate` - Validate CSVs (this command)
- `/end` - End session
