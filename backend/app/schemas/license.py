"""
Pydantic schemas for License API endpoints.

Schemas:
- LicenseBase: Base license fields
- LicenseCreate: License creation request
- LicenseUpdate: License update request
- LicenseResponse: License response

Author: Claude Code
Module: licenses
"""

from pydantic import BaseModel, Field, field_validator, field_serializer, ConfigDict, ValidationInfo
from datetime import date, datetime
from typing import Optional, Union
from uuid import UUID
from app.models.license import LicenseStatus


# Valid US state codes
VALID_STATE_CODES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY"
]


class LicenseBase(BaseModel):
    """Base license schema with common fields."""

    state: str = Field(..., min_length=2, max_length=2, description="Two-letter US state code")
    license_number: str = Field(..., min_length=1, max_length=100, description="State-issued license number")
    license_type: str = Field(..., min_length=1, max_length=20, description="License type (MD, DO, NP, PA, etc.)")
    issue_date: date = Field(..., description="Date license was issued")
    expiration_date: date = Field(..., description="Date license expires")
    status: str = Field(..., description="License status (active, expired, inactive, suspended)")
    renewal_cycle_months: int = Field(..., gt=0, le=120, description="Renewal cycle in months")
    metadata: Optional[dict] = Field(None, description="State-specific metadata")

    @field_validator('state')
    @classmethod
    def validate_state(cls, v: str) -> str:
        """Validate state code is a valid US state."""
        if v.upper() not in VALID_STATE_CODES:
            raise ValueError(f"Invalid state code: {v}. Must be a valid US state code.")
        return v.upper()

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate status is a valid license status."""
        valid_statuses = [status.value for status in LicenseStatus]
        if v not in valid_statuses:
            raise ValueError(f"Invalid status: {v}. Must be one of: {', '.join(valid_statuses)}")
        return v

    @field_validator('expiration_date')
    @classmethod
    def validate_expiration_date(cls, v: date, info: ValidationInfo) -> date:
        """Validate expiration date is after issue date."""
        if info.data.get('issue_date') and v <= info.data['issue_date']:
            raise ValueError("Expiration date must be after issue date")
        return v

    class Config:
        from_attributes = True


class LicenseCreate(LicenseBase):
    """Schema for creating a new license."""
    pass


class LicenseUpdate(LicenseBase):
    """Schema for updating an existing license."""
    pass


class LicenseResponse(BaseModel):
    """Schema for license response."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: Union[str, UUID] = Field(..., description="License UUID")
    user_id: Union[str, UUID] = Field(..., description="User UUID")
    state: str = Field(..., min_length=2, max_length=2, description="Two-letter US state code")
    license_number: str = Field(..., min_length=1, max_length=100, description="State-issued license number")
    license_type: str = Field(..., min_length=1, max_length=20, description="License type (MD, DO, NP, PA, etc.)")
    issue_date: date = Field(..., description="Date license was issued")
    expiration_date: date = Field(..., description="Date license expires")
    status: str = Field(..., description="License status (active, expired, inactive, suspended)")
    renewal_cycle_months: int = Field(..., gt=0, le=120, description="Renewal cycle in months")
    metadata: Optional[dict] = Field(None, description="State-specific metadata", validation_alias='license_metadata')
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    @field_serializer('id', 'user_id')
    def serialize_uuid(self, value: Union[str, UUID], _info) -> str:
        """Convert UUID to string."""
        return str(value) if isinstance(value, UUID) else value
