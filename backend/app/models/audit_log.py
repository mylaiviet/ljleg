"""
Audit Log model for HIPAA compliance.

Per HIPAA 45 CFR 164.312(b): Implement hardware, software, and/or procedural
mechanisms that record and examine activity in information systems that contain
or use electronic protected health information.

CRITICAL REQUIREMENTS:
- Log ALL PHI access events (CREATE, READ, UPDATE, DELETE)
- 10-year retention required by HIPAA
- Logs must be immutable (append-only, cannot be modified or deleted)
- Must track who, what, when, where, and how for all PHI access

Author: Agent 3 (Audit & Security)
Module: models
Compliance: HIPAA 45 CFR 164.312(b) Audit Controls
"""

from sqlalchemy import Column, String, DateTime, Boolean, Text, Index, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid

from app.core.database import Base


class AuditLog(Base):
    """
    Comprehensive audit log for HIPAA compliance.

    Tracks all PHI access events with complete context for compliance audits.
    This table is IMMUTABLE - records cannot be updated or deleted after creation.

    Attributes:
        id: Primary key (UUID)
        timestamp: When the action occurred (indexed for performance)

        User context (who did it):
        user_id: ID of user who performed the action
        user_email: Email of user (for audit trail even if user deleted)
        user_role: Role of user (admin, provider, delegate)

        Action details (what happened):
        action_type: Type of action (CREATE, READ, UPDATE, DELETE, LOGIN, LOGOUT)
        resource_type: Type of resource (Document, License, User, CME, Authentication)
        resource_id: ID of the resource accessed (if applicable)

        PHI tracking (CRITICAL FOR HIPAA):
        phi_accessed: Boolean flag indicating PHI was accessed
        phi_fields: List of PHI fields accessed (e.g., ["npi", "ssn", "name", "dob"])

        Request context (how it happened):
        ip_address: IP address of the request
        user_agent: Browser/client user agent
        endpoint: API endpoint accessed (e.g., /api/documents/123)
        http_method: HTTP method (GET, POST, PUT, DELETE)
        request_id: Unique request ID for tracing

        Change tracking (before/after values):
        changes_made: JSON object with before/after values for updates

        Status:
        status: success, failure, or denied
        error_message: Error message if status is failure or denied
    """

    __tablename__ = "audit_logs"

    # Primary key
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
        comment="Unique identifier for audit log entry"
    )

    timestamp = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
        comment="Timestamp when action occurred (UTC)"
    )

    # User context (who did it)
    user_id = Column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
        comment="ID of user who performed the action (null for unauthenticated actions)"
    )

    user_email = Column(
        String(255),
        nullable=True,
        comment="Email of user (preserved even if user deleted)"
    )

    user_role = Column(
        String(50),
        nullable=True,
        comment="Role of user: admin, provider, delegate"
    )

    # Action details (what happened)
    action_type = Column(
        String(50),
        nullable=False,
        index=True,
        comment="Action type: CREATE, READ, UPDATE, DELETE, LOGIN, LOGOUT, etc."
    )

    resource_type = Column(
        String(50),
        nullable=False,
        comment="Resource type: Document, License, User, CME, Authentication, etc."
    )

    resource_id = Column(
        UUID(as_uuid=True),
        nullable=True,
        comment="ID of the resource accessed (if applicable)"
    )

    # PHI tracking (CRITICAL FOR HIPAA)
    phi_accessed = Column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Flag indicating PHI was accessed (HIPAA requirement)"
    )

    phi_fields = Column(
        JSONB,
        nullable=True,
        comment="List of PHI fields accessed: [\"npi\", \"ssn\", \"name\", \"dob\"]"
    )

    # Request context (how it happened)
    ip_address = Column(
        String(45),
        nullable=True,
        comment="IP address of request (IPv4 or IPv6)"
    )

    user_agent = Column(
        Text,
        nullable=True,
        comment="Browser/client user agent string"
    )

    endpoint = Column(
        String(255),
        nullable=True,
        comment="API endpoint accessed: /api/documents/123"
    )

    http_method = Column(
        String(10),
        nullable=True,
        comment="HTTP method: GET, POST, PUT, DELETE, PATCH"
    )

    request_id = Column(
        String(100),
        nullable=True,
        index=True,
        comment="Unique request ID for tracing across services"
    )

    # Change tracking (before/after values)
    changes_made = Column(
        JSONB,
        nullable=True,
        comment="JSON object with before/after values: {\"field\": {\"old\": \"value1\", \"new\": \"value2\"}}"
    )

    # Status
    status = Column(
        String(20),
        default="success",
        comment="Status: success, failure, denied"
    )

    error_message = Column(
        Text,
        nullable=True,
        comment="Error message if status is failure or denied"
    )

    # Performance indexes for common queries
    __table_args__ = (
        # Composite index for PHI access queries (most common)
        Index('idx_audit_timestamp_phi', 'timestamp', 'phi_accessed'),

        # Composite index for user activity queries
        Index('idx_audit_user_action', 'user_id', 'action_type'),

        # Composite index for resource audit trail
        Index('idx_audit_resource', 'resource_type', 'resource_id'),

        # Comment describing immutability requirement
        {'comment': 'IMMUTABLE: Records cannot be modified or deleted after creation (enforced by database trigger)'}
    )

    def __repr__(self) -> str:
        """
        String representation (safe for logging).

        IMPORTANT: This is safe to log because it doesn't contain PHI.
        The actual PHI data is in phi_fields, which is NOT included here.
        """
        return (
            f"<AuditLog(id={self.id}, "
            f"timestamp={self.timestamp}, "
            f"action={self.action_type}, "
            f"resource={self.resource_type}, "
            f"phi={self.phi_accessed}, "
            f"status={self.status})>"
        )

    def to_dict(self, include_phi: bool = False) -> dict:
        """
        Convert audit log to dictionary.

        Args:
            include_phi: Whether to include PHI fields in output (default: False)

        Returns:
            Dictionary representation of audit log

        Note:
            By default, PHI fields are NOT included to prevent accidental logging.
            Only include PHI when explicitly needed for compliance reporting.
        """
        data = {
            "id": str(self.id),
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "user_id": str(self.user_id) if self.user_id else None,
            "user_email": self.user_email,
            "user_role": self.user_role,
            "action_type": self.action_type,
            "resource_type": self.resource_type,
            "resource_id": str(self.resource_id) if self.resource_id else None,
            "phi_accessed": self.phi_accessed,
            "ip_address": self.ip_address,
            "endpoint": self.endpoint,
            "http_method": self.http_method,
            "request_id": self.request_id,
            "status": self.status,
        }

        if include_phi:
            data["phi_fields"] = self.phi_fields
            data["changes_made"] = self.changes_made
            data["user_agent"] = self.user_agent
            data["error_message"] = self.error_message

        return data
