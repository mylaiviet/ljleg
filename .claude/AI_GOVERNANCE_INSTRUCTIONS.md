# AI Agent Governance Instructions

**Phase 4 Week 2: AI Enforcement with Pre-Commit Hooks**

For Claude Code, Cursor, GitHub Copilot, and other AI agents working on CredentialMate.

---

## Quick Start: Pre-Commit Governance

When working on the CredentialMate codebase, **always** follow these governance rules BEFORE committing:

### 1. Run Governance Validation

```bash
# Option A: Run individual checks (choose what applies)
python scripts/check_contract_drift.py          # If modifying backend routes/contracts
python scripts/check_service_dependencies.py    # If adding new imports
python scripts/check_auth_changes.py             # If modifying auth code

# Option B: Run full checklist (most thorough)
bash scripts/api_governance_checklist.sh
```

**All checks must PASS before committing.**

---

## Governance Rules by Task Type

### When Adding New Backend Routes

**Requirement**: Contract-first development (SOC 2 CC6.6)

**Steps**:
1. **Create OpenAPI contract FIRST** (before implementing endpoint)
   - Add route to: `contracts/{service}/api_{service}-service.yaml`
   - Include: path, method, parameters, request/response schemas
   - Example:
     ```yaml
     /users/{user_id}:
       get:
         operationId: getUser
         parameters:
           - name: user_id
             in: path
             required: true
             schema: {type: string}
         responses:
           '200':
             description: User found
     ```

2. **Update API_CENSUS_MASTER.csv** with new endpoint metadata

3. **Implement backend endpoint** in `backend/app/routers/`

4. **Verify no drift**:
   ```bash
   python scripts/check_contract_drift.py
   # Must show: ✓ No contract drift detected
   ```

---

### When Adding New Dependencies (Imports)

**Requirement**: HIPAA compliance approval (HIPAA 45 CFR 164.308(b)(1))

**Steps**:
1. **Check if dependency is approved**:
   ```bash
   grep "boto3\|requests\|cryptography" governance/SERVICE_DEPENDENCIES.csv
   ```

2. **If NOT found**: Add to `governance/SERVICE_DEPENDENCIES.csv` with:
   - Service_Name (e.g., "AWS SDK (boto3)")
   - Service_Type ("AWS", "Library", "Database", etc.)
   - HIPAA_Compliant ("Yes" or "No")
   - Integration_Notes (error handling, configuration, etc.)

3. **Verify approval**:
   ```bash
   python scripts/check_service_dependencies.py
   # Must show: ✓ All dependencies approved
   ```

**Pre-approved dependencies** (already in governance CSV):
- AWS SDK (boto3) - HIPAA compliant
- PostgreSQL (psycopg2) - HIPAA compliant
- cryptography (Fernet) - HIPAA compliant
- bcrypt - HIPAA compliant
- FastAPI - HIPAA compliant
- SQLAlchemy - HIPAA compliant
- python-jose (JWT) - HIPAA compliant
- requests - HIPAA compliant

---

### When Modifying Authentication Code

**Requirement**: HIPAA compliance (HIPAA 45 CFR 164.312(a)(2)(i))

**Compliance Rules**:

| Requirement | Standard | Rule |
|------------|----------|------|
| Token Expiry | HIPAA-005 | ≤ 30 minutes |
| httpOnly Cookies | HIPAA-008 | Must be `True` |
| Secure Cookies | HIPAA-008 | Must be `True` (HTTPS only) |
| Password Hashing | HIPAA-007 | Use bcrypt or Argon2 |
| Audit Logging | HIPAA-001 | Log ALL auth events |
| MFA for Admin | HIPAA-005 | Recommended for admin access |

**Verify compliance**:
```bash
python scripts/check_auth_changes.py
# Must show: ✓ All auth changes comply with HIPAA requirements
```

**Examples**:

✅ **Correct**: 30-minute token expiry
```python
ACCESS_TOKEN_EXPIRE_MINUTES = 30  # HIPAA-005
```

❌ **Incorrect**: 60-minute token expiry
```python
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # ❌ Exceeds 30-minute limit
```

✅ **Correct**: httpOnly + Secure cookies
```python
response.set_cookie(
    "auth_token",
    value=token,
    httponly=True,        # ✓ HIPAA-008: XSS protection
    secure=True,          # ✓ HIPAA-008: HTTPS only
    samesite="strict",
    max_age=1800          # ✓ 30 minutes
)
```

✅ **Correct**: Bcrypt password hashing
```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
hashed = pwd_context.hash(password)  # ✓ HIPAA-007
```

✅ **Correct**: Auth event logging
```python
logger.info(f"AUTH_EVENT: type=LOGIN, user_id={user_id}, timestamp={timestamp}")
```

---

## Pre-Commit Hook Behavior

When you run `git commit`, these hooks automatically execute:

### Commit Stages (always run):
- ✅ `detect-contract-drift` - Detects routes without contracts
- ✅ `validate-service-dependencies` - Checks approved dependencies
- ✅ `validate-auth-changes` - Validates auth compliance

