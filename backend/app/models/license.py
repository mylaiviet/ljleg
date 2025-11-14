"""
License model for medical license tracking.

Per ADR-006: NPI-Centric Database Design
- License belongs to a User (linked via user_id)
- Supports multi-state licensing
- All license data is PHI (Protected Health Information) under HIPAA

Author: Claude Code
Module: licenses
"""

from sqlalchemy import Column, String, Date, DateTime, Integer, Enum as SQLEnum, ForeignKey, Index, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class LicenseStatus(str, enum.Enum):
    """License status enumeration."""
    ACTIVE = "active"
    EXPIRED = "expired"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class License(Base):
    """
    License model for medical license tracking.

    Represents a medical license in a specific US state.
    Users can have multiple licenses (one per state).
    All fields are considered PHI and must be handled according to HIPAA requirements.

    Attributes:
        id: Primary key (UUID)
        user_id: Foreign key to users.id
        state: Two-letter US state code (e.g., "CA", "TX")
        license_number: State-issued license number
        license_type: License type (MD, DO, NP, PA, etc.)
        issue_date: Date license was issued
        expiration_date: Date license expires
        status: License status (active, expired, inactive, suspended)
        renewal_cycle_months: Renewal cycle in months
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        license_metadata: Extensible JSONB metadata (state-specific requirements)
    """

    __tablename__ = "licenses"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Foreign key to user
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # License identification
    state = Column(String(2), nullable=False, index=True, comment="Two-letter US state code")
    license_number = Column(String(100), nullable=False, comment="State-issued license number")
    license_type = Column(String(20), nullable=False, comment="License type (MD, DO, NP, PA, etc.)")

    # Date fields
    issue_date = Column(Date, nullable=False, comment="Date license was issued")
    expiration_date = Column(Date, nullable=False, index=True, comment="Date license expires")

    # Status
    status = Column(SQLEnum(LicenseStatus, values_callable=lambda x: [e.value for e in x]), nullable=False, default=LicenseStatus.ACTIVE, comment="License status")
    renewal_cycle_months = Column(Integer, nullable=False, comment="Renewal cycle in months")

    # Timestamp fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="Record creation timestamp")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="Last update timestamp")

    # Extensible metadata
    license_metadata = Column(JSONB, nullable=True, comment="State-specific metadata (HIPAA: audit all access)")

    # Relationships
    user = relationship("User", back_populates="licenses")

    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint('user_id', 'state', name='uq_user_state'),
        CheckConstraint('expiration_date > issue_date', name='ck_license_dates'),
        Index('idx_licenses_user_id', 'user_id'),
        Index('idx_licenses_state', 'state'),
        Index('idx_licenses_expiration_date', 'expiration_date'),
    )

    def __repr__(self) -> str:
        """String representation (NEVER log PII/PHI)."""
        return f"<License(id={self.id}, state={self.state}, status={self.status})>"

    def to_dict(self) -> dict:
        """
        Convert license to dictionary.

        Returns:
            Dictionary representation of license

        Note:
            All license data is PHI - audit all access.
        """
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "state": self.state,
            "license_number": self.license_number,
            "license_type": self.license_type,
            "issue_date": self.issue_date.isoformat() if self.issue_date else None,
            "expiration_date": self.expiration_date.isoformat() if self.expiration_date else None,
            "status": self.status.value,
            "renewal_cycle_months": self.renewal_cycle_months,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "metadata": self.license_metadata,
        }
