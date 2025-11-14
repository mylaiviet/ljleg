"""
Pydantic schemas for Delegation API endpoints.

These schemas define request/response validation and serialization
for delegation management operations.
"""

from pydantic import BaseModel, EmailStr, field_validator
from typing import List
from datetime import datetime
from uuid import UUID

from app.models.delegation import DELEGATION_PERMISSIONS


# Request schemas
class AssignDelegateRequest(BaseModel):
    """Request to assign a delegate to a provider."""

    delegate_email: EmailStr
    delegate_name: str
    permissions: List[str]

    @field_validator("delegate_name")
    @classmethod
    def validate_delegate_name(cls, v: str) -> str:
        """Validate delegate name is not empty."""
        if not v or not v.strip():
            raise ValueError("Delegate name cannot be empty")
        return v.strip()

    @field_validator("permissions")
    @classmethod
    def validate_permissions(cls, v: List[str]) -> List[str]:
        """Validate all permissions are valid."""
        if not v:
            raise ValueError("At least one permission is required")

        invalid_perms = [p for p in v if p not in DELEGATION_PERMISSIONS]
        if invalid_perms:
            raise ValueError(
                f"Invalid permissions: {invalid_perms}. "
                f"Valid permissions: {DELEGATION_PERMISSIONS}"
            )

        # Remove duplicates
        return list(set(v))

    model_config = {
        "json_schema_extra": {
            "example": {
                "delegate_email": "assistant@example.com",
                "delegate_name": "Mary Johnson",
                "permissions": ["view_licenses", "manage_cme", "view_compliance"]
            }
        }
    }


# Response schemas
class DelegationResponse(BaseModel):
    """Response for delegation operations."""

    id: UUID
    provider_id: UUID
    provider_name: str
    provider_npi: str | None
    delegate_email: str
    delegate_name: str
    permissions: List[str]
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "provider_id": "123e4567-e89b-12d3-a456-426614174000",
                "provider_name": "Dr. John Smith",
                "provider_npi": "1234567890",
                "delegate_email": "assistant@example.com",
                "delegate_name": "Mary Johnson",
                "permissions": ["view_licenses", "manage_cme", "view_compliance"],
                "created_at": "2025-11-05T14:30:00Z",
                "updated_at": "2025-11-05T14:30:00Z"
            }
        }
    }


class ListDelegationsResponse(BaseModel):
    """Response for listing delegations."""

    delegations: List[DelegationResponse]
    total: int

    model_config = {
        "json_schema_extra": {
            "example": {
                "delegations": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "provider_id": "123e4567-e89b-12d3-a456-426614174000",
                        "provider_name": "Dr. John Smith",
                        "provider_npi": "1234567890",
                        "delegate_email": "assistant@example.com",
                        "delegate_name": "Mary Johnson",
                        "permissions": ["view_licenses", "manage_cme"],
                        "created_at": "2025-11-05T14:30:00Z",
                        "updated_at": "2025-11-05T14:30:00Z"
                    }
                ],
                "total": 1
            }
        }
    }


class ProviderSummary(BaseModel):
    """Summary of a provider for delegate access."""

    id: UUID
    first_name: str
    last_name: str
    email: str
    npi: str | None
    permissions: List[str]
    delegation_id: UUID
    delegated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "first_name": "John",
                "last_name": "Smith",
                "email": "dr.john.smith@example.com",
                "npi": "1234567890",
                "permissions": ["view_licenses", "manage_cme"],
                "delegation_id": "550e8400-e29b-41d4-a716-446655440000",
                "delegated_at": "2025-11-05T14:30:00Z"
            }
        }
    }


class AssignedProvidersResponse(BaseModel):
    """Response for listing assigned providers."""

    providers: List[ProviderSummary]
    total: int

    model_config = {
        "json_schema_extra": {
            "example": {
                "providers": [
                    {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "first_name": "John",
                        "last_name": "Smith",
                        "email": "dr.john.smith@example.com",
                        "npi": "1234567890",
                        "permissions": ["view_licenses", "manage_cme"],
                        "delegation_id": "550e8400-e29b-41d4-a716-446655440000",
                        "delegated_at": "2025-11-05T14:30:00Z"
                    }
                ],
                "total": 1
            }
        }
    }


class RevokeDelegationResponse(BaseModel):
    """Response for revoking a delegation."""

    message: str
    delegation_id: UUID

    model_config = {
        "json_schema_extra": {
            "example": {
                "message": "Delegation revoked successfully",
                "delegation_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }
    }
