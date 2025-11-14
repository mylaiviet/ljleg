---
description: View TDD phase (Red/Green/Refactor) dashboard and track progress
---

View the Test-Driven Development dashboard to track your progress through the Red → Green → Refactor cycle.

**TDD PHASES**:
- 🔴 **RED**: Write failing tests
- 🟢 **GREEN**: Implement code to pass tests
- 🔵 **REFACTOR**: Optimize and clean up code

**Steps**:

1. **View the TDD Dashboard**:
   ```bash
   python scripts/tdd_dashboard.py --open
   ```
   This will automatically:
   - Run backend tests (pytest)
   - Run frontend tests (npm/jest)
   - Detect current phase based on test results
   - Track time spent in each phase
   - Display coverage percentages
   - Open HTML dashboard in your browser

2. **Interpret the results**:
   - If tests are failing → You're in 🔴 RED phase
   - If all tests pass → You're in 🟢 GREEN phase
   - If you're optimizing → You're in 🔵 REFACTOR phase

3. **Update TASKS.md with your phase** (use `/phase` command):
   ```bash
   /phase
   ```

**Dashboard shows**:
- Backend test status (pytest)
- Frontend test status (Jest)
- Pass/Fail/Skipped counts
- Code coverage %
- Test duration
- Phase duration (time in current phase)

**Tips**:
- Run this after writing tests
- Run this after implementing code
- Run this after refactoring
- Use the HTML dashboard for presentations

**Next steps**:
- Implement or refactor based on test results
- Use `/phase` to track progress in TASKS.md
- Use `/test` when ready to record QA results
