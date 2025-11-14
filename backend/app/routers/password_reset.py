"""
Password reset router with endpoints for forgot/reset password flow.

Endpoints:
- POST /api/password-reset/request - Request password reset
- POST /api/password-reset/verify - Verify reset token
- POST /api/password-reset/reset - Reset password with token

HIPAA Compliance:
- Rate limited to prevent abuse (HIPAA-002)
- All attempts logged to audit trail (HIPAA-001)
- Tokens expire after 1 hour
- No user enumeration (same response for valid/invalid emails)

Author: Claude Code
Module: auth
"""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field
from typing import Dict

from app.core.database import get_db
from app.core.rate_limit import limiter
from app.services.password_reset_service import PasswordResetService
from app.schemas.user import ErrorResponse

router = APIRouter(prefix="/api/password-reset", tags=["Password Reset"])


class PasswordResetRequestSchema(BaseModel):
    """Schema for requesting password reset."""
    email: EmailStr = Field(..., description="Email address associated with account")


class PasswordResetVerifySchema(BaseModel):
    """Schema for verifying reset token."""
    token: str = Field(..., min_length=10, description="Password reset token from email")


class PasswordResetSchema(BaseModel):
    """Schema for resetting password."""
    token: str = Field(..., min_length=10, description="Password reset token from email")
    new_password: str = Field(
        ...,
        min_length=8,
        description="New password (min 8 characters, must include uppercase, lowercase, and number)"
    )


@router.post(
    "/request",
    response_model=Dict[str, str],
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Password reset email sent (if account exists)"},
        429: {
            "description": "Too many requests (rate limit: 3 password reset requests per hour per IP)"
        },
    },
    summary="Request password reset",
    description="""
    Request a password reset link via email.

    Security features:
    - Returns same message regardless of whether email exists (prevents user enumeration)
    - Tokens expire after 1 hour
    - Single-use tokens (cannot be reused)
    - Previous tokens invalidated when new request made
    - All attempts logged to audit trail

    Rate Limit: 3 password reset requests per hour per IP address (HIPAA-002)
    Prevents abuse of password reset functionality.

    If the email exists in the system, the user will receive an email with:
    - Reset link valid for 1 hour
    - Instructions to complete password reset
    - Security warnings
    """
)
@limiter.limit("3/hour")
async def request_password_reset(
    request: Request,
    reset_request: PasswordResetRequestSchema,
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Request password reset token."""
    service = PasswordResetService(db)

    return service.request_password_reset(
        email=reset_request.email,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )


@router.post(
    "/verify",
    response_model=Dict[str, str],
    responses={
        200: {"description": "Token is valid"},
        400: {
            "description": "Invalid or expired token",
            "model": ErrorResponse
        },
    },
    summary="Verify password reset token",
    description="""
    Verify that a password reset token is valid.

    This endpoint can be called before showing the password reset form
    to verify the token is still valid.

    Returns 200 if token is valid, 400 if invalid or expired.
    """
)
async def verify_reset_token(
    verify_request: PasswordResetVerifySchema,
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Verify password reset token is valid."""
    service = PasswordResetService(db)

    # This will raise HTTPException if token invalid
    service.verify_reset_token(verify_request.token)

    return {
        "message": "Token is valid",
        "status": "valid"
    }


@router.post(
    "/reset",
    response_model=Dict[str, str],
    responses={
        200: {"description": "Password reset successful"},
        400: {
            "description": "Invalid or expired token, or password validation failed",
            "model": ErrorResponse
        },
        404: {
            "description": "User not found",
            "model": ErrorResponse
        },
    },
    summary="Reset password with token",
    description="""
    Reset password using valid reset token.

    Password requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit

    After successful reset:
    - Token is marked as used (cannot be reused)
    - User must log in with new password
    - All existing sessions remain active (user can use logout to clear them)

    HIPAA Compliance:
    - Password reset logged to audit trail (HIPAA-001)
    - Strong password requirements enforced (HIPAA-015)
    """
)
async def reset_password(
    request: Request,
    reset_data: PasswordResetSchema,
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Reset password with valid token."""
    service = PasswordResetService(db)

    return service.reset_password(
        token=reset_data.token,
        new_password=reset_data.new_password,
        ip_address=request.client.host if request.client else None
    )
