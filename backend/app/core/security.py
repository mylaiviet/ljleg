"""
Security utilities for authentication and authorization.

Handles JWT token creation/validation and password hashing.
Implements HIPAA-compliant security practices.

Author: Claude Code
Module: core
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import logging
import bcrypt
import uuid

from app.core.config import settings
from app.core.database import get_db

logger = logging.getLogger(__name__)

# Password hashing configuration
# Uses bcrypt for secure password hashing (HIPAA compliant)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer token scheme for JWT (optional - supports both cookies and headers)
security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Hashed password
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password to compare against

    Returns:
        True if password matches, False otherwise
    """
    try:
        # Try passlib first (works with most cases)
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        # Fallback to bcrypt directly if passlib fails
        # This handles bcrypt 4.1.1 compatibility issue with passlib
        try:
            return bcrypt.checkpw(
                plain_password.encode('utf-8'),
                hashed_password.encode('utf-8') if isinstance(hashed_password, str) else hashed_password
            )
        except Exception as verify_error:
            logger.warning(f"Password verification failed: {verify_error}")
            return False


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.

    Args:
        data: Payload data to encode in token (typically user ID and email)
        expires_delta: Optional custom expiration time

    Returns:
        Encoded JWT token string
    """
    to_encode = data.copy()

    # Set expiration time
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "access",
        "jti": str(uuid.uuid4())  # JWT ID for token revocation (HIPAA-005)
    })

    # Encode token
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    return encoded_jwt


def create_refresh_token(data: Dict[str, Any]) -> str:
    """
    Create a JWT refresh token with longer expiration.

    Args:
        data: Payload data to encode in token

    Returns:
        Encoded JWT refresh token string
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "refresh",
        "jti": str(uuid.uuid4())  # JWT ID for token revocation (HIPAA-005)
    })

    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    return encoded_jwt


def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode and validate a JWT token.

    Args:
        token: JWT token string

    Returns:
        Decoded token payload

    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload

    except JWTError as e:
        logger.warning(f"JWT decode error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user_id(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db = Depends(get_db)
) -> str:
    """
    Dependency to get current user ID from JWT token.

    Checks token blacklist for revoked tokens (HIPAA-005).
    Supports both httpOnly cookies (HIPAA-008) and Authorization header (backward compatibility).

    Token extraction priority:
    1. httpOnly cookie (access_token) - PREFERRED for XSS protection
    2. Authorization header (Bearer token) - Backward compatibility

    Args:
        request: FastAPI Request object (to access cookies)
        credentials: Optional HTTP Bearer credentials from Authorization header
        db: Database session

    Returns:
        User ID from token payload

    Raises:
        HTTPException: If token is invalid, revoked, or user_id not found

    Usage:
        @app.get("/me")
        def get_me(user_id: str = Depends(get_current_user_id)):
            return {"user_id": user_id}
    """
    # Try to get token from httpOnly cookie first (HIPAA-008: XSS Protection)
    token = request.cookies.get("access_token")

    # Fallback to Authorization header if no cookie (backward compatibility)
    if not token and credentials:
        token = credentials.credentials

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. No token in cookie or Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(token)

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify token type is access token
    token_type = payload.get("type")
    if token_type != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type. Please use an access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if token has been revoked (HIPAA-005: Token Revocation)
    jti = payload.get("jti")
    if jti:
        from app.services.token_blacklist import TokenBlacklistService
        blacklist_service = TokenBlacklistService(db)
        if blacklist_service.is_token_revoked(jti):
            logger.warning(f"Revoked token used by user {user_id}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked. Please login again.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    return user_id


def verify_token_type(token: str, expected_type: str) -> Dict[str, Any]:
    """
    Verify token is of expected type (access or refresh).

    Args:
        token: JWT token string
        expected_type: Expected token type ("access" or "refresh")

    Returns:
        Decoded token payload

    Raises:
        HTTPException: If token type doesn't match expected
    """
    payload = decode_token(token)
    token_type = payload.get("type")

    if token_type != expected_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token type. Expected {expected_type} token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload
