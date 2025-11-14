"""
Delegation model for CredentialMate.

Allows providers to delegate access to their credentials to assistants,
office managers, or other staff members.

HIPAA Compliance:
- All delegation operations are audit-logged
- Delegates can only access data for providers who granted permission
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.core.database import Base


class Delegation(Base):
    """
    Delegation model for provider-to-delegate relationships.

    A delegation allows a provider to grant specific permissions to another
    user (delegate) to manage their credentials on their behalf.
    """

    __tablename__ = "delegations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    delegate_email = Column(String(255), nullable=False, index=True)
    delegate_name = Column(String(255), nullable=False)
    permissions = Column(JSON, nullable=False)  # Array of permission strings
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    provider = relationship("User", backref="delegations")

    # Constraints
    __table_args__ = (
        UniqueConstraint(
            "provider_id",
            "delegate_email",
            name="unique_provider_delegate"
        ),
    )

    def __repr__(self):
        return f"<Delegation(id={self.id}, provider={self.provider_id}, delegate={self.delegate_email})>"


# Available permissions (for validation)
DELEGATION_PERMISSIONS = [
    "view_licenses",
    "manage_licenses",
    "view_cme",
    "manage_cme",
    "view_compliance",
    "export_reports",
]
