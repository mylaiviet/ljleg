"""
Audit Service for HIPAA-compliant audit logging.

Per HIPAA 45 CFR 164.312(b): Record and examine activity in systems containing PHI.

This service provides methods to log:
- PHI access events (CREATE, READ, UPDATE, DELETE)
- Authentication events (LOGIN, LOGOUT, failures)
- Administrative actions (GRANT_ACCESS, REVOKE_ACCESS, etc.)

CRITICAL: All PHI access MUST be logged for HIPAA compliance.

Author: Agent 3 (Audit & Security)
Module: services
Compliance: HIPAA 45 CFR 164.312(b) Audit Controls
Task: C1 - Comprehensive Audit Logging (40h) - HIPAA-001
"""

from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Import metrics recording functions (Phase 3: TelemetryOps)
try:
    from app.middleware.metrics import record_audit_event, record_phi_access
except ImportError:
    # Fallback if metrics module not available
    def record_audit_event(*args, **kwargs):
        pass

    def record_phi_access(*args, **kwargs):
        pass


class AuditService:
    """
    Service for creating and querying audit logs.

    This service is CRITICAL for HIPAA compliance. Every PHI access event
    must be logged through this service.

    Usage:
        audit_service = AuditService(db)
        audit_service.log_phi_access(
            user_id=user.id,
            action_type="READ",
            resource_type="Document",
            resource_id=document.id,
            phi_fields=["npi", "name", "dob"],
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent")
        )
    """

    def __init__(self, db: Session):
        """
        Initialize AuditService with database session.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def log_phi_access(
        self,
        user_id: UUID,
        user_email: str,
        user_role: str,
        action_type: str,
        resource_type: str,
        resource_id: UUID,
        phi_fields: List[str],
        ip_address: str,
        user_agent: str,
        endpoint: Optional[str] = None,
        http_method: Optional[str] = None,
        request_id: Optional[str] = None,
        changes_made: Optional[Dict] = None,
        status: str = "success",
        error_message: Optional[str] = None
    ) -> AuditLog:
        """
        Log PHI access event (CRITICAL FOR HIPAA).

        This method MUST be called every time Protected Health Information is accessed.

        Args:
            user_id: UUID of user who performed the action
            user_email: Email of user (for audit trail even if user deleted)
            user_role: Role of user (admin, provider, delegate)
            action_type: Action performed (READ, CREATE, UPDATE, DELETE)
            resource_type: Type of resource (Document, License, User, CME)
            resource_id: ID of the resource accessed
            phi_fields: List of PHI fields accessed (e.g., ["npi", "ssn", "name", "dob"])
            ip_address: IP address of request
            user_agent: Browser/client user agent
            endpoint: API endpoint accessed (e.g., /api/documents/123)
            http_method: HTTP method (GET, POST, PUT, DELETE)
            request_id: Unique request ID for tracing
            changes_made: Dict with before/after values for updates
            status: Status of operation (success, failure, denied)
            error_message: Error message if status is failure or denied

        Returns:
            Created AuditLog entry

        Example:
            audit_service.log_phi_access(
                user_id=user.id,
                user_email=user.email,
                user_role="provider",
                action_type="READ",
                resource_type="Document",
                resource_id=document.id,
                phi_fields=["npi", "name", "dob"],
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0...",
                endpoint="/api/documents/123",
                http_method="GET"
            )
        """
        try:
            audit_entry = AuditLog(
                user_id=user_id,
                user_email=user_email,
                user_role=user_role,
                action_type=action_type,
                resource_type=resource_type,
                resource_id=resource_id,
                phi_accessed=True,  # This is a PHI access event
                phi_fields=phi_fields,
                ip_address=ip_address,
                user_agent=user_agent,
                endpoint=endpoint,
                http_method=http_method,
                request_id=request_id,
                changes_made=changes_made,
                status=status,
                error_message=error_message
            )

            self.db.add(audit_entry)

            # CRITICAL: Commit immediately (cannot be rolled back with other transactions)
            # This ensures audit logs are written even if the main transaction fails
            self.db.commit()
            self.db.refresh(audit_entry)

            logger.info(
                f"PHI access logged: user={user_email}, action={action_type}, "
                f"resource={resource_type}/{resource_id}, status={status}"
            )

            # Record metrics for observability (Phase 3: TelemetryOps)
            record_audit_event(
                event_type=action_type,
                resource_type=resource_type,
                status=status
            )
            record_phi_access(action_type=action_type, resource_type=resource_type)

            return audit_entry

        except Exception as e:
            logger.error(f"Failed to log PHI access: {str(e)}")
            # Even if audit logging fails, we must not crash the application
            # But we should log the error for investigation
            self.db.rollback()
            raise

    def log_authentication_event(
        self,
        action_type: str,
        user_id: Optional[UUID],
        email: str,
        ip_address: str,
        user_agent: str,
        status: str,
        error_message: Optional[str] = None,
        request_id: Optional[str] = None
    ) -> AuditLog:
        """
        Log authentication events (login, logout, failures).

        Args:
            action_type: Action type (LOGIN, LOGOUT, LOGIN_FAILED, MFA_FAILED)
            user_id: UUID of user (None for failed logins where user not found)
            email: Email address used in authentication attempt
            ip_address: IP address of request
            user_agent: Browser/client user agent
            status: Status (success, failure)
            error_message: Error message if status is failure
            request_id: Unique request ID for tracing

        Returns:
            Created AuditLog entry

        Example:
            # Successful login
            audit_service.log_authentication_event(
                action_type="LOGIN",
                user_id=user.id,
                email=user.email,
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0...",
                status="success"
            )

            # Failed login
            audit_service.log_authentication_event(
                action_type="LOGIN_FAILED",
                user_id=None,
                email="attacker@example.com",
                ip_address="192.168.1.1",
                user_agent="Python requests",
                status="failure",
                error_message="Invalid credentials"
            )
        """
        try:
            audit_entry = AuditLog(
                user_id=user_id,
                user_email=email,
                user_role=None,  # Role not known for failed logins
                action_type=action_type,
                resource_type="Authentication",
                resource_id=None,
                phi_accessed=False,  # Authentication events don't access PHI
                phi_fields=None,
                ip_address=ip_address,
                user_agent=user_agent,
                endpoint=None,
                http_method=None,
                request_id=request_id,
                changes_made=None,
                status=status,
                error_message=error_message
            )

            self.db.add(audit_entry)
            self.db.commit()
            self.db.refresh(audit_entry)

            logger.info(
                f"Authentication event logged: action={action_type}, "
                f"email={email}, status={status}"
            )

            return audit_entry

        except Exception as e:
            logger.error(f"Failed to log authentication event: {str(e)}")
            self.db.rollback()
            raise

    def log_admin_action(
        self,
        user_id: UUID,
        user_email: str,
        action_type: str,
        resource_type: str,
        resource_id: UUID,
        changes_made: Dict,
        ip_address: str,
        user_agent: str,
        request_id: Optional[str] = None,
        phi_accessed: bool = False,
        phi_fields: Optional[List[str]] = None
    ) -> AuditLog:
        """
        Log administrative actions (high-privilege operations).

        Args:
            user_id: UUID of admin user
            user_email: Email of admin user
            action_type: Action type (GRANT_ACCESS, REVOKE_ACCESS, DELETE_USER, EXPORT_DATA)
            resource_type: Type of resource affected
            resource_id: ID of resource affected
            changes_made: Dict with details of changes
            ip_address: IP address of request
            user_agent: Browser/client user agent
            request_id: Unique request ID for tracing
            phi_accessed: Whether PHI was accessed during this action
            phi_fields: List of PHI fields accessed (if any)

        Returns:
            Created AuditLog entry

        Example:
            audit_service.log_admin_action(
                user_id=admin.id,
                user_email=admin.email,
                action_type="GRANT_ACCESS",
                resource_type="User",
                resource_id=target_user.id,
                changes_made={
                    "role": {"old": "provider", "new": "admin"}
                },
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0..."
            )
        """
        try:
            audit_entry = AuditLog(
                user_id=user_id,
                user_email=user_email,
                user_role="admin",
                action_type=action_type,
                resource_type=resource_type,
                resource_id=resource_id,
                phi_accessed=phi_accessed,
                phi_fields=phi_fields,
                ip_address=ip_address,
                user_agent=user_agent,
                endpoint=None,
                http_method=None,
                request_id=request_id,
                changes_made=changes_made,
                status="success",
                error_message=None
            )

            self.db.add(audit_entry)
            self.db.commit()
            self.db.refresh(audit_entry)

            logger.info(
                f"Admin action logged: user={user_email}, action={action_type}, "
                f"resource={resource_type}/{resource_id}"
            )

            return audit_entry

        except Exception as e:
            logger.error(f"Failed to log admin action: {str(e)}")
            self.db.rollback()
            raise

    def get_user_audit_trail(
        self,
        user_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        action_type: Optional[str] = None,
        limit: int = 100,
        phi_only: bool = False
    ) -> List[AuditLog]:
        """
        Get audit trail for a specific user.

        Used by admins to review user activity and for compliance audits.

        Args:
            user_id: UUID of user to audit
            start_date: Start date for audit period (optional)
            end_date: End date for audit period (optional)
            action_type: Filter by specific action type (optional)
            limit: Maximum number of records to return (default: 100)
            phi_only: Only return PHI access events (default: False)

        Returns:
            List of AuditLog entries sorted by timestamp (newest first)

        Example:
            # Get all PHI access by user in last 30 days
            from datetime import datetime, timedelta
            audit_trail = audit_service.get_user_audit_trail(
                user_id=user.id,
                start_date=datetime.now() - timedelta(days=30),
                phi_only=True
            )
        """
        query = self.db.query(AuditLog).filter(AuditLog.user_id == user_id)

        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)
        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)
        if action_type:
            query = query.filter(AuditLog.action_type == action_type)
        if phi_only:
            query = query.filter(AuditLog.phi_accessed == True)

        query = query.order_by(AuditLog.timestamp.desc()).limit(limit)

        return query.all()

    def get_resource_audit_trail(
        self,
        resource_type: str,
        resource_id: UUID,
        limit: int = 100
    ) -> List[AuditLog]:
        """
        Get audit trail for a specific resource (e.g., a document).

        Shows who accessed/modified the resource and when.

        Args:
            resource_type: Type of resource (Document, License, User, CME)
            resource_id: ID of the resource
            limit: Maximum number of records to return (default: 100)

        Returns:
            List of AuditLog entries sorted by timestamp (newest first)

        Example:
            # Get all access to a specific document
            audit_trail = audit_service.get_resource_audit_trail(
                resource_type="Document",
                resource_id=document.id
            )
        """
        return self.db.query(AuditLog)\
            .filter(AuditLog.resource_type == resource_type)\
            .filter(AuditLog.resource_id == resource_id)\
            .order_by(AuditLog.timestamp.desc())\
            .limit(limit)\
            .all()

    def get_failed_login_attempts(
        self,
        email: Optional[str] = None,
        ip_address: Optional[str] = None,
        hours: int = 24,
        limit: int = 100
    ) -> List[AuditLog]:
        """
        Get failed login attempts for security monitoring.

        Args:
            email: Filter by email address (optional)
            ip_address: Filter by IP address (optional)
            hours: Look back this many hours (default: 24)
            limit: Maximum number of records to return (default: 100)

        Returns:
            List of AuditLog entries for failed logins

        Example:
            # Check for brute force attacks from an IP
            failed_logins = audit_service.get_failed_login_attempts(
                ip_address="192.168.1.100",
                hours=1
            )
            if len(failed_logins) > 5:
                # Block IP or trigger alert
                pass
        """
        from datetime import timedelta

        cutoff_time = datetime.utcnow() - timedelta(hours=hours)

        query = self.db.query(AuditLog)\
            .filter(AuditLog.action_type == "LOGIN_FAILED")\
            .filter(AuditLog.timestamp >= cutoff_time)

        if email:
            query = query.filter(AuditLog.user_email == email)
        if ip_address:
            query = query.filter(AuditLog.ip_address == ip_address)

        query = query.order_by(AuditLog.timestamp.desc()).limit(limit)

        return query.all()

    def log_system_event(
        self,
        action_type: str,
        resource_type: str,
        details: Dict[str, Any],
        user_id: Optional[UUID] = None,
        user_email: Optional[str] = None,
        resource_id: Optional[UUID] = None,
        status: str = "success",
        error_message: Optional[str] = None,
        phi_accessed: bool = False,
        phi_fields: Optional[List[str]] = None
    ) -> AuditLog:
        """
        Log system/background events (email notifications, cron jobs, etc.).

        This method is for logging system-initiated events that don't have
        an HTTP request context (no IP address, user agent, etc.).

        Args:
            action_type: Action type (EMAIL_SENT, EMAIL_FAILED, EMAIL_BOUNCED, EMAIL_COMPLAINT, CRON_JOB, etc.)
            resource_type: Type of resource (Email, Notification, System)
            details: Dict with event-specific details
            user_id: UUID of user (if event is user-related)
            user_email: Email of user (if event is user-related)
            resource_id: ID of resource (if applicable)
            status: Status (success, failure)
            error_message: Error message if status is failure
            phi_accessed: Whether PHI was accessed (usually False for system events)
            phi_fields: List of PHI fields accessed (if any)

        Returns:
            Created AuditLog entry

        Example:
            # Log successful email send
            audit_service.log_system_event(
                action_type="EMAIL_SENT",
                resource_type="Email",
                user_id=user.id,
                user_email=user.email,
                details={
                    "recipient": "user@example.com",
                    "template_id": "license_expiration",
                    "message_id": "ses-12345",
                    "subject": "License Expiration Alert"
                },
                status="success"
            )

            # Log email failure
            audit_service.log_system_event(
                action_type="EMAIL_FAILED",
                resource_type="Email",
                user_id=user.id,
                user_email=user.email,
                details={
                    "recipient": "user@example.com",
                    "error": "SES throttling",
                    "retry_count": 3
                },
                status="failure",
                error_message="SES throttling - max retries exceeded"
            )
        """
        try:
            audit_entry = AuditLog(
                user_id=user_id,
                user_email=user_email or "system",
                user_role="system",  # System-initiated events
                action_type=action_type,
                resource_type=resource_type,
                resource_id=resource_id,
                phi_accessed=phi_accessed,
                phi_fields=phi_fields,
                ip_address="127.0.0.1",  # System/localhost for background events
                user_agent="CredentialMate Email Service",  # Identify as system service
                endpoint=None,
                http_method=None,
                request_id=None,
                changes_made=details,  # Event details stored in changes_made field
                status=status,
                error_message=error_message
            )

            self.db.add(audit_entry)

            # CRITICAL: Commit immediately (cannot be rolled back with other transactions)
            # This ensures audit logs are written even if the main transaction fails
            self.db.commit()
            self.db.refresh(audit_entry)

            logger.info(
                f"System event logged: action={action_type}, resource={resource_type}, "
                f"user={user_email or 'system'}, status={status}"
            )

            return audit_entry

        except Exception as e:
            logger.error(f"Failed to log system event: {str(e)}")
            # Even if audit logging fails, we must not crash the application
            # But we should log the error for investigation
            self.db.rollback()
            raise

    def get_phi_access_count(
        self,
        user_id: Optional[UUID] = None,
        resource_type: Optional[str] = None,
        days: int = 30
    ) -> int:
        """
        Get count of PHI access events for reporting.

        Args:
            user_id: Filter by user (optional)
            resource_type: Filter by resource type (optional)
            days: Look back this many days (default: 30)

        Returns:
            Count of PHI access events

        Example:
            # Count all PHI access in last 30 days
            total_phi_access = audit_service.get_phi_access_count()

            # Count PHI access by specific user
            user_phi_access = audit_service.get_phi_access_count(user_id=user.id)
        """
        from datetime import timedelta

        cutoff_time = datetime.utcnow() - timedelta(days=days)

        query = self.db.query(AuditLog)\
            .filter(AuditLog.phi_accessed == True)\
            .filter(AuditLog.timestamp >= cutoff_time)

        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        if resource_type:
            query = query.filter(AuditLog.resource_type == resource_type)

        return query.count()
