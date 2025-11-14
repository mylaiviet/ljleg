"""
CME Activity model for continuing medical education tracking.

Per ADR-006: NPI-Centric Database Design
- CME Activity belongs to a User (linked via user_id)
- Tracks CME credits earned for license renewal requirements
- All CME activity data is PHI (Protected Health Information) under HIPAA

Author: Claude Code
Module: cme
"""

from sqlalchemy import Column, String, Date, DateTime, Float, Text, ForeignKey, Index, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base


class CMEActivity(Base):
    """
    CME Activity model for continuing medical education tracking.

    Represents a CME activity completed by a physician.
    Used for tracking CME credits earned toward license renewal requirements.
    All fields are considered PHI and must be handled according to HIPAA requirements.

    Attributes:
        id: Primary key (UUID)
        user_id: Foreign key to users.id
        title: Activity title
        provider: CME provider name
        activity_type: Type (Course, Conference, Self-Study, etc.)
        category: Category (Clinical, Ethics, Pain Management, etc.)
        credits: Number of CME credits earned
        completion_date: Date activity was completed
        state: State this activity applies to (if state-specific)
        certificate_url: S3 URL to certificate (future feature)
        notes: User notes
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        metadata: Extensible JSONB metadata
        state_requirement_topic_ids: External state requirement topic IDs (JSONB)
        compliance_last_checked: Last compliance validation timestamp
        compliance_status: Cached compliance status
    """

    __tablename__ = "cme_activities"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Foreign key to user
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Activity details
    title = Column(String(255), nullable=False, comment="Activity title")
    provider = Column(String(255), nullable=False, comment="CME provider name")
    activity_type = Column(String(50), nullable=False, comment="Type (Course, Conference, Self-Study, etc.)")
    category = Column(String(100), nullable=False, comment="Category (Clinical, Ethics, Pain Management, etc.)")

    # Credits and completion
    credits = Column(Float, nullable=False, comment="Number of CME credits earned")
    completion_date = Column(Date, nullable=False, index=True, comment="Date activity was completed")

    # Optional fields
    state = Column(String(2), nullable=True, index=True, comment="State this activity applies to (if state-specific)")
    certificate_url = Column(String(500), nullable=True, comment="S3 URL to certificate (future feature)")
    notes = Column(Text, nullable=True, comment="User notes")

    # Timestamp fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="Record creation timestamp")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="Last update timestamp")

    # Extensible metadata
    cme_metadata = Column(JSONB, nullable=True, comment="Extensible metadata (HIPAA: audit all access)")

    # External state requirement tracking (for integration with external API)
    state_requirement_topic_ids = Column(JSONB, nullable=True, comment="External state requirement topic IDs (references external API)")
    compliance_last_checked = Column(DateTime, nullable=True, comment="Last time compliance was validated against state requirements")
    compliance_status = Column(String(50), nullable=True, comment="Cached compliance status: pending, valid, expired, needs_review")

    # Relationships
    user = relationship("User", back_populates="cme_activities")

    # Constraints and indexes
    __table_args__ = (
        CheckConstraint('credits > 0', name='ck_cme_credits_positive'),
        Index('idx_cme_user_id', 'user_id'),
        Index('idx_cme_completion_date', 'completion_date'),
        Index('idx_cme_category', 'category'),
        Index('idx_cme_user_state', 'user_id', 'state'),
        Index('idx_cme_compliance_status', 'user_id', 'compliance_status'),
    )

    def __repr__(self) -> str:
        """String representation (NEVER log PII/PHI)."""
        return f"<CMEActivity(id={self.id}, category={self.category}, credits={self.credits})>"

    def to_dict(self) -> dict:
        """
        Convert CME activity to dictionary.

        Returns:
            Dictionary representation of CME activity

        Note:
            All CME activity data is PHI - audit all access.
            Activity title may contain PHI (specific course names).
        """
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "title": self.title,
            "provider": self.provider,
            "activity_type": self.activity_type,
            "category": self.category,
            "credits": self.credits,
            "completion_date": self.completion_date.isoformat() if self.completion_date else None,
            "state": self.state,
            "certificate_url": self.certificate_url,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "metadata": self.cme_metadata,
            "state_requirement_topic_ids": self.state_requirement_topic_ids,
            "compliance_last_checked": self.compliance_last_checked.isoformat() if self.compliance_last_checked else None,
            "compliance_status": self.compliance_status,
        }
