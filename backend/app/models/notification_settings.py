"""
Notification Settings model for CredentialMate.

Allows users to configure their email notification preferences for
compliance alerts, license expiration warnings, and CME deadline reminders.

HIPAA Compliance:
- Settings do not contain PHI
- Settings control notification frequency only
- Actual notifications are audit-logged separately
"""

from sqlalchemy import Column, Integer, Boolean, ForeignKey, DateTime, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.core.database import Base


class NotificationSettings(Base):
    """
    Notification settings for user email preferences.

    Each user has one notification settings record that controls when
    they receive compliance-related email notifications.
    """

    __tablename__ = "notification_settings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    email_enabled = Column(Boolean, nullable=False, default=True)
    license_expiration_days = Column(Integer, nullable=False, default=30)
    cme_deadline_days = Column(Integer, nullable=False, default=60)
    compliance_status_changes = Column(Boolean, nullable=False, default=True)
    weekly_summary = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    user = relationship("User", backref="notification_settings", uselist=False)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "license_expiration_days >= 0 AND license_expiration_days <= 365",
            name="check_license_expiration_days_range"
        ),
        CheckConstraint(
            "cme_deadline_days >= 0 AND cme_deadline_days <= 365",
            name="check_cme_deadline_days_range"
        ),
    )

    def __repr__(self):
        return f"<NotificationSettings(user={self.user_id}, email_enabled={self.email_enabled})>"


# Default settings for new users
DEFAULT_NOTIFICATION_SETTINGS = {
    "email_enabled": True,
    "license_expiration_days": 30,
    "cme_deadline_days": 60,
    "compliance_status_changes": True,
    "weekly_summary": False,
}
