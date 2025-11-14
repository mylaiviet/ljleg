"""
Notification Queue model for CredentialMate.

Tracks notification delivery status, retry attempts, and delivery history.
Used by the queue processor to manage async notification delivery with
exponential backoff, dead letter queue, and bounce/complaint handling.

HIPAA Compliance:
- No PHI stored (uses UUIDs and template IDs)
- Audit trail for all delivery attempts
- Error logging for troubleshooting
- User privacy controls via NotificationSettings
"""

from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, DateTime, Text, Enum as SQLEnum, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from enum import Enum
from datetime import datetime

from app.core.database import Base


class NotificationStatus(str, Enum):
    """Notification delivery status states."""
    QUEUED = "queued"  # Waiting to be processed
    PROCESSING = "processing"  # Currently being sent
    SENT = "sent"  # Successfully sent
    FAILED = "failed"  # Failed delivery
    BOUNCED = "bounced"  # Hard bounce (invalid email)
    COMPLAINED = "complained"  # User marked as spam
    DEFERRED = "deferred"  # Soft bounce (retry scheduled)
    CANCELLED = "cancelled"  # User cancelled or disabled


class NotificationType(str, Enum):
    """Types of notifications sent by the system."""
    LICENSE_EXPIRATION = "license_expiration"
    CME_DEADLINE = "cme_deadline"
    COMPLIANCE_ALERT = "compliance_alert"
    PASSWORD_RESET = "password_reset"
    ACCOUNT_SECURITY = "account_security"
    SYSTEM_ALERT = "system_alert"
    WEEKLY_SUMMARY = "weekly_summary"


class NotificationQueue(Base):
    """
    Notification queue record for tracking async email delivery.

    Each record represents a single notification that needs to be sent.
    The queue processor uses this table to:
    1. Retrieve queued notifications for delivery
    2. Track delivery status and retry attempts
    3. Store error information for troubleshooting
    4. Maintain delivery history for audit logs

    Status Flow:
    - QUEUED → PROCESSING → SENT (success)
    - QUEUED → PROCESSING → FAILED → (retry) → PROCESSING → SENT
    - QUEUED → PROCESSING → FAILED → (max retries) → FAILED (dead letter)
    - PROCESSING → BOUNCED (hard bounce from AWS SES)
    - PROCESSING → COMPLAINED (user marked as spam)
    """

    __tablename__ = "notification_queue"

    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Foreign Keys
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Notification Details
    notification_type = Column(
        SQLEnum(NotificationType),
        nullable=False,
        index=True,
    )
    template_id = Column(
        String(255),
        nullable=False,
        comment="Template identifier (e.g., 'license_expiration/30_days')"
    )
    recipient_email = Column(
        String(255),
        nullable=False,
        index=True,
        comment="Email address to send to (from user profile)"
    )
    subject = Column(
        String(255),
        nullable=False,
        comment="Email subject line"
    )
    context = Column(
        JSONB,
        nullable=False,
        default=dict,
        comment="Template variables for rendering (no PHI)"
    )

    # Delivery Status
    status = Column(
        SQLEnum(NotificationStatus),
        nullable=False,
        default=NotificationStatus.QUEUED,
        index=True,
    )
    message_id = Column(
        String(255),
        nullable=True,
        index=True,
        comment="AWS SES MessageId (set after successful send)"
    )
    retry_count = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of delivery attempts"
    )
    error_message = Column(
        Text,
        nullable=True,
        comment="Last error message (for debugging)"
    )

    # Scheduling
    scheduled_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=func.now(),
        index=True,
        comment="When this notification should be sent"
    )
    sent_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the notification was successfully delivered"
    )
    next_retry_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the next retry should be attempted"
    )

    # Audit Fields
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    user = relationship("User", backref="notification_queue")

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "retry_count >= 0",
            name="check_retry_count_non_negative"
        ),
        CheckConstraint(
            "char_length(recipient_email) > 0",
            name="check_recipient_email_not_empty"
        ),
        Index("ix_notification_queue_status_scheduled_at", "status", "scheduled_at"),
        Index("ix_notification_queue_user_id_status", "user_id", "status"),
        Index("ix_notification_queue_created_at", "created_at"),
    )

    def __repr__(self):
        return f"<NotificationQueue(id={self.id}, user={self.user_id}, type={self.notification_type}, status={self.status})>"

    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "notification_type": self.notification_type.value,
            "template_id": self.template_id,
            "recipient_email": self.recipient_email,
            "subject": self.subject,
            "status": self.status.value,
            "retry_count": self.retry_count,
            "scheduled_at": self.scheduled_at.isoformat() if self.scheduled_at else None,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "error_message": self.error_message,
        }

    @property
    def is_failed(self) -> bool:
        """Check if notification is in a failed state."""
        return self.status in (
            NotificationStatus.FAILED,
            NotificationStatus.BOUNCED,
            NotificationStatus.COMPLAINED,
        )

    @property
    def can_retry(self) -> bool:
        """Check if notification can be retried."""
        return (
            self.status == NotificationStatus.FAILED and
            self.retry_count < 5  # Max 5 retries
        )

    @property
    def is_terminal(self) -> bool:
        """Check if notification is in a terminal state (no further action possible)."""
        return self.status in (
            NotificationStatus.SENT,
            NotificationStatus.BOUNCED,
            NotificationStatus.COMPLAINED,
            NotificationStatus.CANCELLED,
        )


# Default values for queue operations
NOTIFICATION_QUEUE_DEFAULTS = {
    "status": NotificationStatus.QUEUED,
    "retry_count": 0,
}

# Retry configuration
RETRY_CONFIG = {
    "max_retries": 5,
    "initial_delay_seconds": 60,  # Start with 1 minute
    "backoff_factor": 2,  # Double delay each retry
    "max_delay_seconds": 3600,  # Cap at 1 hour
}
