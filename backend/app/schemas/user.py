"""
Pydantic schemas for user authentication and profile management.

Defines request/response models for API endpoints.
Includes validation rules per database schema requirements.

Author: Claude Code
Module: auth
"""

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
from datetime import datetime
from uuid import UUID
import re


class UserRole:
    """User role constants."""
    PROVIDER = "provider"
    ADMIN = "admin"


class UserRegister(BaseModel):
    """
    Schema for user registration request.

    Used for POST /api/auth/register
    """
    email: EmailStr = Field(..., description="User email (must be valid email format)")
    password: str = Field(..., min_length=8, max_length=100, description="Password (min 8 characters)")
    npi: str = Field(..., description="National Provider Identifier (10 digits)")
    first_name: str = Field(..., min_length=1, max_length=100, description="User's first name")
    last_name: str = Field(..., min_length=1, max_length=100, description="User's last name")
    role: str = Field(default=UserRole.PROVIDER, description="User role (provider or admin)")

    @field_validator('npi')
    @classmethod
    def validate_npi(cls, v: str) -> str:
        """
        Validate NPI is exactly 10 digits.

        Args:
            v: NPI value

        Returns:
            Validated NPI

        Raises:
            ValueError: If NPI is not 10 digits
        """
        if not re.match(r'^\d{10}$', v):
            raise ValueError('NPI must be exactly 10 digits')
        return v

    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        """
        Validate password strength.

        Requirements:
        - At least 8 characters
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit

        Args:
            v: Password value

        Returns:
            Validated password

        Raises:
            ValueError: If password doesn't meet requirements
        """
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')

        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')

        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')

        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')

        return v

    @field_validator('role')
    @classmethod
    def validate_role(cls, v: str) -> str:
        """
        Validate role is valid.

        Args:
            v: Role value

        Returns:
            Validated role

        Raises:
            ValueError: If role is not 'provider' or 'admin'
        """
        if v not in [UserRole.PROVIDER, UserRole.ADMIN]:
            raise ValueError(f'Role must be {UserRole.PROVIDER} or {UserRole.ADMIN}')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "email": "john.doe@example.com",
                "password": "SecurePass123",
                "npi": "1234567890",
                "first_name": "John",
                "last_name": "Doe",
                "role": "provider"
            }
        }


class UserLogin(BaseModel):
    """
    Schema for user login request.

    Used for POST /api/auth/login
    """
    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., description="User password")

    class Config:
        json_schema_extra = {
            "example": {
                "email": "john.doe@example.com",
                "password": "SecurePass123"
            }
        }


class TokenResponse(BaseModel):
    """
    Schema for token response.

    Returned from login and refresh endpoints.
    """
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type (always 'bearer')")
    expires_in: int = Field(..., description="Access token expiration time in seconds")

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 1800
            }
        }


class RefreshTokenRequest(BaseModel):
    """
    Schema for refresh token request.

    Used for POST /api/auth/refresh
    """
    refresh_token: str = Field(..., description="JWT refresh token")

    class Config:
        json_schema_extra = {
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
            }
        }


class UserResponse(BaseModel):
    """
    Schema for user profile response.

    Returned from GET /api/auth/me and other user endpoints.
    Does NOT include NPI or metadata by default (PHI protection).
    """
    id: UUID = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    first_name: str = Field(..., description="User's first name")
    last_name: str = Field(..., description="User's last name")
    role: str = Field(..., description="User role")
    is_active: bool = Field(..., description="Account active status")
    is_verified: bool = Field(..., description="Email verified status")
    created_at: datetime = Field(..., description="Account creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    last_login: Optional[datetime] = Field(None, description="Last login timestamp")

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "email": "john.doe@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "role": "provider",
                "is_active": True,
                "is_verified": True,
                "created_at": "2025-11-04T12:00:00Z",
                "updated_at": "2025-11-04T12:00:00Z",
                "last_login": "2025-11-04T14:30:00Z"
            }
        }


class UserDetailResponse(UserResponse):
    """
    Schema for detailed user profile response.

    Includes sensitive fields (NPI, metadata).
    Only returned for user's own profile or by admins.
    """
    npi: Optional[str] = Field(None, description="National Provider Identifier (PHI, optional for non-providers)")
    metadata: Optional[dict] = Field(None, description="Extensible metadata", validation_alias="user_metadata")

    class Config:
        from_attributes = True
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "email": "john.doe@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "npi": "1234567890",
                "role": "provider",
                "is_active": True,
                "is_verified": True,
                "created_at": "2025-11-04T12:00:00Z",
                "updated_at": "2025-11-04T12:00:00Z",
                "last_login": "2025-11-04T14:30:00Z",
                "metadata": {"specialty": "Internal Medicine"}
            }
        }


class ErrorResponse(BaseModel):
    """
    Standard error response schema.

    Used for all API error responses.
    """
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Additional error details")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "Invalid input data",
                "detail": "NPI must be exactly 10 digits"
            }
        }

