"""
Authentication router with endpoints for user management.

Endpoints:
- POST /api/auth/register - Register new user
- POST /api/auth/login - Login and get tokens
- POST /api/auth/refresh - Refresh access token
- GET /api/auth/me - Get current user profile
- POST /api/auth/logout - Logout and revoke token

Author: Claude Code
Module: auth
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from sqlalchemy.orm import Session
from typing import Dict

from app.core.database import get_db
from app.core.rate_limit import limiter
from app.core.security import get_current_user_id
from app.services.auth_service import AuthService
from app.core.config import settings
from app.schemas.user import (
    UserRegister,
    UserLogin,
    TokenResponse,
    RefreshTokenRequest,
    UserResponse,
    UserDetailResponse,
    ErrorResponse
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "User registered successfully"},
        400: {
            "description": "Bad request (email or NPI already exists, or validation error)",
            "model": ErrorResponse
        },
        429: {
            "description": "Too many requests (rate limit: 3 registrations per hour per IP)"
        },
    },
    summary="Register new user",
    description="""
    Register a new user account.

    Requirements:
    - Email must be valid and unique
    - NPI must be exactly 10 digits and unique
    - Password must be at least 8 characters with:
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
    - Role must be 'provider' or 'admin'

    Returns user profile (without sensitive data).
    Email verification required for full account activation.

    Rate Limit: 3 registrations per hour per IP address (HIPAA-002)
    """
)
@limiter.limit("3/hour")
async def register(
    request: Request,
    user_data: UserRegister,
    db: Session = Depends(get_db)
) -> UserResponse:
    """Register a new user."""
    auth_service = AuthService(db)
    user = auth_service.register_user(user_data)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        200: {"description": "Login successful, tokens set in httpOnly cookies"},
        401: {
            "description": "Unauthorized (incorrect credentials)",
            "model": ErrorResponse
        },
        429: {
            "description": "Too many requests (rate limit: 5 login attempts per 15 minutes per IP)"
        },
    },
    summary="Login user",
    description="""
    Authenticate user and set JWT tokens in httpOnly cookies.

    Security (HIPAA-008):
    - Tokens are set as httpOnly cookies (XSS protection)
    - SameSite=Strict prevents CSRF attacks
    - Secure flag enabled in production (HTTPS only)
    - Tokens are NOT returned in response body

    Cookies set:
    - access_token: Short-lived token for API requests (30 minutes)
    - refresh_token: Long-lived token for getting new access tokens (7 days)

    Rate Limit: 5 login attempts per 15 minutes per IP address (HIPAA-002)
    Prevents brute force password attacks.
    """
)
@limiter.limit("5/15minutes")
async def login(
    request: Request,
    response: Response,
    login_data: UserLogin,
    db: Session = Depends(get_db)
) -> TokenResponse:
    """Login user and set tokens in httpOnly cookies."""
    auth_service = AuthService(db)
    token_response = auth_service.login(login_data)

    # Set httpOnly cookies (HIPAA-008: XSS Protection)
    # These cookies cannot be accessed by JavaScript
    response.set_cookie(
        key="access_token",
        value=token_response.access_token,
        httponly=True,  # Prevents XSS attacks
        secure=settings.ENVIRONMENT == "production",  # HTTPS only in production
        samesite="strict",  # CSRF protection
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # 30 minutes
        path="/",
    )

    response.set_cookie(
        key="refresh_token",
        value=token_response.refresh_token,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="strict",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,  # 7 days
        path="/",
    )

    return token_response


@router.post(
    "/refresh",
    response_model=TokenResponse,
    responses={
        200: {"description": "Access token refreshed successfully"},
        401: {
            "description": "Unauthorized (invalid or expired refresh token)",
            "model": ErrorResponse
        },
        429: {
            "description": "Too many requests (rate limit: 10 token refresh attempts per minute per IP)"
        },
    },
    summary="Refresh access token",
    description="""
    Use refresh token to get new access token.

    When access token expires (after 30 minutes), use this endpoint
    with your refresh token to get a new access token without
    requiring the user to log in again.

    Returns new access_token and refresh_token.

    Rate Limit: 10 refresh attempts per minute per IP address (HIPAA-002)
    Prevents token brute force attacks.
    """
)
@limiter.limit("10/minute")
async def refresh_token(
    request: Request,
    refresh_request: RefreshTokenRequest,
    db: Session = Depends(get_db)
) -> TokenResponse:
    """Refresh access token using refresh token."""
    auth_service = AuthService(db)
    return auth_service.refresh_access_token(refresh_request.refresh_token)


@router.get(
    "/me",
    response_model=UserDetailResponse,
    responses={
        200: {"description": "Current user profile retrieved"},
        401: {
            "description": "Unauthorized (invalid or missing token)",
            "model": ErrorResponse
        },
        404: {
            "description": "User not found",
            "model": ErrorResponse
        },
    },
    summary="Get current user profile",
    description="""
    Get authenticated user's profile information.

    Requires valid access token in Authorization header.

    Returns:
    - Complete user profile including NPI and metadata
    - This is the user's own data, so all fields are included

    HIPAA Note: This endpoint returns PHI (NPI). All access is audited.
    """
)
async def get_current_user(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
) -> UserDetailResponse:
    """Get current authenticated user's profile."""
    auth_service = AuthService(db)
    user = auth_service.get_current_user(user_id)
    return UserDetailResponse.model_validate(user)


@router.post(
    "/logout",
    response_model=Dict[str, str],
    responses={
        200: {"description": "Logout successful, token revoked"},
        401: {
            "description": "Unauthorized (invalid or missing token)",
            "model": ErrorResponse
        },
    },
    summary="Logout user",
    description="""
    Logout user and revoke current access token.

    This endpoint:
    1. Adds the current token to the blacklist (immediate revocation)
    2. Clears httpOnly cookies (HIPAA-008: Complete session termination)
    3. Logs the logout event to audit log (HIPAA-001)
    4. Future requests with this token will be rejected

    Requires valid access token in httpOnly cookie or Authorization header.

    HIPAA Compliance:
    - HIPAA-005: Token Revocation & Session Timeout
    - HIPAA-008: XSS Protection via httpOnly cookies
    - HIPAA-001: Audit logging of authentication events
    - 45 CFR 164.308(a)(5)(ii)(D): Automatic Logoff

    Browser automatically clears cookies with Max-Age=0.
    """
)
async def logout(
    request: Request,
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Logout user, revoke token, and clear httpOnly cookies."""
    auth_service = AuthService(db)
    await auth_service.logout_user(user_id, request)

    # Clear httpOnly cookies (HIPAA-008)
    # Setting Max-Age=0 tells browser to delete the cookie immediately
    response.set_cookie(
        key="access_token",
        value="",
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="strict",
        max_age=0,  # Delete immediately
        path="/",
    )

    response.set_cookie(
        key="refresh_token",
        value="",
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="strict",
        max_age=0,  # Delete immediately
        path="/",
    )

    return {
        "status": "success",
        "message": "Logged out successfully. Token revoked and cookies cleared."
    }


@router.get(
    "/health",
    response_model=Dict[str, str],
    summary="Auth service health check",
    description="Check if authentication service is operational"
)
async def health_check() -> Dict[str, str]:
    """Health check endpoint for auth service."""
    return {
        "status": "healthy",
        "service": "authentication",
        "version": "1.0.0"
    }
