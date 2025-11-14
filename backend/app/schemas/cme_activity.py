"""
Pydantic schemas for CME Activity API endpoints.

Schemas:
- CMEActivityBase: Base CME activity fields
- CMEActivityCreate: CME activity creation request
- CMEActivityUpdate: CME activity update request
- CMEActivityResponse: CME activity response

Author: Claude Code
Module: cme
"""

from pydantic import BaseModel, Field, field_validator, field_serializer, ConfigDict
from datetime import date, datetime
from typing import Optional, Union
from uuid import UUID


# Valid US state codes
VALID_STATE_CODES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY"
]


class CMEActivityBase(BaseModel):
    """Base CME activity schema with common fields."""

    title: str = Field(..., min_length=1, max_length=255, description="Activity title")
    provider: str = Field(..., min_length=1, max_length=255, description="CME provider name")
    activity_type: str = Field(..., min_length=1, max_length=50, description="Type (Course, Conference, Self-Study, etc.)")
    category: str = Field(..., min_length=1, max_length=100, description="Category (Clinical, Ethics, Pain Management, etc.)")
    credits: float = Field(..., gt=0, description="Number of CME credits earned")
    completion_date: date = Field(..., description="Date activity was completed")
    state: Optional[str] = Field(None, min_length=2, max_length=2, description="State this activity applies to (if state-specific)")
    certificate_url: Optional[str] = Field(None, max_length=500, description="S3 URL to certificate")
    notes: Optional[str] = Field(None, description="User notes")
    metadata: Optional[dict] = Field(None, description="Extensible metadata")
    state_requirement_topic_ids: Optional[list[str]] = Field(None, description="List of ContentSpecificCME requirement_ids this activity satisfies")

    @field_validator('state')
    @classmethod
    def validate_state(cls, v: Optional[str]) -> Optional[str]:
        """Validate state code is a valid US state."""
        if v is None:
            return v
        if v.upper() not in VALID_STATE_CODES:
            raise ValueError(f"Invalid state code: {v}. Must be a valid US state code.")
        return v.upper()

    @field_validator('credits')
    @classmethod
    def validate_credits_positive(cls, v: float) -> float:
        """Validate credits is positive."""
        if v <= 0:
            raise ValueError("Credits must be greater than 0")
        return v

    class Config:
        from_attributes = True


class CMEActivityCreate(CMEActivityBase):
    """Schema for creating a new CME activity."""
    pass


class CMEActivityUpdate(CMEActivityBase):
    """Schema for updating an existing CME activity."""
    pass


class CMEActivityResponse(BaseModel):
    """Schema for CME activity response."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: Union[str, UUID] = Field(..., description="CME Activity UUID")
    user_id: Union[str, UUID] = Field(..., description="User UUID")
    title: str = Field(..., min_length=1, max_length=255, description="Activity title")
    provider: str = Field(..., min_length=1, max_length=255, description="CME provider name")
    activity_type: str = Field(..., min_length=1, max_length=50, description="Type (Course, Conference, Self-Study, etc.)")
    category: str = Field(..., min_length=1, max_length=100, description="Category (Clinical, Ethics, Pain Management, etc.)")
    credits: float = Field(..., gt=0, description="Number of CME credits earned")
    completion_date: date = Field(..., description="Date activity was completed")
    state: Optional[str] = Field(None, min_length=2, max_length=2, description="State this activity applies to (if state-specific)")
    certificate_url: Optional[str] = Field(None, max_length=500, description="S3 URL to certificate")
    notes: Optional[str] = Field(None, description="User notes")
    metadata: Optional[dict] = Field(None, description="Extensible metadata", validation_alias='cme_metadata')
    state_requirement_topic_ids: Optional[list[str]] = Field(None, description="List of ContentSpecificCME requirement_ids this activity satisfies")
    compliance_last_checked: Optional[datetime] = Field(None, description="Last time compliance was validated")
    compliance_status: Optional[str] = Field(None, description="Cached compliance status")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    @field_serializer('id', 'user_id')
    def serialize_uuid(self, value: Union[str, UUID], _info) -> str:
        """Convert UUID to string."""
        return str(value) if isinstance(value, UUID) else value
