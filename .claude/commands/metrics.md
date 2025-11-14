---
description: Record governance metrics snapshot and view reports
---

Record a snapshot of current governance metrics (task completion, compliance coverage, test status, etc).

**Steps**:

1. **Record current metrics snapshot**:
   ```bash
   python scripts/credctl.py metrics record
   ```

   This captures:
   - Task completion rate %
   - Compliance coverage %
   - Issues count (total, open, resolved)
   - Trackers status (tested, failed, untested)
   - AI vs human testing ratio
   - Risk status (critical, high, mitigated)
   - Velocity (tasks per day)
   - Issue resolution time

2. **View metrics report**:
   ```bash
   python scripts/credctl.py metrics generate --period weekly
   ```

3. **View metrics history** (last 7 days):
   ```bash
   python scripts/credctl.py metrics history --days 7
   ```

4. **Export dashboard data** (for visualization):
   ```bash
   python scripts/credctl.py metrics dashboard --export-json
   ```

**Example - Full metrics workflow**:
```bash
# Record snapshot
python scripts/credctl.py metrics record

# Generate report
python scripts/credctl.py metrics generate --period weekly

# View history
python scripts/credctl.py metrics history --days 30

# Export for dashboard
python scripts/credctl.py metrics dashboard --export-json --output dashboard.json
```

**Metrics captured**:

**Sessions**:
- Total sessions
- Completed/In Progress/Failed

**Tasks**:
- Total tasks
- Completed tasks
- Completion rate %
- Blocked tasks
- Velocity (tasks/day)

**Issues**:
- Total issues
- Open/Resolved
- Critical issues
- Average resolution time

**Quality (Trackers)**:
- Total trackers
- Tested (Pass/Fail/Untested)
- AI tested count
- Human tested count

**Compliance**:
- Total requirements
- Requirements with tracker coverage
- Compliance coverage %

**Risk**:
- Total risks
- Critical/High severity
- Mitigated/Closed risks

**Best practices**:
- Record metrics daily or end-of-week
- Use weekly period for reports
- Track history to spot trends
- Share dashboard data with stakeholders

**Typical schedule**:
- **Daily**: Record metrics before end of session
- **Weekly**: Generate reports for retrospectives
- **Monthly**: Export for executive reporting

**Next steps**:
- Use `/validate` to check CSV integrity
- Use `/end` to close your session
- Share metrics reports with team

**Related commands**:
- `/tracker create` - Create tracker
- `/test` - Record test results
- `/metrics` - Record metrics (this command)
- `/validate` - Validate all CSVs
