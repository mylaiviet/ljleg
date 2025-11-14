"""
Password reset token model for secure password reset flow.

HIPAA Compliance:
- Tokens expire after 1 hour (45 CFR 164.308(a)(5)(ii)(D))
- Single-use tokens prevent replay attacks
- All reset attempts logged to audit trail

Author: Claude Code
Module: auth
"""

from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.sql import func
from datetime import datetime, timedelta
import uuid
import secrets

from app.core.database import Base


class PasswordResetToken(Base):
    """
    Password reset tokens for secure password reset flow.

    Tokens are:
    - Single-use (consumed after successful reset)
    - Time-limited (expire after 1 hour)
    - Cryptographically secure (using secrets module)
    - User-specific (cannot be used for other accounts)
    """
    __tablename__ = "password_reset_tokens"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Cryptographically secure random token
    token = Column(String(64), unique=True, nullable=False, index=True)

    # Token lifecycle
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    is_used = Column(Boolean, default=False, nullable=False)

    # Request context for audit trail
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)

    def __init__(self, **kwargs):
        """Initialize password reset token with automatic expiration."""
        super().__init__(**kwargs)

        # Generate cryptographically secure token
        if not self.token:
            self.token = secrets.token_urlsafe(48)

        # Set expiration to 1 hour from now
        if not self.expires_at:
            self.expires_at = datetime.utcnow() + timedelta(hours=1)

    def is_valid(self) -> bool:
        """
        Check if token is valid for use.

        A token is valid if:
        - It has not been used
        - It has not expired
        """
        return (
            not self.is_used and
            self.expires_at > datetime.utcnow()
        )

    def mark_as_used(self) -> None:
        """Mark token as used (single-use tokens)."""
        self.is_used = True
        self.used_at = datetime.utcnow()

    def __repr__(self):
        return f"<PasswordResetToken user_id={self.user_id} valid={self.is_valid()}>"