### Push Stages (before push to remote):
- ✅ `api-governance-checklist` - Full 5-check governance validation

**Important**: Commit will **FAIL** if any CRITICAL issue is found. Fix before retrying.

---

## Governance Files Reference

### 1. SERVICE_DEPENDENCIES.csv
Lists all approved external services (AWS, libraries, databases).

**Location**: `governance/SERVICE_DEPENDENCIES.csv`

**When to check**: Before adding any new `import` statements

**Columns**:
- Service_Name: AWS SDK (boto3), Stripe, PostgreSQL, etc.
- Service_Type: AWS, Library, Database, Payment, etc.
- HIPAA_Compliant: Yes/No
- Integration_Notes: Error handling, config, etc.

**Example**:
```csv
Service_Name,Service_Type,HIPAA_Compliant,Integration_Notes
AWS SDK (boto3),AWS,Yes,"Requires AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY env vars"
Stripe,Payment,No,"NOT HIPAA-compliant - do not use for PHI processing"
PostgreSQL,Database,Yes,"Primary database with 6-year audit retention"
```

### 2. AUTH_MAP.csv
Lists all authentication mechanisms and HIPAA requirements.

**Location**: `governance/AUTH_MAP.csv`

**When to check**: Before modifying auth code

**Columns**:
- Auth_Mechanism: JWT, OAuth2, Cookies, etc.
- Type: Token, Session, Multi-Factor, etc.
- HIPAA_Standard: Specific HIPAA rule (e.g., 45 CFR 164.312(a)(2)(i))
- SOC2_Requirement: Change management, etc.
- Audit_Logging_Required: Yes/No
- Notes: Configuration details, examples, etc.

### 3. API_CENSUS_MASTER.csv
Lists all API endpoints, contracts, and implementation status.

**Location**: `governance/API_CENSUS_MASTER.csv`

**When to update**: When adding/modifying backend routes

---

## TDD: Test-Driven Development (MANDATORY)

**⚠️ CRITICAL: TDD is NOT optional - it is ENFORCED via pre-commit hooks**

Phase 4 Week 2 uses TDD methodology:

```
RED: Write failing tests first
  ↓
GREEN: Implement code to pass tests
  ↓
REFACTOR: Optimize code while maintaining tests
```

### MANDATORY TDD Workflow (Pre-Commit Enforcement)

**BEFORE committing ANY production code changes, you MUST:**

1. **Start a session**:
   ```bash
   /start
   ```

2. **View TDD dashboard** (understand current test status):
   ```bash
   python scripts/tdd_dashboard.py --open
   ```

3. **Write failing tests FIRST** (RED phase):
   ```bash
   # Create test file: tests/test_my_feature.py
   # Write tests that FAIL (test expectations, not implementation)

   # Run tests to verify they fail
   pytest tests/test_my_feature.py -v
   ```

4. **Log RED phase**:
   ```bash
   /phase
   # Select: RED – Failing tests written 🔴
   ```

5. **Implement code to pass tests** (GREEN phase):
   ```bash
   # Implement feature in: backend/app/services/my_feature.py

   # Run tests to verify they pass
   pytest tests/test_my_feature.py -v
   ```

6. **Log GREEN phase**:
   ```bash
   /phase
   # Select: GREEN – Tests passing 🟢
   ```

7. **Refactor code** (REFACTOR phase):
   ```bash
   # Clean up code while maintaining passing tests

   # Verify tests still pass
   pytest tests/test_my_feature.py -v
   ```

8. **Log REFACTOR phase**:
   ```bash
   /phase
   # Select: REFACTOR – Code clean 🔵
   ```

9. **Now you can commit**:
   ```bash
   git add -A
   git commit -m "feat: add my feature (TDD: RED→GREEN→REFACTOR)"
   ```

### Pre-Commit Hook: TDD Enforcement

The `enforce-tdd-workflow` hook will **BLOCK** commits if:
- ❌ Production code changed without TDD phase logs
- ❌ No active session in SESSIONS.csv
- ❌ No recent TDD activity in .tdd_reports/tdd_phase_state.json
- ❌ No recent trackers in TRACKERS.csv

**Error message you'll see if you skip TDD:**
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

### How to Fix "TDD Workflow Violation"

If you get blocked by the pre-commit hook:

**Option 1: Follow TDD workflow (RECOMMENDED)**
```bash
# 1. Start session
/start

# 2. View TDD status
python scripts/tdd_dashboard.py --open

# 3. Write tests, implement, refactor (see above)

# 4. Try commit again
git commit -m "feat: my feature"
```

**Option 2: Bypass (NOT RECOMMENDED - only for emergencies)**
```bash
git commit --no-verify -m "fix: emergency hotfix"
```

### What Files Trigger TDD Enforcement?

**Production code** (requires TDD):
- `backend/app/services/*.py`
- `backend/app/routers/*.py`
- `backend/app/models/*.py`
- `backend/app/core/*.py`

