"""
Pydantic schemas for Notification Settings API endpoints.

These schemas define request/response validation and serialization
for notification settings operations.
"""

from pydantic import BaseModel, field_validator
from datetime import datetime
from uuid import UUID


# Request schemas
class UpdateNotificationSettingsRequest(BaseModel):
    """Request to update notification settings (partial updates allowed)."""

    email_enabled: bool | None = None
    license_expiration_days: int | None = None
    cme_deadline_days: int | None = None
    compliance_status_changes: bool | None = None
    weekly_summary: bool | None = None

    @field_validator("license_expiration_days")
    @classmethod
    def validate_license_expiration_days(cls, v: int | None) -> int | None:
        """Validate license_expiration_days is in range 0-365."""
        if v is not None and (v < 0 or v > 365):
            raise ValueError("license_expiration_days must be between 0 and 365")
        return v

    @field_validator("cme_deadline_days")
    @classmethod
    def validate_cme_deadline_days(cls, v: int | None) -> int | None:
        """Validate cme_deadline_days is in range 0-365."""
        if v is not None and (v < 0 or v > 365):
            raise ValueError("cme_deadline_days must be between 0 and 365")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "email_enabled": True,
                "license_expiration_days": 45,
                "cme_deadline_days": 90,
                "compliance_status_changes": False,
                "weekly_summary": True
            }
        }
    }


# Response schemas
class NotificationSettingsResponse(BaseModel):
    """Response for notification settings operations."""

    user_id: UUID
    email_enabled: bool
    license_expiration_days: int
    cme_deadline_days: int
    compliance_status_changes: bool
    weekly_summary: bool
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "user_id": "123e4567-e89b-12d3-a456-426614174000",
                "email_enabled": True,
                "license_expiration_days": 30,
                "cme_deadline_days": 60,
                "compliance_status_changes": True,
                "weekly_summary": False,
                "created_at": "2025-11-05T14:30:00Z",
                "updated_at": "2025-11-05T14:30:00Z"
            }
        }
    }
