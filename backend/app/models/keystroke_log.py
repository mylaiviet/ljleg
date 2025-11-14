"""
Keystroke Log Model - Granular Input Tracking

Stores keystroke-level audit logs for high-security compliance.
Optional feature for environments requiring detailed input tracking.

Per HIPAA 45 CFR 164.312(b): Record and examine information system activity.

Session: 20251111-203249
Agent: Claude Backend+Security Agent
"""

from sqlalchemy import Column, String, DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from app.core.database import Base
from uuid import uuid4


class KeystrokeLog(Base):
    """
    Granular keystroke tracking for sensitive form fields.

    NOTE: This is an OPTIONAL feature for high-security environments.
    Should only be enabled if:
    - Required by regulatory audit
    - Handling extremely sensitive data
    - User explicitly opts in

    Stores:
    - Which user typed what
    - Which field was being edited
    - Keystroke sequence (encrypted)
    - Timestamp of activity
    """

    __tablename__ = "keystroke_logs"

    # Primary key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)

    # User and session identification
    user_id = Column(PG_UUID(as_uuid=True), nullable=False, index=True)
    session_id = Column(String, nullable=False, index=True)  # Browser session ID

    # Field identification
    field_name = Column(String, nullable=False)  # e.g., "license_number", "ssn"

    # Keystroke data (should be encrypted client-side before transmission)
    keystroke_data = Column(JSONB, nullable=False)  # Encrypted keystroke sequence

    # Timestamps
    timestamp = Column(DateTime, nullable=False)  # When keystroke occurred
    created_at = Column(DateTime, nullable=False, server_default=func.now())  # When logged

    def __repr__(self):
        return (
            f"<KeystrokeLog(id={self.id}, "
            f"user_id={self.user_id}, "
            f"field={self.field_name}, "
            f"timestamp={self.timestamp})>"
        )
