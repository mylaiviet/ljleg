"""
Test Audit Log Immutability (HIPAA Compliance Requirement)

This test file verifies that audit logs cannot be modified or deleted,
ensuring compliance with HIPAA 45 CFR 164.312(b) requirements.

Test file: backend/tests/test_audit_immutability.py
Purpose: Verify audit logs cannot be modified (HIPAA requirement)
Session: 20251111-203249
Agent: Claude Backend+Security Agent
TDD Phase: RED (write this first, all tests should FAIL)
"""

import pytest
from sqlalchemy.orm import Session
from sqlalchemy.exc import ProgrammingError
from uuid import uuid4
from datetime import datetime

from app.models.audit_log import AuditLog
from app.models.change_event import ChangeEvent
from app.models.keystroke_log import KeystrokeLog


class TestAuditLogsImmutability:
    """Test that audit_logs table is truly immutable."""

    def test_can_insert_audit_log(self, db_session: Session):
        """
        TDD RED: Control test - verify INSERT works normally.

        Expected: INSERT succeeds
        Status: Should PASS (basic functionality)
        """
        # Create an audit log entry
        audit_log = AuditLog(
            user_id=uuid4(),
            user_email="test@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="License",
            resource_id=uuid4(),
            phi_accessed=True,
            phi_fields=["npi", "name"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            endpoint="/api/licenses/123",
            http_method="GET",
            status="success"
        )
        db_session.add(audit_log)
        db_session.commit()
        db_session.refresh(audit_log)

        # Verify it was created
        assert audit_log.id is not None
        assert audit_log.created_at is not None  # Timestamp auto-set by DB
        assert audit_log.user_email == "test@example.com"

    def test_cannot_update_audit_log(self, db_session: Session):
        """
        TDD RED: Test that UPDATE on audit_logs raises error.

        Expected: ProgrammingError with message about immutability
        Status: FAILING (trigger not created yet)
        """
        # Create an audit log entry
        audit_log = AuditLog(
            user_id=uuid4(),
            user_email="original@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="License",
            resource_id=uuid4(),
            phi_accessed=True,
            phi_fields=["npi"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            endpoint="/api/licenses/123",
            http_method="GET",
            status="success"
        )
        db_session.add(audit_log)
        db_session.commit()

        # Try to update it (should fail with trigger)
        with pytest.raises(ProgrammingError) as excinfo:
            audit_log.user_email = "modified@example.com"
            db_session.commit()

        # Verify error message mentions immutability
        assert "Cannot modify audit logs" in str(excinfo.value)

    def test_cannot_delete_audit_log(self, db_session: Session):
        """
        TDD RED: Test that DELETE on audit_logs raises error.

        Expected: ProgrammingError with message about immutability
        Status: FAILING (trigger not created yet)
        """
        # Create an audit log entry
        audit_log = AuditLog(
            user_id=uuid4(),
            user_email="delete@example.com",
            user_role="provider",
            action_type="CREATE",
            resource_type="Document",
            resource_id=uuid4(),
            phi_accessed=True,
            phi_fields=["npi", "name"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            endpoint="/api/documents",
            http_method="POST",
            status="success"
        )
        db_session.add(audit_log)
        db_session.commit()

        # Try to delete it (should fail with trigger)
        with pytest.raises(ProgrammingError) as excinfo:
            db_session.delete(audit_log)
            db_session.commit()

        # Verify error message mentions immutability
        assert "Cannot modify audit logs" in str(excinfo.value)


class TestChangeEventsImmutability:
    """Test that change_events table is truly immutable."""

    def test_can_insert_change_event(self, db_session: Session):
        """
        TDD RED: Control test - verify INSERT works normally.

        Expected: INSERT succeeds
        Status: Should PASS (basic functionality)
        """
        # Create a change event
        change_event = ChangeEvent(
            aggregate_type="licenses",
            aggregate_id=uuid4(),
            event_seq=1,
            event_type="CREATED",
            event_payload={"license_number": "ABC123", "state": "CA"},
            actor_id=uuid4()
        )
        db_session.add(change_event)
        db_session.commit()
        db_session.refresh(change_event)

        # Verify it was created
        assert change_event.id is not None
        assert change_event.created_at is not None  # Timestamp auto-set by DB
        assert change_event.event_type == "CREATED"

    def test_cannot_update_change_event(self, db_session: Session):
        """
        TDD RED: Test that UPDATE on change_events raises error.

        Expected: ProgrammingError with message about immutability
        Status: FAILING (trigger not created yet)
        """
        # Create a change event
        change_event = ChangeEvent(
            aggregate_type="licenses",
            aggregate_id=uuid4(),
            event_seq=1,
            event_type="CREATED",
            event_payload={"license_number": "ABC123"},
            actor_id=uuid4()
        )
        db_session.add(change_event)
        db_session.commit()

        # Try to update it (should fail with trigger)
        with pytest.raises(ProgrammingError) as excinfo:
            change_event.event_type = "UPDATED"
            db_session.commit()

        # Verify error message mentions immutability
        assert "Cannot modify audit logs" in str(excinfo.value)

    def test_cannot_delete_change_event(self, db_session: Session):
        """
        TDD RED: Test that DELETE on change_events raises error.

        Expected: ProgrammingError with message about immutability
        Status: FAILING (trigger not created yet)
        """
        # Create a change event
        change_event = ChangeEvent(
            aggregate_type="licenses",
            aggregate_id=uuid4(),
            event_seq=1,
            event_type="CREATED",
            event_payload={"data": "test"},
            actor_id=uuid4()
        )
        db_session.add(change_event)
        db_session.commit()

        # Try to delete it (should fail with trigger)
        with pytest.raises(ProgrammingError) as excinfo:
            db_session.delete(change_event)
            db_session.commit()

        # Verify error message mentions immutability
        assert "Cannot modify audit logs" in str(excinfo.value)


class TestKeystrokeLogsImmutability:
    """Test that keystroke_logs table is truly immutable."""

    def test_can_insert_keystroke_log(self, db_session: Session):
        """
        TDD RED: Control test - verify INSERT works normally.

        Expected: INSERT succeeds
        Status: Should PASS (basic functionality)
        """
        # Create a keystroke log
        keystroke_log = KeystrokeLog(
            user_id=uuid4(),
            session_id=str(uuid4()),
            field_name="license_number",
            keystroke_data={"keys": ["A", "B", "C"]},
            timestamp=datetime.utcnow()
        )
        db_session.add(keystroke_log)
        db_session.commit()
        db_session.refresh(keystroke_log)

        # Verify it was created
        assert keystroke_log.id is not None
        assert keystroke_log.created_at is not None  # Timestamp auto-set by DB
        assert keystroke_log.field_name == "license_number"

    def test_cannot_update_keystroke_log(self, db_session: Session):
        """
        TDD RED: Test that UPDATE on keystroke_logs raises error.

        Expected: ProgrammingError with message about immutability
        Status: FAILING (trigger not created yet)
        """
        # Create a keystroke log
        keystroke_log = KeystrokeLog(
            user_id=uuid4(),
            session_id=str(uuid4()),
            field_name="original_field",
            keystroke_data={"keys": ["X"]},
            timestamp=datetime.utcnow()
        )
        db_session.add(keystroke_log)
        db_session.commit()

        # Try to update it (should fail with trigger)
        with pytest.raises(ProgrammingError) as excinfo:
            keystroke_log.field_name = "modified_field"
            db_session.commit()

        # Verify error message mentions immutability
        assert "Cannot modify audit logs" in str(excinfo.value)

    def test_cannot_delete_keystroke_log(self, db_session: Session):
        """
        TDD RED: Test that DELETE on keystroke_logs raises error.

        Expected: ProgrammingError with message about immutability
        Status: FAILING (trigger not created yet)
        """
        # Create a keystroke log
        keystroke_log = KeystrokeLog(
            user_id=uuid4(),
            session_id=str(uuid4()),
            field_name="test_field",
            keystroke_data={"keys": []},
            timestamp=datetime.utcnow()
        )
        db_session.add(keystroke_log)
        db_session.commit()

        # Try to delete it (should fail with trigger)
        with pytest.raises(ProgrammingError) as excinfo:
            db_session.delete(keystroke_log)
            db_session.commit()

        # Verify error message mentions immutability
        assert "Cannot modify audit logs" in str(excinfo.value)
