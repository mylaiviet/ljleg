# Agent Prompt: Audit Trail Implementation (TDD + Governance)

**Task ID**: AUDIT-001
**Priority**: HIGH (HIPAA Compliance Requirement)
**Estimated Duration**: 16-24 hours
**Agent Type**: Backend + Security
**Prerequisites**: Schema deployed (Session 20251111-195014)

---

## 🎯 Mission

Implement automatic audit logging for all PHI access in CredentialMate using TDD methodology and strict governance standards. This is **CRITICAL for HIPAA compliance** - every PHI access event must be logged with accurate timestamps.

---

## 📋 Context

### Current State
- ✅ **Schema Ready**: 3 audit tables deployed (audit_logs, change_events, keystroke_logs)
- ✅ **Timestamps Ready**: All tables have `created_at` with server default `now()`
- ✅ **AuditService Exists**: [backend/app/services/audit_service.py](backend/app/services/audit_service.py:1)
- ❌ **NOT Integrated**: No routes call AuditService, no middleware exists
- ❌ **NOT Immutable**: Audit logs can be modified/deleted (security risk)

### What You'll Build
1. **Phase 3**: Immutability triggers (prevent audit tampering)
2. **Phase 1**: Audit middleware (automatic logging)
3. **Phase 2**: Event sourcing service (time-travel queries)

### Reference Documents
- **Implementation Plan**: [.orchestration/AUDIT_TRAIL_IMPLEMENTATION_PLAN.md](.orchestration/AUDIT_TRAIL_IMPLEMENTATION_PLAN.md:1)
- **Schema Spec**: [dc-schmema-20251111.md](dc-schmema-20251111.md:1)
- **Session History**: 20251111-195014 (Schema Agent)
- **Knowledge Base**: KB-042 (Audit implementation guide)

---

## 🔴 TDD REQUIREMENTS (MANDATORY)

### RED → GREEN → REFACTOR Cycle

Every feature MUST follow this cycle:

```
1. RED: Write failing test first
2. GREEN: Write minimal code to make test pass
3. REFACTOR: Clean up code while keeping tests passing
4. COMMIT: Commit after each complete cycle
```

### Test Coverage Requirements

| Component | Minimum Coverage | Test File |
|-----------|------------------|-----------|
| Immutability Triggers | 100% | `test_audit_immutability.py` |
| Audit Middleware | 90% | `test_audit_middleware.py` |
| AuditService Integration | 85% | `test_audit_service_integration.py` |
| ChangeEventService | 80% | `test_change_event_service.py` |
| **Overall Audit Module** | **85%** | All above |

### Test Structure Template

```python
"""
Test file header template for all new test files
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime

# Test file: backend/tests/test_audit_immutability.py
# Purpose: Verify audit logs cannot be modified (HIPAA requirement)
# Session: [YOUR_SESSION_ID]
# Agent: [YOUR_AGENT_NAME]
# TDD Phase: RED (write this first, all tests should FAIL)

class TestAuditImmutability:
    """Test that audit logs are truly immutable."""

    def test_cannot_update_audit_log(self, db: Session):
        """
        TDD RED: Test that UPDATE on audit_logs raises error.

        Expected: ProgrammingError with message 'Cannot modify audit logs'
        Status: FAILING (trigger not created yet)
        """
        # Create an audit log entry
        audit_log = AuditLog(...)
        db.add(audit_log)
        db.commit()

        # Try to update it (should fail)
        with pytest.raises(ProgrammingError, match="Cannot modify audit logs"):
            audit_log.event_type = "MODIFIED"
            db.commit()

    def test_cannot_delete_audit_log(self, db: Session):
        """
        TDD RED: Test that DELETE on audit_logs raises error.

        Expected: ProgrammingError with message 'Cannot modify audit logs'
        Status: FAILING (trigger not created yet)
        """
        # Create an audit log entry
        audit_log = AuditLog(...)
        db.add(audit_log)
        db.commit()

        # Try to delete it (should fail)
        with pytest.raises(ProgrammingError, match="Cannot modify audit logs"):
            db.delete(audit_log)
            db.commit()
```

---

## 📐 Implementation Plan (TDD Order)

### **Phase 3: Immutability Triggers** (FIRST - Foundation)
**Duration**: 2-4 hours
**TDD Cycle**: 3 cycles (one per table)

#### Cycle 1: audit_logs Immutability

**STEP 1 - RED (Write Failing Test)**
```bash
# Create test file
touch backend/tests/test_audit_immutability.py

# Write tests that FAIL:
# - test_cannot_update_audit_log
# - test_cannot_delete_audit_log
# - test_can_insert_audit_log (control test)

# Run tests (all should FAIL)
cd backend
pytest tests/test_audit_immutability.py -v

# Expected: FAIL (trigger doesn't exist yet)
```

