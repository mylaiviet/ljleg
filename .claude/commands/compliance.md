---
description: Link a tracker to compliance requirements
---

Link a governance tracker to one or more compliance requirements (HIPAA, SOC 2, etc).

**Steps**:

1. **Identify your tracker ID**: From `/tracker` command (format: TRK-XXXXXXXX)

2. **Find compliance requirement ID**: From COMPLIANCE.csv (format: CMP-001, CMP-007, etc)

   Common compliance IDs:
   - CMP-001 through CMP-050: HIPAA requirements
   - CMP-101 through CMP-150: SOC 2 requirements
   - Check COMPLIANCE.csv for full list

3. **Link the tracker to compliance**:
   ```bash
   python scripts/credctl.py tracker link-compliance \
     --tracker-id TRK-XXXXXXXX \
     --compliance-id CMP-007
   ```

4. **Link multiple compliance items** (run command for each):
   ```bash
   python scripts/credctl.py tracker link-compliance \
     --tracker-id TRK-20251112-001 \
     --compliance-id CMP-007

   python scripts/credctl.py tracker link-compliance \
     --tracker-id TRK-20251112-001 \
     --compliance-id CMP-015
   ```

**Example - Link JWT Auth to HIPAA**:
```bash
python scripts/credctl.py tracker link-compliance \
  --tracker-id TRK-20251112-001 \
  --compliance-id CMP-003
```

**What it does**:
- Creates bidirectional relationship between tracker and compliance
- Updates TRACKERS.csv with compliance IDs
- Updates COMPLIANCE.csv with tracker IDs
- Tracks coverage of compliance requirements
- Enables compliance reporting

**Compliance linking rules**:
- A tracker can link to multiple compliance items
- Each compliance item can link to multiple trackers
- Links are recorded with timestamps
- Coverage % is calculated automatically

**Check coverage**:
```bash
python scripts/credctl.py metrics record
python scripts/credctl.py metrics generate --period weekly
```

Coverage report shows:
- Total compliance requirements
- Requirements with tracker coverage
- Overall compliance coverage %

**Next steps**:
- Use `/metrics` to record governance metrics
- Use `/validate` to validate all CSVs
- Use `/end` to close your session

**Related commands**:
- `/tracker create` - Create initial tracker
- `/test` - Record test results
- `/compliance` - Link compliance (this command)
- `/metrics` - Generate compliance coverage reports