**Excluded** (no TDD required):
- `tests/test_*.py` (test files)
- `backend/alembic/versions/*.py` (migrations)
- `scripts/*.py` (utility scripts)
- `backend/app/config.py` (config files)
- `backend/app/__init__.py` (init files)

---

## Compliance Reminders

### HIPAA 45 CFR 164.312(a)(2)(i) - Unique User Identification
- ✅ All users have unique IDs
- ✅ All login attempts audited (success + failure)
- ✅ Token expiry ≤ 30 minutes

### HIPAA 45 CFR 164.312(b) - Audit Controls
- ✅ All PHI access logged (who, what, when)
- ✅ Audit logs immutable (triggers prevent DELETE/UPDATE)
- ✅ 6-year retention policy enforced

### SOC 2 CC6.6 - Change Management
- ✅ All API changes documented in OpenAPI contracts
- ✅ No drift between code and contracts
- ✅ All changes tracked in audit logs

---

## Common Tasks & Commands

### Task: Add a new API endpoint
```bash
# 1. Create contract
vi contracts/services/api_myservice-service.yaml

# 2. Update registry
python scripts/update_api_registry.py

# 3. Implement endpoint
vi backend/app/routers/myrouter.py

# 4. Verify no drift
python scripts/check_contract_drift.py
# Output: ✓ No contract drift detected

# 5. Commit
git add -A
git commit -m "feat: add GET /api/users endpoint with contract"
```

### Task: Update authentication logic
```bash
# 1. Make changes
vi backend/app/core/security.py

# 2. Verify HIPAA compliance
python scripts/check_auth_changes.py
# Output: ✓ All auth changes comply with HIPAA requirements

# 3. Run tests
pytest tests/test_auth.py -v

# 4. Commit
git add -A
git commit -m "fix: enforce 30-minute token expiry (HIPAA-005)"
```

### Task: Add new external service (AWS, Stripe, etc.)
```bash
# 1. Add to governance CSV
vi governance/SERVICE_DEPENDENCIES.csv
# Add row with: Service_Name, Type, HIPAA_Compliant, Notes

# 2. Add import to code
vi backend/app/services/myservice.py
import boto3

# 3. Verify approval
python scripts/check_service_dependencies.py
# Output: ✓ All dependencies approved

# 4. Commit
git add -A
git commit -m "feat: add AWS S3 integration for document storage (HIPAA-approved)"
```

---

## Troubleshooting

### Error: "Contract drift detected"
**Cause**: Backend route exists without OpenAPI contract

**Fix**:
1. Add route to `contracts/{service}/api_{service}-service.yaml`
2. Run `python scripts/check_contract_drift.py` to verify
3. Commit with contract changes

### Error: "Unapproved service dependency"
**Cause**: New import not in `governance/SERVICE_DEPENDENCIES.csv`

**Fix**:
1. Add service to `governance/SERVICE_DEPENDENCIES.csv`
2. Include HIPAA compliance status
3. Run `python scripts/check_service_dependencies.py` to verify
4. Commit with governance changes

### Error: "Auth compliance violations detected"
**Cause**: Auth code violates HIPAA requirement

**Examples**:
- Token expiry > 30 minutes → Change to 30
- httpOnly not set → Add `httponly=True`
- No password hashing → Use bcrypt
- No audit logging → Add `logger.info()` call

**Fix**:
1. Review the specific violation message
2. Check `governance/AUTH_MAP.csv` for requirements
3. Update code to comply
4. Run `python scripts/check_auth_changes.py` to verify
5. Commit with compliance changes

---

## Questions or Issues?

1. **Check governance documentation**:
   - `PHASE_0_HYBRID_COMPLETION_REPORT.md` - Architecture overview
   - `PHASE_4_IMPLEMENTATION_PLAN.md` - Implementation details
   - `api_governance_phase_prompts.md` - Original requirements

2. **Review existing examples**:
   - `contracts/` - OpenAPI contract examples
   - `backend/app/routers/` - Route implementation examples
   - `governance/` - CSV structure examples

3. **Check test files**:
   - `tests/test_lambda_governance_audit.py` - Governance validation tests
   - `tests/test_contracts.py` - Contract validation tests

4. **Run help commands**:
   ```bash
   python scripts/credctl.py --help
   python scripts/check_contract_drift.py --help
   python scripts/check_service_dependencies.py --help
   python scripts/check_auth_changes.py --help
   ```

---

## Summary: Golden Rules

1. **CONTRACT-FIRST**: Add OpenAPI contracts BEFORE implementing endpoints
2. **HIPAA-FIRST**: Check `governance/AUTH_MAP.csv` before modifying auth
3. **GOVERNANCE-FIRST**: Add new services to `governance/SERVICE_DEPENDENCIES.csv` before importing
4. **ALWAYS RUN CHECKS**: `python scripts/check_*.py` before every commit
5. **ASK BEFORE SKIPPING**: Pre-commit hooks exist to prevent compliance violations

---

**Status**: Phase 4 Week 2 - AI Enforcement READY FOR DEPLOYMENT

**Last Updated**: November 12, 2025

🚀 Happy coding with governance! 🚀
