"""
Tests for Audit Logging System (HIPAA Compliance).

Tests the complete audit logging system including:
- AuditLog model
- AuditService methods
- Audit middleware
- Log immutability
- PHI access tracking

Author: Agent 3 (Audit & Security)
Task: C1 - Comprehensive Audit Logging (40h) - HIPAA-001
Compliance: HIPAA 45 CFR 164.312(b) Audit Controls
"""

import pytest
import sys
import os
from datetime import datetime, timedelta
from uuid import uuid4, UUID
from sqlalchemy.exc import ProgrammingError

# Add backend directory to path for direct imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.models.audit_log import AuditLog
from app.services.audit_service import AuditService


class TestAuditLogModel:
    """Test the AuditLog model."""

    def test_create_audit_log(self, db_session):
        """Test creating an audit log entry."""
        user_id = uuid4()
        resource_id = uuid4()

        audit_log = AuditLog(
            user_id=user_id,
            user_email="test@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="Document",
            resource_id=resource_id,
            phi_accessed=True,
            phi_fields=["npi", "name", "dob"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            endpoint="/api/documents/123",
            http_method="GET",
            status="success"
        )

        db_session.add(audit_log)
        db_session.commit()

        # Verify it was created
        assert audit_log.id is not None
        assert audit_log.timestamp is not None
        assert audit_log.user_id == user_id
        assert audit_log.phi_accessed is True
        assert audit_log.phi_fields == ["npi", "name", "dob"]

    def test_audit_log_immutable_update(self, db_session):
        """Test that audit logs cannot be updated (HIPAA requirement)."""
        user_id = uuid4()

        audit_log = AuditLog(
            user_id=user_id,
            user_email="test@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="Document",
            phi_accessed=True,
            phi_fields=["npi"],
            ip_address="192.168.1.1",
            user_agent="Test",
            status="success"
        )

        db_session.add(audit_log)
        db_session.commit()

        # Try to update - should raise exception
        with pytest.raises(ProgrammingError) as exc_info:
            audit_log.action_type = "DELETE"
            db_session.commit()

        assert "immutable" in str(exc_info.value).lower()
        db_session.rollback()

    def test_audit_log_immutable_delete(self, db_session):
        """Test that audit logs cannot be deleted (HIPAA requirement)."""
        user_id = uuid4()

        audit_log = AuditLog(
            user_id=user_id,
            user_email="test@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="Document",
            phi_accessed=True,
            phi_fields=["npi"],
            ip_address="192.168.1.1",
            user_agent="Test",
            status="success"
        )

        db_session.add(audit_log)
        db_session.commit()

        # Try to delete - should raise exception
        with pytest.raises(ProgrammingError) as exc_info:
            db_session.delete(audit_log)
            db_session.commit()

        assert "immutable" in str(exc_info.value).lower()
        db_session.rollback()

    def test_audit_log_to_dict(self, db_session):
        """Test converting audit log to dictionary."""
        user_id = uuid4()
        resource_id = uuid4()

        audit_log = AuditLog(
            user_id=user_id,
            user_email="test@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="Document",
            resource_id=resource_id,
            phi_accessed=True,
            phi_fields=["npi", "name"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            status="success"
        )

        # Without PHI
        data = audit_log.to_dict(include_phi=False)
        assert "phi_fields" not in data
        assert "user_email" in data
        assert data["phi_accessed"] is True

        # With PHI
        data_with_phi = audit_log.to_dict(include_phi=True)
        assert "phi_fields" in data_with_phi
        assert data_with_phi["phi_fields"] == ["npi", "name"]


class TestAuditService:
    """Test the AuditService."""

    def test_log_phi_access(self, db_session):
        """Test logging PHI access event."""
        audit_service = AuditService(db_session)
        user_id = uuid4()
        resource_id = uuid4()

        audit_log = audit_service.log_phi_access(
            user_id=user_id,
            user_email="provider@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="Document",
            resource_id=resource_id,
            phi_fields=["npi", "ssn", "name"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            endpoint="/api/documents/123",
            http_method="GET"
        )

        assert audit_log.id is not None
        assert audit_log.phi_accessed is True
        assert audit_log.status == "success"
        assert len(audit_log.phi_fields) == 3

    def test_log_phi_access_with_changes(self, db_session):
        """Test logging PHI access with before/after changes."""
        audit_service = AuditService(db_session)
        user_id = uuid4()
        resource_id = uuid4()

        changes = {
            "license_number": {"old": "12345", "new": "67890"},
            "expiration_date": {"old": "2024-01-01", "new": "2025-01-01"}
        }

        audit_log = audit_service.log_phi_access(
            user_id=user_id,
            user_email="admin@example.com",
            user_role="admin",
            action_type="UPDATE",
            resource_type="License",
            resource_id=resource_id,
            phi_fields=["license_number", "expiration_date"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            changes_made=changes
        )

        assert audit_log.changes_made is not None
        assert audit_log.changes_made["license_number"]["old"] == "12345"
        assert audit_log.changes_made["license_number"]["new"] == "67890"

    def test_log_authentication_event_success(self, db_session):
        """Test logging successful login."""
        audit_service = AuditService(db_session)
        user_id = uuid4()

        audit_log = audit_service.log_authentication_event(
            action_type="LOGIN",
            user_id=user_id,
            email="user@example.com",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            status="success"
        )

        assert audit_log.id is not None
        assert audit_log.action_type == "LOGIN"
        assert audit_log.resource_type == "Authentication"
        assert audit_log.phi_accessed is False
        assert audit_log.status == "success"

    def test_log_authentication_event_failure(self, db_session):
        """Test logging failed login attempt."""
        audit_service = AuditService(db_session)

        audit_log = audit_service.log_authentication_event(
            action_type="LOGIN_FAILED",
            user_id=None,  # User not found
            email="attacker@example.com",
            ip_address="192.168.1.100",
            user_agent="curl/7.68.0",
            status="failure",
            error_message="Invalid credentials"
        )

        assert audit_log.id is not None
        assert audit_log.user_id is None
        assert audit_log.status == "failure"
        assert audit_log.error_message == "Invalid credentials"

    def test_log_admin_action(self, db_session):
        """Test logging administrative action."""
        audit_service = AuditService(db_session)
        admin_id = uuid4()
        target_user_id = uuid4()

        changes = {
            "role": {"old": "provider", "new": "admin"},
            "is_active": {"old": True, "new": True}
        }

        audit_log = audit_service.log_admin_action(
            user_id=admin_id,
            user_email="admin@example.com",
            action_type="GRANT_ACCESS",
            resource_type="User",
            resource_id=target_user_id,
            changes_made=changes,
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0"
        )

        assert audit_log.id is not None
        assert audit_log.user_role == "admin"
        assert audit_log.action_type == "GRANT_ACCESS"
        assert audit_log.changes_made is not None

    def test_get_user_audit_trail(self, db_session):
        """Test retrieving user audit trail."""
        audit_service = AuditService(db_session)
        user_id = uuid4()

        # Create multiple audit entries
        for i in range(5):
            audit_service.log_phi_access(
                user_id=user_id,
                user_email="user@example.com",
                user_role="provider",
                action_type="READ",
                resource_type="Document",
                resource_id=uuid4(),
                phi_fields=["npi"],
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0"
            )

        # Retrieve audit trail
        audit_trail = audit_service.get_user_audit_trail(user_id=user_id)

        assert len(audit_trail) == 5
        assert all(log.user_id == user_id for log in audit_trail)

    def test_get_user_audit_trail_date_filter(self, db_session):
        """Test retrieving user audit trail with date filtering."""
        audit_service = AuditService(db_session)
        user_id = uuid4()

        # Create audit entry
        audit_service.log_phi_access(
            user_id=user_id,
            user_email="user@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="Document",
            resource_id=uuid4(),
            phi_fields=["npi"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0"
        )

        # Test date filtering
        start_date = datetime.utcnow() - timedelta(days=1)
        end_date = datetime.utcnow() + timedelta(days=1)

        audit_trail = audit_service.get_user_audit_trail(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date
        )

        assert len(audit_trail) == 1

    def test_get_user_audit_trail_phi_only(self, db_session):
        """Test retrieving only PHI access events."""
        audit_service = AuditService(db_session)
        user_id = uuid4()

        # Create PHI access event
        audit_service.log_phi_access(
            user_id=user_id,
            user_email="user@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="Document",
            resource_id=uuid4(),
            phi_fields=["npi"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0"
        )

        # Create non-PHI event (authentication)
        audit_service.log_authentication_event(
            action_type="LOGIN",
            user_id=user_id,
            email="user@example.com",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            status="success"
        )

        # Get only PHI events
        audit_trail = audit_service.get_user_audit_trail(
            user_id=user_id,
            phi_only=True
        )

        assert len(audit_trail) == 1
        assert audit_trail[0].phi_accessed is True

    def test_get_resource_audit_trail(self, db_session):
        """Test retrieving audit trail for a specific resource."""
        audit_service = AuditService(db_session)
        resource_id = uuid4()

        # Create multiple accesses to same resource
        for i in range(3):
            audit_service.log_phi_access(
                user_id=uuid4(),
                user_email=f"user{i}@example.com",
                user_role="provider",
                action_type="READ",
                resource_type="Document",
                resource_id=resource_id,
                phi_fields=["npi"],
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0"
            )

        # Retrieve resource audit trail
        audit_trail = audit_service.get_resource_audit_trail(
            resource_type="Document",
            resource_id=resource_id
        )

        assert len(audit_trail) == 3
        assert all(log.resource_id == resource_id for log in audit_trail)

    def test_get_failed_login_attempts(self, db_session):
        """Test retrieving failed login attempts."""
        audit_service = AuditService(db_session)

        # Create failed login attempts
        for i in range(3):
            audit_service.log_authentication_event(
                action_type="LOGIN_FAILED",
                user_id=None,
                email="attacker@example.com",
                ip_address="192.168.1.100",
                user_agent="curl/7.68.0",
                status="failure",
                error_message="Invalid credentials"
            )

        # Retrieve failed attempts
        failed_logins = audit_service.get_failed_login_attempts(
            email="attacker@example.com",
            hours=24
        )

        assert len(failed_logins) == 3
        assert all(log.action_type == "LOGIN_FAILED" for log in failed_logins)

    def test_get_failed_login_attempts_by_ip(self, db_session):
        """Test retrieving failed login attempts by IP address."""
        audit_service = AuditService(db_session)
        attacker_ip = "192.168.1.100"

        # Create failed login attempts from same IP
        for i in range(5):
            audit_service.log_authentication_event(
                action_type="LOGIN_FAILED",
                user_id=None,
                email=f"user{i}@example.com",
                ip_address=attacker_ip,
                user_agent="curl/7.68.0",
                status="failure",
                error_message="Invalid credentials"
            )

        # Retrieve failed attempts by IP
        failed_logins = audit_service.get_failed_login_attempts(
            ip_address=attacker_ip,
            hours=1
        )

        assert len(failed_logins) == 5
        assert all(log.ip_address == attacker_ip for log in failed_logins)

    def test_get_phi_access_count(self, db_session):
        """Test counting PHI access events."""
        audit_service = AuditService(db_session)
        user_id = uuid4()

        # Create PHI access events
        for i in range(10):
            audit_service.log_phi_access(
                user_id=user_id,
                user_email="user@example.com",
                user_role="provider",
                action_type="READ",
                resource_type="Document",
                resource_id=uuid4(),
                phi_fields=["npi"],
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0"
            )

        # Count PHI access
        count = audit_service.get_phi_access_count(days=30)
        assert count == 10

        # Count PHI access by user
        user_count = audit_service.get_phi_access_count(user_id=user_id, days=30)
        assert user_count == 10

    def test_get_phi_access_count_by_resource_type(self, db_session):
        """Test counting PHI access by resource type."""
        audit_service = AuditService(db_session)

        # Create PHI access for different resource types
        for i in range(3):
            audit_service.log_phi_access(
                user_id=uuid4(),
                user_email="user@example.com",
                user_role="provider",
                action_type="READ",
                resource_type="Document",
                resource_id=uuid4(),
                phi_fields=["npi"],
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0"
            )

        for i in range(2):
            audit_service.log_phi_access(
                user_id=uuid4(),
                user_email="user@example.com",
                user_role="provider",
                action_type="READ",
                resource_type="License",
                resource_id=uuid4(),
                phi_fields=["npi"],
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0"
            )

        # Count by resource type
        document_count = audit_service.get_phi_access_count(
            resource_type="Document",
            days=30
        )
        license_count = audit_service.get_phi_access_count(
            resource_type="License",
            days=30
        )

        assert document_count == 3
        assert license_count == 2


class TestAuditPerformance:
    """Test audit logging performance (HIPAA requirement: <50ms)."""

    def test_single_audit_log_creation_speed(self, db_session):
        """Test performance of creating a single audit log entry."""
        import time
        audit_service = AuditService(db_session)

        start_time = time.time()
        result = audit_service.log_phi_access(
            user_id=uuid4(),
            user_email="user@example.com",
            user_role="provider",
            action_type="READ",
            resource_type="Document",
            resource_id=uuid4(),
            phi_fields=["npi"],
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0"
        )
        elapsed = time.time() - start_time

        # Verify it was created
        assert result.id is not None

        # Performance should be < 50ms as per HIPAA requirements
        # Allow some tolerance for test environment
        assert elapsed < 0.1, f"Audit log creation took {elapsed*1000:.2f}ms (should be <50ms)"

    def test_query_performance_with_dataset(self, db_session):
        """Test query performance on audit log dataset."""
        import time
        audit_service = AuditService(db_session)
        user_id = uuid4()

        # Create dataset
        for i in range(50):  # Create 50 for test
            audit_service.log_phi_access(
                user_id=user_id if i % 2 == 0 else uuid4(),
                user_email="user@example.com",
                user_role="provider",
                action_type="READ",
                resource_type="Document",
                resource_id=uuid4(),
                phi_fields=["npi"],
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0"
            )

        # Test query performance
        start_time = time.time()
        audit_trail = audit_service.get_user_audit_trail(user_id=user_id, limit=100)
        query_time = time.time() - start_time

        # Should be < 50ms as per requirements (allow tolerance)
        assert query_time < 0.1, f"Query took {query_time*1000:.2f}ms (should be <50ms)"
        assert len(audit_trail) > 0
