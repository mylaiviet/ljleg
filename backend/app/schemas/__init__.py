"""
Pydantic schemas for request/response validation.

Schemas to be created in Week 1:
- User schemas: UserCreate, UserLogin, UserResponse
- License schemas: LicenseCreate, LicenseUpdate, LicenseResponse
- CMEActivity schemas: CMEActivityCreate, CMEActivityUpdate, CMEActivityResponse
- Auth schemas: Token, TokenRefresh

Author: Claude Code
Module: schemas
"""

# Week 1 MVP Schemas
from app.schemas.user import (
    UserRegister,
    UserLogin,
    TokenResponse,
    RefreshTokenRequest,
    UserResponse,
    UserDetailResponse,
    ErrorResponse
)
from app.schemas.license import LicenseCreate, LicenseUpdate, LicenseResponse
from app.schemas.cme_activity import CMEActivityCreate, CMEActivityUpdate, CMEActivityResponse
from app.schemas.admin import (
    ProviderSummary,
    ProviderListResponse,
    ProviderComplianceStatus,
    ComplianceOverviewResponse,
)

__all__ = [
    "UserRegister",
    "UserLogin",
    "TokenResponse",
    "RefreshTokenRequest",
    "UserResponse",
    "UserDetailResponse",
    "ErrorResponse",
    "LicenseCreate",
    "LicenseUpdate",
    "LicenseResponse",
    "CMEActivityCreate",
    "CMEActivityUpdate",
    "CMEActivityResponse",
    "ProviderSummary",
    "ProviderListResponse",
    "ProviderComplianceStatus",
    "ComplianceOverviewResponse",
]
