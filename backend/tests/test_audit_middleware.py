"""
Test Audit Logging Middleware (HIPAA Compliance Requirement)

This test file verifies that the audit logging middleware automatically
logs all PHI access events as required by HIPAA 45 CFR 164.312(b).

Test file: backend/tests/test_audit_middleware.py
Purpose: Verify automatic audit logging for all PHI endpoints
Session: 20251111-205303
Agent: Agent Audit-1 (Backend)
TDD Phase: RED (write tests first, all should FAIL until middleware is registered)
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from uuid import uuid4

from app.models.audit_log import AuditLog
from app.models.user import User, UserRole
from app.core.security import hash_password, create_access_token


class TestAuditMiddlewareBasicFunctionality:
    """Test basic audit middleware functionality."""

    def test_phi_endpoint_creates_audit_log(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that accessing PHI endpoint creates audit log.

        Expected: audit_logs table has new entry after request
        Status: FAILING (middleware not registered yet)
        """
        # Verify no audit logs exist initially
        initial_count = db_session.query(AuditLog).count()
        assert initial_count == 0

        # Make authenticated request to PHI endpoint (GET /api/licenses)
        response = client.get("/api/licenses", headers=auth_headers)

        # Request should succeed (or fail with 404, but not 401/403)
        assert response.status_code in [200, 404]

        # Check audit log was created
        final_count = db_session.query(AuditLog).count()
        assert final_count == 1, "Audit log should be created for PHI endpoint access"

        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.endpoint == "/api/licenses"
        assert audit_log.http_method == "GET"
        assert audit_log.user_id == sample_user.id
        assert audit_log.user_email == sample_user.email
        assert audit_log.phi_accessed is True
        assert audit_log.created_at is not None  # Timestamp auto-set by DB

    def test_non_phi_endpoint_no_audit_log(self, client: TestClient, db_session: Session):
        """
        TDD RED: Test that non-PHI endpoints don't create audit logs.

        Expected: No audit log for /health or /metrics endpoints
        Status: FAILING (middleware not registered yet)
        """
        # Verify no audit logs initially
        initial_count = db_session.query(AuditLog).count()
        assert initial_count == 0

        # Access health endpoint (non-PHI)
        response = client.get("/health")
        assert response.status_code == 200

        # No audit log should be created
        final_count = db_session.query(AuditLog).count()
        assert final_count == 0, "Non-PHI endpoints should not create audit logs"

    def test_unauthenticated_request_no_audit_log(self, client: TestClient, db_session: Session):
        """
        TDD RED: Test that unauthenticated requests don't create audit logs.

        Expected: No audit log for unauthenticated requests to PHI endpoints
        Status: FAILING (middleware not registered yet)
        """
        # Verify no audit logs initially
        initial_count = db_session.query(AuditLog).count()
        assert initial_count == 0

        # Try to access PHI endpoint without authentication
        response = client.get("/api/licenses")

        # Should get 401/403 (unauthorized/forbidden)
        assert response.status_code in [401, 403]

        # No audit log should be created (no user to attribute)
        final_count = db_session.query(AuditLog).count()
        assert final_count == 0, "Unauthenticated requests should not create audit logs"


