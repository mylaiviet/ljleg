# Audit Trail & Timestamp Implementation Plan
**Session**: 20251111-195014
**Agent**: Schema Agent (Data)
**Date**: 2025-11-11
**Status**: Planning Phase

---

## Executive Summary

We have **3 audit systems** in our schema, but they are **NOT yet implemented** in the application code. This plan details how to integrate them with FastAPI routes to ensure HIPAA/SOC2 compliance.

---

## Current State Assessment

### ✅ Schema Ready (Database Layer)
Three audit tables exist with proper timestamps:

| Table | Purpose | Timestamp Fields | Status |
|-------|---------|------------------|--------|
| **audit_logs** | Traditional access logging (VIEW, UPDATE, DELETE) | `created_at` (server default: now()) | Schema ✅, Code ❌ |
| **change_events** | Event sourcing (CREATE, UPDATE, DELETE with diffs) | `created_at` (server default: now()) | Schema ✅, Code ❌ |
| **keystroke_logs** | Granular keystroke tracking (optional, for high-security) | `timestamp`, `created_at` | Schema ✅, Code ❌ |

### ⚠️ Code Partially Ready (Application Layer)
- `AuditService` exists in [backend/app/services/audit_service.py](backend/app/services/audit_service.py:1)
- **BUT**: Not integrated into any FastAPI routes yet
- 17 mutation endpoints (POST/PUT/DELETE/PATCH) across 7 routers - **NONE logging to audit trail**

### ❌ Gaps Identified

| Gap | Impact | Priority |
|-----|--------|----------|
| No audit middleware | Every endpoint must manually call AuditService | **HIGH** |
| No automatic timestamp capture | Inconsistent audit timestamps | **HIGH** |
| No change_events integration | Can't replay entity history | **MEDIUM** |
| No keystroke_logs integration | No granular input tracking | **LOW** (optional for v1) |
| No immutability enforcement | audit_logs/change_events can be modified | **HIGH** |

---

## Implementation Plan

### Phase 1: Automatic Audit Logging (HIGH PRIORITY)
**Duration**: 8-12 hours
**Scope**: Ensure every PHI access is logged automatically

#### 1.1: Create Audit Middleware
**File**: `backend/app/middleware/audit_middleware.py`

```python
from fastapi import Request, Response
from app.services.audit_service import AuditService
from app.core.security import get_current_user
import time

async def audit_logging_middleware(request: Request, call_next):
    """
    Middleware to automatically log all requests that access PHI.

    Logs:
    - Endpoint accessed
    - User who made request
    - HTTP method
    - Timestamp (automatic)
    - Response status
    """
    start_time = time.time()

    # Extract user from token (if authenticated)
    user = await get_current_user_from_request(request)

    # Call the actual endpoint
    response = await call_next(request)

    # After response, log if this was a PHI-related endpoint
    if is_phi_endpoint(request.url.path):
        db = get_db_from_request(request)
        audit_service = AuditService(db)

        audit_service.log_phi_access(
            user_id=user.id if user else None,
            user_email=user.email if user else "anonymous",
            user_role=user.role if user else "anonymous",
            action_type=get_action_type(request.method),  # GET→READ, POST→CREATE, etc.
            resource_type=extract_resource_type(request.url.path),
            resource_id=extract_resource_id(request.url.path),
            phi_fields=["auto-detected"],  # TODO: Enhance with actual field detection
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent", "unknown"),
            endpoint=request.url.path,
            http_method=request.method,
            status="success" if response.status_code < 400 else "failure"
        )

    return response
```

**Register middleware** in `backend/app/main.py`:
```python
from app.middleware.audit_middleware import audit_logging_middleware

app.middleware("http")(audit_logging_middleware)
```

**Benefits**:
- ✅ Every PHI access logged automatically
- ✅ Timestamps captured at DB level (created_at default: now())
- ✅ No code changes needed in existing routes
- ✅ HIPAA compliant by default

---

#### 1.2: Manual Audit Logging for Critical Operations
For operations that need detailed audit trails (e.g., license updates, document uploads), explicitly call `AuditService`:

**Example** in `backend/app/routers/licenses.py`:
```python
from app.services.audit_service import AuditService

@router.put("/licenses/{license_id}", response_model=LicenseResponse)
async def update_license(
    license_id: UUID,
    license_data: LicenseUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    request: Request = None
):
    # Get old license data
    old_license = db.query(License).filter(License.id == license_id).first()
    old_data = {
        "license_number": old_license.license_number,
        "expiration_date": old_license.expiration_date,
        "state": old_license.state_code
    }

    # Update license
    updated_license = update_license_in_db(db, license_id, license_data)

    # Log the change with before/after
    audit_service = AuditService(db)
    audit_service.log_phi_access(
        user_id=current_user.id,
        user_email=current_user.email,
        user_role=current_user.role,
        action_type="UPDATE",
        resource_type="License",
        resource_id=license_id,
        phi_fields=["license_number", "expiration_date", "state"],
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        endpoint=request.url.path,
        http_method="PUT",
        changes_made={
            "before": old_data,
            "after": {
                "license_number": updated_license.license_number,
                "expiration_date": updated_license.expiration_date,
                "state": updated_license.state_code
            }
        }
    )

    return updated_license
```

**Timestamp Tracking**:
- ✅ `audit_logs.created_at` = automatic (DB server default `now()`)
- ✅ No manual timestamp code needed
- ✅ Immutable once written (enforced by DB triggers - see Phase 3)

---

### Phase 2: Event Sourcing with change_events (MEDIUM PRIORITY)
**Duration**: 6-8 hours
**Scope**: Enable time-travel queries and entity reconstruction

#### 2.1: Create ChangeEventService
**File**: `backend/app/services/change_event_service.py`

```python
from app.models.change_event import ChangeEvent
from sqlalchemy.orm import Session
from uuid import UUID
import json

class ChangeEventService:
    """
    Service for event sourcing with change_events table.

    Enables:
    - Time-travel queries (what was entity state at timestamp X?)
    - Audit replay (show all changes to entity)
    - Compliance reporting (prove entity was correct at audit time)
    """

    def __init__(self, db: Session):
        self.db = db

    def log_entity_created(
        self,
        aggregate_type: str,  # "licenses", "users", "documents"
        aggregate_id: UUID,
        entity_data: dict,
        actor_id: UUID
    ):
        """Log entity creation event."""
        event = ChangeEvent(
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_seq=1,  # First event
            event_type="CREATED",
            event_payload=entity_data,
            actor_id=actor_id
            # created_at: automatic from DB default now()
        )
        self.db.add(event)
        self.db.commit()

    def log_entity_updated(
        self,
        aggregate_type: str,
        aggregate_id: UUID,
        changes: dict,  # Only changed fields
        actor_id: UUID
    ):
        """Log entity update event with diff."""
        # Get next sequence number
        last_seq = self.db.query(ChangeEvent).filter(
            ChangeEvent.aggregate_type == aggregate_type,
            ChangeEvent.aggregate_id == aggregate_id
        ).order_by(ChangeEvent.event_seq.desc()).first()

        next_seq = (last_seq.event_seq + 1) if last_seq else 1

        event = ChangeEvent(
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_seq=next_seq,
            event_type="UPDATED",
            event_payload=changes,  # {"field": "new_value"}
            actor_id=actor_id
            # created_at: automatic from DB default now()
        )
        self.db.add(event)
        self.db.commit()

    def reconstruct_entity_at_time(
        self,
        aggregate_type: str,
        aggregate_id: UUID,
        timestamp: datetime
    ) -> dict:
        """
        Reconstruct entity state at a specific point in time.

        Returns what the entity looked like at `timestamp`.
        """
        events = self.db.query(ChangeEvent).filter(
            ChangeEvent.aggregate_type == aggregate_type,
            ChangeEvent.aggregate_id == aggregate_id,
            ChangeEvent.created_at <= timestamp
        ).order_by(ChangeEvent.event_seq).all()

        # Fold events to build final state
        state = {}
        for event in events:
            if event.event_type == "CREATED":
                state = event.event_payload
            elif event.event_type == "UPDATED":
                state.update(event.event_payload)
            elif event.event_type == "DELETED":
                state = {"deleted": True, "deleted_at": event.created_at}

        return state
```

**Integration** in routes:
```python
@router.put("/licenses/{license_id}")
async def update_license(...):
    # ... update logic ...

    # Log to change_events
    change_service = ChangeEventService(db)
    change_service.log_entity_updated(
        aggregate_type="licenses",
        aggregate_id=license_id,
        changes={"expiration_date": new_date},  # Only changed fields
        actor_id=current_user.id
    )
```

**Benefits**:
- ✅ Can answer: "What was license X on date Y?"
- ✅ Can replay all changes to an entity
- ✅ Timestamp = `created_at` (automatic from DB)

---

### Phase 3: Enforce Immutability (HIGH PRIORITY)
**Duration**: 2-4 hours
**Scope**: Prevent tampering with audit logs

