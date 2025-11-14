"""
User model for authentication and profile management.

Per ADR-006: NPI-Centric Database Design
- NPI (National Provider Identifier) is a unique identifier for physicians
- All user data is PHI (Protected Health Information) under HIPAA

Author: Claude Code
Module: auth
"""

from sqlalchemy import Column, String, Boolean, DateTime, Enum as SQLEnum, Index, LargeBinary
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum
from typing import Optional

from app.core.database import Base


class UserRole(str, enum.Enum):
    """User role enumeration."""
    PROVIDER = "provider"  # Physician/provider managing their own credentials
    ADMIN = "admin"  # Admin managing multiple providers
    DELEGATE = "delegate"  # Delegate managing multiple providers (same view as admin)


class User(Base):
    """
    User model for authentication and profile management.

    Represents a physician or admin user in the system.
    All fields are considered PHI and must be handled according to HIPAA requirements.

    Attributes:
        id: Primary key (UUID)
        email: User email for login (unique, indexed)
        hashed_password: Bcrypt hashed password
        npi_encrypted: Encrypted National Provider Identifier (use npi_decrypted property)
        ssn_encrypted: Encrypted Social Security Number (use ssn_decrypted property)
        first_name: User's first name
        last_name: User's last name
        role: User role (provider or admin)
        is_active: Account active status
        is_verified: Email verified status
        created_at: Account creation timestamp
        updated_at: Last update timestamp
        last_login: Last login timestamp
        metadata: Extensible JSONB metadata
    """

    __tablename__ = "users"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Identity fields
    email = Column(String(255), unique=True, nullable=False, index=True, comment="User email for login")
    hashed_password = Column(String(255), nullable=False, comment="Bcrypt hashed password")

    # Encrypted PHI fields (HIPAA-007)
    npi_encrypted = Column(LargeBinary, nullable=True, comment="Encrypted NPI (National Provider Identifier)")
    ssn_encrypted = Column(LargeBinary, nullable=True, comment="Encrypted SSN (Social Security Number)")

    # Profile fields
    first_name = Column(String(100), nullable=False, comment="User's first name")
    last_name = Column(String(100), nullable=False, comment="User's last name")
    role = Column(SQLEnum(UserRole, values_callable=lambda x: [e.value for e in x]), nullable=False, default=UserRole.PROVIDER, comment="User role")

    # Status fields
    is_active = Column(Boolean, default=True, nullable=False, comment="Account active status")
    is_verified = Column(Boolean, default=False, nullable=False, comment="Email verified status")

    # Timestamp fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="Account creation timestamp")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="Last update timestamp")
    last_login = Column(DateTime, nullable=True, comment="Last login timestamp")

    # Extensible metadata
    user_metadata = Column(JSONB, nullable=True, comment="Extensible metadata (HIPAA: audit all access)")

    # Relationships
    licenses = relationship("License", back_populates="user", cascade="all, delete-orphan")
    cme_activities = relationship("CMEActivity", back_populates="user", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index('idx_users_email', 'email'),
        Index('idx_users_created_at', 'created_at'),
    )

    def __repr__(self) -> str:
        """String representation (NEVER log PII/PHI)."""
        return f"<User(id={self.id}, role={self.role})>"

    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}"

    # Encrypted NPI property (HIPAA-007)
    @property
    def npi_decrypted(self) -> Optional[str]:
        """
        Decrypt and return NPI.

        This property provides transparent decryption of the encrypted NPI field.
        Use this instead of accessing npi_encrypted directly.

        Returns:
            Decrypted NPI string (10 digits) or None

        Example:
            npi = user.npi_decrypted
            # Returns: "1234567890"

        Security:
            - Decryption only occurs when explicitly accessed
            - DBAs cannot read plain text NPI from database
            - Audit all access to this property
        """
        if not self.npi_encrypted:
            return None

        from app.services.encryption_service import encryption_service
        return encryption_service.decrypt_npi(self.npi_encrypted)

    @npi_decrypted.setter
    def npi_decrypted(self, value: Optional[str]):
        """
        Encrypt and store NPI.

        Args:
            value: Plain text NPI (10 digits)

        Raises:
            ValueError: If NPI format is invalid

        Example:
            user.npi_decrypted = "1234567890"
            # Automatically encrypted and stored in npi_encrypted
        """
        from app.services.encryption_service import encryption_service
        self.npi_encrypted = encryption_service.encrypt_npi(value)

    # Encrypted SSN property (HIPAA-007)
    @property
    def ssn_decrypted(self) -> Optional[str]:
        """
        Decrypt and return SSN.

        This property provides transparent decryption of the encrypted SSN field.
        Use this instead of accessing ssn_encrypted directly.

        Returns:
            Decrypted SSN string (formatted as "XXX-XX-XXXX") or None

        Example:
            ssn = user.ssn_decrypted
            # Returns: "123-45-6789"

        Security:
            - Decryption only occurs when explicitly accessed
            - DBAs cannot read plain text SSN from database
            - Audit all access to this property
        """
        if not self.ssn_encrypted:
            return None

        from app.services.encryption_service import encryption_service
        return encryption_service.decrypt_ssn(self.ssn_encrypted, format_dashes=True)

    @ssn_decrypted.setter
    def ssn_decrypted(self, value: Optional[str]):
        """
        Encrypt and store SSN.

        Args:
            value: Plain text SSN (with or without dashes)

        Raises:
            ValueError: If SSN format is invalid

        Example:
            user.ssn_decrypted = "123-45-6789"
            # Automatically encrypted and stored in ssn_encrypted
        """
        from app.services.encryption_service import encryption_service
        self.ssn_encrypted = encryption_service.encrypt_ssn(value)

    def to_dict(self, include_sensitive: bool = False) -> dict:
        """
        Convert user to dictionary.

        Args:
            include_sensitive: Whether to include sensitive fields (default: False)

        Returns:
            Dictionary representation of user

        Note:
            Never include hashed_password in output.
            Only include PHI when explicitly needed and with audit logging.
        """
        data = {
            "id": str(self.id),
            "email": self.email,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "role": self.role.value,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
        }

        if include_sensitive:
            data["npi"] = self.npi_decrypted
            data["metadata"] = self.user_metadata

        return data