class TestPHIEndpointDetection:
    """Test PHI endpoint detection logic."""

    def test_documents_endpoint_detected_as_phi(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that /api/documents is detected as PHI endpoint.

        Expected: Audit log created for documents access
        Status: FAILING (middleware not registered yet)
        """
        response = client.get("/api/documents", headers=auth_headers)

        # Check audit log was created
        audit_logs = db_session.query(AuditLog).all()
        assert len(audit_logs) == 1
        assert audit_logs[0].resource_type == "Document"
        assert audit_logs[0].phi_accessed is True

    def test_licenses_endpoint_detected_as_phi(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that /api/licenses is detected as PHI endpoint.

        Expected: Audit log created for licenses access
        Status: FAILING (middleware not registered yet)
        """
        response = client.get("/api/licenses", headers=auth_headers)

        # Check audit log was created
        audit_logs = db_session.query(AuditLog).all()
        assert len(audit_logs) == 1
        assert audit_logs[0].resource_type == "License"
        assert audit_logs[0].phi_accessed is True

    def test_cme_activities_endpoint_detected_as_phi(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that /api/cme-activities is detected as PHI endpoint.

        Expected: Audit log created for CME access
        Status: FAILING (middleware not registered yet)
        """
        response = client.get("/api/cme-activities", headers=auth_headers)

        # Check audit log was created
        audit_logs = db_session.query(AuditLog).all()
        assert len(audit_logs) == 1
        assert audit_logs[0].resource_type == "CME"
        assert audit_logs[0].phi_accessed is True

    def test_users_endpoint_detected_as_phi(self, client: TestClient, db_session: Session, sample_admin: User):
        """
        TDD RED: Test that /api/users is detected as PHI endpoint.

        Expected: Audit log created for users access
        Status: FAILING (middleware not registered yet)
        """
        # Create admin token
        admin_token = create_access_token(data={"sub": str(sample_admin.id), "email": sample_admin.email})
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        response = client.get("/api/users", headers=admin_headers)

        # Check audit log was created
        audit_logs = db_session.query(AuditLog).all()
        assert len(audit_logs) == 1
        assert audit_logs[0].resource_type == "User"
        assert audit_logs[0].phi_accessed is True


class TestHTTPMethodMapping:
    """Test that HTTP methods are correctly mapped to audit actions."""

    def test_get_request_logged_as_read(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that GET requests are logged with action_type from http_method.

        Expected: Audit log has http_method = 'GET'
        Status: FAILING (middleware not registered yet)
        """
        response = client.get("/api/licenses", headers=auth_headers)

        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.http_method == "GET"

    def test_post_request_logged_as_create(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that POST requests are logged with action_type from http_method.

        Expected: Audit log has http_method = 'POST'
        Status: FAILING (middleware not registered yet)
        """
        response = client.post("/api/licenses", headers=auth_headers, json={"test": "data"})

        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.http_method == "POST"

    def test_put_request_logged_as_update(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that PUT requests are logged with action_type from http_method.

        Expected: Audit log has http_method = 'PUT'
        Status: FAILING (middleware not registered yet)
        """
        license_id = uuid4()
        response = client.put(f"/api/licenses/{license_id}", headers=auth_headers, json={"test": "data"})

        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.http_method == "PUT"

    def test_delete_request_logged_as_delete(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that DELETE requests are logged with action_type from http_method.

        Expected: Audit log has http_method = 'DELETE'
        Status: FAILING (middleware not registered yet)
        """
        license_id = uuid4()
        response = client.delete(f"/api/licenses/{license_id}", headers=auth_headers)

        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.http_method == "DELETE"


class TestAuditLogDetails:
    """Test that audit logs capture all required details."""

    def test_audit_log_captures_user_details(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that audit logs capture user ID, email, and role.

        Expected: Audit log has complete user attribution
        Status: FAILING (middleware not registered yet)
        """
        response = client.get("/api/licenses", headers=auth_headers)

        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.user_id == sample_user.id
        assert audit_log.user_email == sample_user.email
        assert audit_log.user_role == sample_user.role

    def test_audit_log_captures_request_details(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that audit logs capture IP, user agent, endpoint.

        Expected: Audit log has complete request context
        Status: FAILING (middleware not registered yet)
        """
        # Add user-agent header
        headers_with_ua = {**auth_headers, "user-agent": "TestClient/1.0"}

        response = client.get("/api/licenses", headers=headers_with_ua)

        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.endpoint == "/api/licenses"
        assert audit_log.ip_address is not None
        assert audit_log.user_agent == "TestClient/1.0"

    def test_audit_log_has_request_id(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that audit logs include request ID for tracing.

        Expected: Audit log has request_id and response has X-Request-ID header
        Status: FAILING (middleware not registered yet)
        """
        response = client.get("/api/licenses", headers=auth_headers)

        # Check response has X-Request-ID header
        assert "X-Request-ID" in response.headers
        request_id = response.headers["X-Request-ID"]

        # Check audit log has same request ID
        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.request_id == request_id

    def test_audit_log_captures_resource_id_from_path(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that audit logs extract resource ID from URL path.

        Expected: Audit log has resource_id extracted from /api/licenses/{uuid}
        Status: FAILING (middleware not registered yet)
        """
        license_id = uuid4()
        response = client.get(f"/api/licenses/{license_id}", headers=auth_headers)

        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.resource_id == license_id


class TestAuditLogTimestamps:
    """Test that timestamps are automatically set by database."""

    def test_timestamp_auto_set_by_database(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that created_at timestamp is automatically set by DB.

        Expected: Audit log has created_at set by server default now()
        Status: FAILING (middleware not registered yet)
        """
        from datetime import datetime, timedelta

        before_request = datetime.utcnow()

        response = client.get("/api/licenses", headers=auth_headers)

        after_request = datetime.utcnow()

        audit_log = db_session.query(AuditLog).first()
        assert audit_log is not None
        assert audit_log.created_at is not None

        # Verify timestamp is within reasonable range
        # Remove timezone info for comparison
        created_at_naive = audit_log.created_at.replace(tzinfo=None)
        assert before_request <= created_at_naive <= after_request + timedelta(seconds=1)


class TestMultiplePHIAccess:
    """Test that multiple PHI accesses create separate audit logs."""

    def test_multiple_requests_create_multiple_logs(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that multiple PHI accesses create separate audit logs.

        Expected: Each request creates a separate audit log entry
        Status: FAILING (middleware not registered yet)
        """
        # Make multiple requests
        client.get("/api/licenses", headers=auth_headers)
        client.get("/api/documents", headers=auth_headers)
        client.get("/api/cme-activities", headers=auth_headers)

        # Should have 3 separate audit logs
        audit_logs = db_session.query(AuditLog).all()
        assert len(audit_logs) == 3

        # Verify each log is for different endpoint
        endpoints = {log.endpoint for log in audit_logs}
        assert "/api/licenses" in endpoints
        assert "/api/documents" in endpoints
        assert "/api/cme-activities" in endpoints


class TestErrorHandling:
    """Test that audit middleware handles errors gracefully."""

    def test_failed_request_not_logged(self, client: TestClient, db_session: Session, sample_user: User, auth_headers: dict):
        """
        TDD RED: Test that failed requests (4xx/5xx) are not logged.

        Expected: Only successful requests (2xx/3xx) create audit logs
        Status: FAILING (middleware not registered yet)

        Note: Current middleware implementation only logs status_code < 400
        """
        # This should fail (nonexistent resource)
        fake_id = uuid4()
        response = client.get(f"/api/licenses/{fake_id}", headers=auth_headers)

        # If it returns 404, no audit log should be created
        if response.status_code >= 400:
            audit_logs = db_session.query(AuditLog).all()
            assert len(audit_logs) == 0, "Failed requests should not create audit logs"