#### 3.1: Database Triggers for Immutability
**File**: `backend/alembic/versions/20251112_010000_immutability_triggers.py`

```python
"""Add immutability triggers to audit tables

Prevents UPDATE/DELETE on audit_logs, change_events, keystroke_logs.
Only INSERT allowed.
"""

from alembic import op

def upgrade():
    # Trigger to prevent updates on audit_logs
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_audit_modification()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'Cannot modify audit logs (HIPAA requirement)';
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER prevent_audit_logs_update
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
    """)

    op.execute("""
        CREATE TRIGGER prevent_change_events_update
        BEFORE UPDATE OR DELETE ON change_events
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
    """)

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

**Benefits**:
- ✅ Audit logs are truly immutable
- ✅ Any attempt to modify triggers error
- ✅ HIPAA/SOC2 compliant

---

### Phase 4: Keystroke Logging (OPTIONAL - LOW PRIORITY)
**Duration**: 12-16 hours
**Scope**: Granular input tracking for high-security environments

This is **optional** and should only be implemented if:
- Required by regulatory audit
- Handling extremely sensitive data (e.g., financial services)
- User explicitly opts in

**Implementation**:
- Frontend: JavaScript event listeners on sensitive forms
- Encrypt payloads client-side before transmission
- Backend: Endpoint to receive encrypted keystroke batches
- Store in `keystroke_logs` table

**Recommendation**: Skip for v1 unless explicitly required.

---

## Summary: What Works Today vs. What Needs Work

### ✅ Working Today (Database Level)
- **Timestamps**: All audit tables have `created_at` with server default `now()`
- **Schema**: All 3 audit tables exist and indexed
- **Storage**: Ready to receive audit data

### ❌ Not Working (Application Level)
- **No middleware**: Audit logging not automatic
- **No route integration**: 17 mutation endpoints not logging
- **No immutability**: Audit logs can be modified (need triggers)
- **No event sourcing**: change_events not being used

---

## Recommended Execution Order

| Phase | Priority | Duration | Blocker for |
|-------|----------|----------|-------------|
| **Phase 3** (Immutability triggers) | **HIGH** | 2-4h | HIPAA compliance |
| **Phase 1** (Audit middleware) | **HIGH** | 8-12h | All audit logging |
| **Phase 2** (Event sourcing) | MEDIUM | 6-8h | Time-travel queries |
| **Phase 4** (Keystroke logging) | LOW | 12-16h | Granular tracking |

**Total estimated effort**: 28-44 hours (3.5 - 5.5 days)

---

## Testing Requirements

### TDD Approach (Required)
1. **Write tests first** (RED phase)
   - Test audit log creation
   - Test immutability (try to UPDATE, expect error)
   - Test timestamp accuracy
   - Test event sourcing reconstruction

2. **Implement code** (GREEN phase)
   - Add middleware
   - Integrate AuditService
   - Apply triggers

3. **Verify** (REFACTOR phase)
   - Run all tests
   - Manual audit trail inspection
   - Performance testing (audit shouldn't slow down app)

### Test Coverage Target
- **Audit middleware**: 90%+ (critical path)
- **AuditService**: 85%+ (comprehensive)
- **ChangeEventService**: 80%+ (essential operations)

---

## Compliance Checklist

### HIPAA Requirements ✅ (when implemented)
- [ ] All PHI access logged (164.312(b))
- [ ] Audit logs immutable (164.312(b))
- [ ] Timestamps accurate and tamper-proof
- [ ] User attribution for all actions
- [ ] IP address and user agent captured
- [ ] Retention period enforced (6 years minimum)

### SOC2 Requirements ✅ (when implemented)
- [ ] Access control logging (CC6.1)
- [ ] Change management audit trail (CC8.1)
- [ ] Monitoring and detection (CC7.2)
- [ ] Incident response evidence (CC7.3)

---

## Next Steps

1. **Create Task**: AUDIT-001 - Implement Phase 3 (Immutability Triggers)
2. **Create Task**: AUDIT-002 - Implement Phase 1 (Audit Middleware)
3. **Create Task**: AUDIT-003 - Implement Phase 2 (Event Sourcing)
4. **Decision Point**: Do we need Phase 4 (Keystroke Logging)?

---

**References**:
- Schema deployed: [SCHEMA-002](20251111-195014)
- Audit service code: [backend/app/services/audit_service.py](backend/app/services/audit_service.py)
- KB entry: KB-041 (Migration bugs)
- HIPAA guidance: 45 CFR 164.312(b) - Audit Controls