**STEP 2 - GREEN (Create Migration)**
```bash
# Create migration
cd backend
python -m alembic revision -m "add_immutability_triggers"

# File: backend/alembic/versions/20251112_010000_add_immutability_triggers.py
```

**Migration Code**:
```python
"""add_immutability_triggers

Revision ID: 20251112_010000
Revises: 20251111_200070
Create Date: 2025-11-12 01:00:00

Session ID: [YOUR_SESSION_ID]
Agent: [YOUR_AGENT_NAME]

Prevents UPDATE/DELETE on audit tables to ensure HIPAA compliance.
Uses PostgreSQL triggers to block all modification attempts.
"""

from alembic import op

revision = '20251112_010000'
down_revision = '20251111_200070'
branch_labels = None
depends_on = None


def upgrade():
    # Create trigger function (reusable for all audit tables)
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_audit_modification()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'Cannot modify audit logs (HIPAA 45 CFR 164.312(b) requirement)';
        END;
        $$ LANGUAGE plpgsql;
    """)

    # Trigger for audit_logs
    op.execute("""
        CREATE TRIGGER prevent_audit_logs_update
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
    """)

    # Trigger for change_events
    op.execute("""
        CREATE TRIGGER prevent_change_events_update
        BEFORE UPDATE OR DELETE ON change_events
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
    """)

    # Trigger for keystroke_logs
    op.execute("""
        CREATE TRIGGER prevent_keystroke_logs_update
        BEFORE UPDATE OR DELETE ON keystroke_logs
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
    """)


def downgrade():
    op.execute("DROP TRIGGER IF EXISTS prevent_keystroke_logs_update ON keystroke_logs")
    op.execute("DROP TRIGGER IF EXISTS prevent_change_events_update ON change_events")
    op.execute("DROP TRIGGER IF EXISTS prevent_audit_logs_update ON audit_logs")
    op.execute("DROP FUNCTION IF EXISTS prevent_audit_modification")
```

**STEP 3 - Apply Migration & Test GREEN**
```bash
# Apply migration
cd backend
export DATABASE_URL="postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_dev"
python -m alembic upgrade head

# Run tests (all should PASS now)
pytest tests/test_audit_immutability.py -v

# Expected: PASS ✅
```

**STEP 4 - Log & Commit**
```bash
# Log task
python scripts/credctl.py task log \
  --task-id "AUDIT-001-P3" \
  --plan-id "SECURITY-004" \
  --description "Implemented immutability triggers for audit_logs, change_events, keystroke_logs. All TDD tests passing." \
  --status "Completed" \
  --agent "[YOUR_AGENT_NAME]" \
  --session-id "[YOUR_SESSION_ID]"

# Commit
git add backend/tests/test_audit_immutability.py backend/alembic/versions/20251112_010000_*.py
git commit -m "[Session: YOUR_SESSION_ID] [AUDIT-001-P3] Implement immutability triggers with TDD

TDD Cycle Complete: RED → GREEN
- Wrote failing tests for UPDATE/DELETE prevention
- Created migration with PostgreSQL triggers
- All tests passing (100% coverage)
- HIPAA 45 CFR 164.312(b) compliant

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### **Phase 1: Audit Middleware** (SECOND - Core Functionality)
**Duration**: 8-12 hours
**TDD Cycle**: 5 cycles (setup, middleware, service integration, route integration, end-to-end)

#### Cycle 1: Middleware Infrastructure

**STEP 1 - RED (Write Failing Test)**
```python
# File: backend/tests/test_audit_middleware.py

class TestAuditMiddleware:
    """Test automatic audit logging middleware."""

    def test_phi_endpoint_creates_audit_log(self, client: TestClient, db: Session):
        """
        TDD RED: Test that accessing PHI endpoint creates audit log.

        Expected: audit_logs table has new entry after request
        Status: FAILING (middleware doesn't exist yet)
        """
        # Make authenticated request to PHI endpoint
        response = client.get("/api/licenses/123", headers=auth_headers)

        # Check audit log was created
        audit_log = db.query(AuditLog).filter(
            AuditLog.endpoint == "/api/licenses/123",
            AuditLog.event_type == "READ"
        ).first()

        assert audit_log is not None
        assert audit_log.actor_id == current_user.id
        assert audit_log.created_at is not None  # Timestamp auto-set by DB

    def test_non_phi_endpoint_no_audit_log(self, client: TestClient, db: Session):
        """
        TDD RED: Test that non-PHI endpoints don't create audit logs.

        Expected: No audit log for /health or /metrics endpoints
        Status: FAILING (middleware doesn't exist yet)
        """
        initial_count = db.query(AuditLog).count()

        response = client.get("/health")

        final_count = db.query(AuditLog).count()
        assert final_count == initial_count  # No audit log created
