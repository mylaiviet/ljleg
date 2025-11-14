---
description: Record QA test validation results for a tracker
---

Record test results for a tracker after QA validation.

**RESULT OPTIONS**: Pass | Fail | Partial

**Steps**:

1. **Identify your tracker ID**: From `/tracker` command or TRACKERS.csv (format: TRK-XXXXXXXX)

2. **Determine test result**:
   - **Pass**: All acceptance criteria met, no issues
   - **Fail**: Critical issues found, blocking
   - **Partial**: Some criteria met, minor issues

3. **Record the test result**:
   ```bash
   python scripts/credctl.py tracker test \
     --tracker-id TRK-XXXXXXXX \
     --tested-by "Claude Code" \
     --result Pass \
     --notes "All endpoints tested successfully"
   ```

4. **Tracker status auto-updates**:
   - Pass → Status: "Tested"
   - Fail → Status: "Failed_Testing"
   - Partial → Status: "Partially_Tested"

**Example - Recording a Pass**:
```bash
python scripts/credctl.py tracker test \
  --tracker-id TRK-20251112-001 \
  --tested-by "Claude Code" \
  --result Pass \
  --notes "JWT refresh endpoint: token generation, validation, expiry all verified"
```

**Example - Recording a Fail**:
```bash
python scripts/credctl.py tracker test \
  --tracker-id TRK-20251112-002 \
  --tested-by "Claude Code" \
  --result Fail \
  --notes "Auth endpoint returns 500 on invalid credentials - needs debugging"
```

**Options**:
- `--tracker-id`: Required - the TRK_ID from tracker creation
- `--tested-by`: Who tested (human name or "Claude Code")
- `--result`: Pass | Fail | Partial
- `--notes`: Optional test notes and observations

**What it records**:
- Test result (Pass/Fail/Partial)
- Who performed the test
- Test date and time
- Test notes and observations
- Updated tracker status

**Tracker lifecycle**:
1. Create tracker with `/tracker` → Status: "Created"
2. Test after implementation → Status: "Tested" (if Pass)
3. Link compliance with `/compliance`
4. Record metrics with `/metrics`
5. End session with `/end`

**Next steps**:
- Use `/compliance` to link to compliance requirements
- Use `/metrics` to record governance metrics
- Use `/validate` to run full validation check
