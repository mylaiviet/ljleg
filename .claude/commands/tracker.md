---
description: Create a new governance tracker for features, bugs, or compliance work
---

Create a new tracker to track work items with QA validation and compliance linking.

**TRACKER TYPES**: Feature | Bug | Refactor | Compliance | Documentation | Testing | Deployment

**PRIORITY LEVELS**: Critical | High | Medium | Low

**Steps**:

1. **Define your work item**:
   - Type: What kind of work? (Feature/Bug/Refactor/etc)
   - Title: Clear, concise description
   - Priority: How urgent is this?
   - Session ID: From your active session

2. **Create the tracker**:
   ```bash
   python scripts/credctl.py tracker create \
     --type Feature \
     --title "Your work title here" \
     --priority High \
     --session-id [SESSION_ID_FROM_START]
   ```

3. **Save the Tracker_ID** returned (format: TRK-XXXXXXXX)

4. **Use this ID** for testing, compliance linking, and closure

**Example**:
```bash
python scripts/credctl.py tracker create \
  --type Feature \
  --title "Implement JWT token refresh" \
  --priority High \
  --session-id SID-20251112-001
```

**Next steps**:
- Run `/tdd` to start the Red/Green/Refactor cycle
- Use `/test` to record test results
- Use `/compliance` to link compliance requirements