```

**Run Tests (FAIL)**:
```bash
pytest tests/test_audit_middleware.py -v
# Expected: FAIL (middleware doesn't exist)
```

**STEP 2 - GREEN (Create Middleware)**
```python
# File: backend/app/middleware/audit_middleware.py

"""
Audit Logging Middleware - Automatic PHI Access Logging

This middleware automatically logs all requests to PHI-containing endpoints.
CRITICAL for HIPAA 45 CFR 164.312(b) compliance.

Session: [YOUR_SESSION_ID]
Agent: [YOUR_AGENT_NAME]
"""

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.services.audit_service import AuditService
from app.core.database import get_db
from app.core.security import get_current_user_from_request
import time
from typing import Callable

# PHI-containing endpoints (patterns)
PHI_ENDPOINTS = [
    "/api/licenses",
    "/api/cme",
    "/api/documents",
    "/api/users",
    "/api/delegation",
    "/api/admin/users"
]


def is_phi_endpoint(path: str) -> bool:
    """Check if endpoint contains PHI."""
    return any(path.startswith(pattern) for pattern in PHI_ENDPOINTS)


def get_action_type(method: str) -> str:
    """Map HTTP method to audit action type."""
    mapping = {
        "GET": "READ",
        "POST": "CREATE",
        "PUT": "UPDATE",
        "PATCH": "UPDATE",
        "DELETE": "DELETE"
    }
    return mapping.get(method, "UNKNOWN")


class AuditLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to automatically log all PHI access.

    Logs:
    - User who made request
    - Endpoint accessed
    - Timestamp (automatic from DB)
    - IP address
    - User agent
    - Response status
    """

    async def dispatch(self, request: Request, call_next: Callable):
        start_time = time.time()

        # Get user from request (if authenticated)
        user = None
        try:
            user = await get_current_user_from_request(request)
        except:
            pass  # Anonymous access (will be logged as such)

        # Process request
        response = await call_next(request)

        # Log if PHI endpoint
        if is_phi_endpoint(request.url.path):
            try:
                # Get DB session
                db = next(get_db())

                # Create audit service
                audit_service = AuditService(db)

                # Extract resource info from path
                resource_type = self._extract_resource_type(request.url.path)
                resource_id = self._extract_resource_id(request.url.path)

                # Log the access
                audit_service.log_phi_access(
                    user_id=user.id if user else None,
                    user_email=user.email if user else "anonymous",
                    user_role=user.role if user else "anonymous",
                    action_type=get_action_type(request.method),
                    resource_type=resource_type,
                    resource_id=resource_id,
                    phi_fields=["auto-detected"],
                    ip_address=request.client.host,
                    user_agent=request.headers.get("user-agent", "unknown"),
                    endpoint=request.url.path,
                    http_method=request.method,
                    status="success" if response.status_code < 400 else "failure"
                )
                # Note: created_at timestamp set automatically by DB default now()

                db.close()
            except Exception as e:
                # Log error but don't break request
                print(f"Audit logging error: {e}")

        return response

    def _extract_resource_type(self, path: str) -> str:
        """Extract resource type from path."""
        if "/licenses" in path:
            return "License"
        elif "/cme" in path:
            return "CME"
        elif "/documents" in path:
            return "Document"
        elif "/users" in path:
            return "User"
        return "Unknown"

    def _extract_resource_id(self, path: str):
        """Extract resource ID from path."""
        parts = path.split("/")
        # Look for UUID pattern
        for part in parts:
            if len(part) == 36 and "-" in part:  # UUID format
                return part
        return None
```

**STEP 3 - Register Middleware**
```python
# File: backend/app/main.py

# Add import
from app.middleware.audit_middleware import AuditLoggingMiddleware

# Register middleware (add after existing middleware, around line 68)
app.add_middleware(AuditLoggingMiddleware)
```

**STEP 4 - Test GREEN**
```bash
pytest tests/test_audit_middleware.py -v
# Expected: PASS ✅
```

**STEP 5 - Log & Commit** (same pattern as Phase 3)

---

### **Phase 2: Event Sourcing** (THIRD - Time-Travel)
**Duration**: 6-8 hours
**TDD Cycle**: 4 cycles

Follow same RED → GREEN → REFACTOR pattern for:
1. `ChangeEventService` class
2. `log_entity_created` method
3. `log_entity_updated` method
4. `reconstruct_entity_at_time` method

---

## 🎯 Governance Requirements

### Task Logging (MANDATORY)

Log task completion after EACH phase:
```bash
python scripts/credctl.py task log \
  --task-id "AUDIT-001-P[1|2|3]" \
  --plan-id "SECURITY-004" \
  --description "[Description with test results]" \
  --status "Completed" \
  --agent "[YOUR_AGENT_NAME]" \
  --session-id "[YOUR_SESSION_ID]"
```

### Knowledge Capture (MANDATORY)

If you encounter bugs/issues, log them:
```bash
python scripts/credctl.py knowledge add \
  --kb-id "KB-[NEXT_NUMBER]" \
  --category "[Bug|Pattern|Lesson Learned]" \
  --problem "[What went wrong]" \
  --solution "[How you fixed it]" \
  --tags "audit,middleware,tdd" \
  --session-id "[YOUR_SESSION_ID]"
```

### Issue Tracking (MANDATORY)

If you find issues that need follow-up:
```bash
python scripts/credctl.py issue log \
  --issue-id "ISSUE-[NEXT_NUMBER]" \
  --severity "[High|Medium|Low]" \
  --description "[Issue description]" \
  --category "[Bug|Enhancement|Technical Debt]" \
  --session-id "[YOUR_SESSION_ID]"
```

### Git Commits (MANDATORY)

Commit after EACH TDD cycle (RED → GREEN):
```bash
git add [files]
git commit -m "[Session: YOUR_SESSION_ID] [AUDIT-001-P[X]] [Component] TDD cycle complete

TDD Phase: [RED → GREEN | REFACTOR]
- [What you did]
- [Test coverage: X%]
- [All tests passing]

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

## ✅ Success Criteria

### Phase 3: Immutability Triggers
- [ ] All 3 audit tables have triggers
- [ ] Tests prove UPDATE/DELETE raises error
- [ ] INSERT still works (control test)
- [ ] 100% test coverage
- [ ] Migration applied successfully
- [ ] Task logged, committed

### Phase 1: Audit Middleware
- [ ] Middleware registered in main.py
- [ ] PHI endpoints automatically logged
- [ ] Non-PHI endpoints NOT logged
- [ ] Timestamps automatic from DB
- [ ] User attribution working
- [ ] 90%+ test coverage
- [ ] Task logged, committed

### Phase 2: Event Sourcing
- [ ] ChangeEventService created
- [ ] Can log entity create/update/delete
- [ ] Can reconstruct entity at timestamp
- [ ] event_seq increments correctly
- [ ] 80%+ test coverage
- [ ] Task logged, committed

---

## 🚨 Critical Reminders

### TDD Non-Negotiables
1. **Write test FIRST** (RED phase)
2. **Run test, see it FAIL**
3. **Write minimal code to pass**
4. **Run test, see it PASS** (GREEN phase)
5. **Refactor if needed**
6. **Commit after cycle**

### Governance Non-Negotiables
1. **Log every task completion**
2. **Capture every bug/lesson in KB**
3. **Commit after every TDD cycle**
4. **Session ID in all commits**
5. **Test coverage requirements met**

### HIPAA Non-Negotiables
1. **Every PHI access MUST be logged**
2. **Audit logs MUST be immutable**
3. **Timestamps MUST be accurate**
4. **User attribution MUST be present**
5. **No raw PHI in logs** (IDs only)

---

## 📁 Files You'll Create

```
backend/
├── tests/
│   ├── test_audit_immutability.py          (NEW - Phase 3)
│   ├── test_audit_middleware.py            (NEW - Phase 1)
│   ├── test_audit_service_integration.py   (NEW - Phase 1)
│   └── test_change_event_service.py        (NEW - Phase 2)
├── app/
│   ├── middleware/
│   │   └── audit_middleware.py             (NEW - Phase 1)
│   └── services/
│       └── change_event_service.py         (NEW - Phase 2)
└── alembic/versions/
    └── 20251112_010000_add_immutability_triggers.py  (NEW - Phase 3)
```

---

## 🎬 Starting Checklist

Before you begin:
- [ ] Read this entire prompt
- [ ] Review [AUDIT_TRAIL_IMPLEMENTATION_PLAN.md](.orchestration/AUDIT_TRAIL_IMPLEMENTATION_PLAN.md)
- [ ] Start tracked session: `python scripts/credctl.py session start --type Development --agent "YOUR_NAME (Backend+Security)" --summary "Implement audit trail with TDD"`
- [ ] Save your Session ID
- [ ] Review existing AuditService: [backend/app/services/audit_service.py](backend/app/services/audit_service.py)
- [ ] Confirm database is up: `docker ps | grep postgres`
- [ ] Confirm current migration: `cd backend && python -m alembic current`

---

## 🚀 Ready to Start?

**Your first command**:
```bash
# Start session
python scripts/credctl.py session start \
  --type Development \
  --agent "YOUR_NAME (Backend+Security)" \
  --summary "Implement audit trail (Phase 3, 1, 2) with strict TDD methodology"

# Save the Session ID returned!
# Then begin with Phase 3, Step 1 (RED phase)
```

**Remember**:
- TDD first, always
- Test coverage requirements
- Log everything
- Commit frequently
- HIPAA compliance is critical

**Good luck! 🎯**
