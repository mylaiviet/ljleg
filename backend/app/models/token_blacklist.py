"""
Token Blacklist model for session management and token revocation.

Per HIPAA 45 CFR 164.308(a)(5)(ii)(D): Implement procedures for terminating
an electronic session after a predetermined time of inactivity (15 minutes).

This model tracks revoked JWT tokens to implement:
- Explicit logout (token revocation)
- Session timeout enforcement
- Emergency token revocation (security incidents)

Author: Agent 3 (Audit & Security)
Module: models
Compliance: HIPAA 45 CFR 164.308(a)(5)(ii)(D) Automatic Logoff
Task: C2 - Token Revocation & Session Timeout (18h) - HIPAA-005
"""

from sqlalchemy import Column, String, DateTime, Index, func
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.core.database import Base


class TokenBlacklist(Base):
    """
    Token blacklist for JWT revocation.

    When a user logs out or a token needs to be revoked (security incident,
    password reset, etc.), the token's JTI (JWT ID) is added to this blacklist.

    All authentication checks verify against this blacklist to ensure
    revoked tokens cannot be used.

    Attributes:
        id: Primary key (UUID)
        token_jti: JWT ID (jti claim from JWT token, unique)
        user_id: ID of user who owned the token
        revoked_at: Timestamp when token was revoked
        expires_at: When the token would have expired naturally
        reason: Reason for revocation (logout, admin_revoke, inactivity, security_incident)

    Note:
        Expired tokens are automatically cleaned up daily to prevent
        unbounded growth of the blacklist table.
    """

    __tablename__ = "token_blacklist"

    # Primary key
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
        comment="Unique identifier for blacklist entry"
    )

    # Token identifier (JTI from JWT)
    token_jti = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="JWT ID (jti claim) - unique identifier for the token"
    )

    # User context
    user_id = Column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
        comment="ID of user who owned the token"
    )

    # Revocation metadata
    revoked_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Timestamp when token was revoked (UTC)"
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        comment="When token would have expired naturally (for cleanup)"
    )

    reason = Column(
        String(100),
        nullable=True,
        comment="Reason for revocation: logout, admin_revoke, inactivity, security_incident, password_reset"
    )

    # Performance indexes
    __table_args__ = (
        # Index for cleanup job (delete expired tokens)
        Index('idx_blacklist_expires', 'expires_at'),

        # Index for user token revocation queries
        Index('idx_blacklist_user', 'user_id'),

        # Comment
        {'comment': 'Blacklist of revoked JWT tokens for session management'}
    )

    def __repr__(self) -> str:
        """
        String representation (safe for logging).

        Note: Does not include token_jti to prevent token leakage in logs.
        """
        return (
            f"<TokenBlacklist(id={self.id}, "
            f"user_id={self.user_id}, "
            f"revoked_at={self.revoked_at}, "
            f"reason={self.reason})>"
        )

    def to_dict(self) -> dict:
        """
        Convert token blacklist entry to dictionary.

        Returns:
            Dictionary representation of blacklist entry

        Note:
            Token JTI is included for admin purposes but should be
            handled carefully to prevent token leakage.
        """
        return {
            "id": str(self.id),
            "token_jti": self.token_jti,
            "user_id": str(self.user_id),
            "revoked_at": self.revoked_at.isoformat() if self.revoked_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "reason": self.reason
        }

    @property
    def is_expired(self) -> bool:
        """
        Check if the token has expired naturally.

        Returns:
            True if token has passed its expiration time, False otherwise
        """
        from datetime import datetime
        return self.expires_at < datetime.utcnow()
