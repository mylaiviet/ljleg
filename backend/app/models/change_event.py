"""
Change Event Model - Event Sourcing for HIPAA Compliance

Stores immutable change events for all entity modifications.
Enables time-travel queries and audit replay.

Per HIPAA 45 CFR 164.312(b): Maintain an audit trail of all changes.

Session: 20251111-203249
Agent: Claude Backend+Security Agent
"""

from sqlalchemy import Column, String, Integer, DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from app.core.database import Base
from uuid import uuid4


class ChangeEvent(Base):
    """
    Event sourcing table for tracking entity state changes.

    Each row represents a single change event for an entity (aggregate).
    Events are immutable and ordered by event_seq.

    Enables:
    - Time-travel queries (what was entity state at timestamp X?)
    - Audit replay (show all changes to entity)
    - Compliance reporting

    Example events:
    - CREATED: New license created
    - UPDATED: License expiration date changed
    - DELETED: License soft-deleted
    """

    __tablename__ = "change_events"

    # Primary key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Aggregate identification (what entity changed)
    aggregate_type = Column(String, nullable=False, index=True)  # "licenses", "users", etc.
    aggregate_id = Column(PG_UUID(as_uuid=True), nullable=False, index=True)  # UUID of entity

    # Event ordering
    event_seq = Column(Integer, nullable=False)  # Sequential event number for this aggregate

    # Event details
    event_type = Column(String, nullable=False)  # CREATED, UPDATED, DELETED
    event_payload = Column(JSONB, nullable=False)  # Changed data

    # Audit trail
    actor_id = Column(PG_UUID(as_uuid=True), nullable=True)  # Who made the change

    # Timestamp (automatic from DB)
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    def __repr__(self):
        return (
            f"<ChangeEvent(id={self.id}, "
            f"aggregate={self.aggregate_type}/{self.aggregate_id}, "
            f"seq={self.event_seq}, "
            f"type={self.event_type})>"
        )
