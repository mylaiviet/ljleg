"""
Authentication service with business logic.

Handles user registration, login, and token management.
Implements HIPAA-compliant security practices.

Author: Claude Code
Module: auth
"""

from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging

from app.models.user import User, UserRole
from app.schemas.user import UserRegister, UserLogin, TokenResponse
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_token_type
)
from app.core.config import settings

logger = logging.getLogger(__name__)

# Configure logger based on settings
if settings.AUTH_DEBUG:
    logger.setLevel(logging.DEBUG)
    handler = logging.StreamHandler()
    handler.setLevel(logging.DEBUG)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    if not logger.handlers:
        logger.addHandler(handler)


class AuthService:
    """
    Authentication service for user management and token operations.

    Handles:
    - User registration with validation
    - User login with credential verification
    - Token generation and refresh
    - Password hashing and verification
    """

    def __init__(self, db: Session):
        """
        Initialize auth service.

        Args:
            db: Database session
        """
        self.db = db

    def register_user(self, user_data: UserRegister) -> User:
        """
        Register a new user.

        Args:
            user_data: User registration data

        Returns:
            Created user object

        Raises:
            HTTPException: If email or NPI already exists
        """
        # Check if email already exists
        existing_email = self.db.query(User).filter(User.email == user_data.email).first()
        if existing_email:
            logger.warning(f"Registration attempt with existing email")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )

        # Check if NPI already exists
        # Note: Since NPI is encrypted with non-deterministic encryption, we must decrypt all NPIs to compare
        # For production: Consider adding hash-based index (HMAC) for encrypted field searches
        all_users = self.db.query(User).filter(User.npi_encrypted.isnot(None)).all()
        for existing_user in all_users:
            if existing_user.npi_decrypted == user_data.npi:
                logger.warning(f"Registration attempt with existing NPI")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="NPI already registered"
                )

        # Hash password
        hashed_password = hash_password(user_data.password)

        # Create user
        user = User(
            email=user_data.email,
            hashed_password=hashed_password,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            role=UserRole(user_data.role),
            is_active=True,
            is_verified=False,  # Email verification required
        )

        # Set encrypted NPI using property setter (encrypts automatically)
        user.npi_decrypted = user_data.npi

        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        logger.info(f"User registered successfully: {user.id}")
        return user

    def authenticate_user(self, login_data: UserLogin) -> Optional[User]:
        """
        Authenticate user with email and password.

        Args:
            login_data: Login credentials

        Returns:
            User object if authentication successful, None otherwise
        """
        if settings.AUTH_DEBUG:
            logger.debug(f"Authentication attempt for email: {login_data.email}")

        user = self.db.query(User).filter(User.email == login_data.email).first()

        if not user:
            logger.warning(f"Login attempt with non-existent email")
            if settings.AUTH_DEBUG:
                logger.debug(f"Email not found in database: {login_data.email}")
            return None

        if not verify_password(login_data.password, user.hashed_password):
            logger.warning(f"Login attempt with incorrect password for user {user.id}")
            if settings.AUTH_DEBUG:
                logger.debug(f"Password verification failed for user {user.id}")
            return None

        if not user.is_active:
            logger.warning(f"Login attempt for inactive user {user.id}")
            if settings.AUTH_DEBUG:
                logger.debug(f"User {user.id} is marked as inactive")
            return None

        # Update last login timestamp
        user.last_login = datetime.utcnow()
        self.db.commit()

        logger.info(f"User authenticated successfully: {user.id}")
        if settings.AUTH_DEBUG:
            logger.debug(f"Login successful for {user.email} (ID: {user.id}, Role: {user.role})")
        return user

    def login(self, login_data: UserLogin) -> TokenResponse:
        """
        Login user and generate tokens.

        Args:
            login_data: Login credentials

        Returns:
            Token response with access and refresh tokens

        Raises:
            HTTPException: If authentication fails
        """
        if settings.AUTH_DEBUG:
            logger.debug(f"Login request received for: {login_data.email}")

        user = self.authenticate_user(login_data)

        if not user:
            if settings.AUTH_DEBUG:
                logger.debug(f"Login failed for: {login_data.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Generate tokens
        if settings.AUTH_DEBUG:
            logger.debug(f"Generating tokens for user: {user.id}")

        access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email}
        )

        refresh_token = create_refresh_token(
            data={"sub": str(user.id)}
        )

        if settings.AUTH_DEBUG:
            logger.debug(f"Tokens generated successfully for user: {user.id}")

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

    def refresh_access_token(self, refresh_token: str) -> TokenResponse:
        """
        Refresh access token using refresh token.

        Args:
            refresh_token: JWT refresh token

        Returns:
            New token response

        Raises:
            HTTPException: If refresh token is invalid
        """
        # Verify token is a refresh token
        payload = verify_token_type(refresh_token, "refresh")

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Get user
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )

        # Generate new tokens
        access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email}
        )

        new_refresh_token = create_refresh_token(
            data={"sub": str(user.id)}
        )

        logger.info(f"Access token refreshed for user: {user.id}")

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """
        Get user by ID.

        Args:
            user_id: User ID

        Returns:
            User object if found, None otherwise
        """
        return self.db.query(User).filter(User.id == user_id).first()

    def get_current_user(self, user_id: str) -> User:
        """
        Get current authenticated user.

        Args:
            user_id: User ID from JWT token

        Returns:
            User object

        Raises:
            HTTPException: If user not found or inactive
        """
        user = self.get_user_by_id(user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )

        return user

    async def logout_user(self, user_id: str, request) -> None:
        """
        Logout user and revoke current token.

        This method:
        1. Extracts JWT from request
        2. Adds token to blacklist (immediate revocation)
        3. Logs logout event to audit log

        Args:
            user_id: User ID from JWT token
            request: FastAPI request object

        Raises:
            HTTPException: If user not found or token extraction fails

        HIPAA Compliance:
        - HIPAA-005: Token Revocation & Session Timeout
        - HIPAA-001: Audit logging of authentication events
        """
        from app.services.token_blacklist import TokenBlacklistService
        from app.services.audit_service import AuditService

        # Get user for audit context
        user = self.get_current_user(user_id)

        # Extract token from Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid authorization header"
            )

        token = auth_header.split(" ")[1]

        # Decode token to get jti and expiration
        payload = decode_token(token)
        jti = payload.get("jti")
        exp = payload.get("exp")

        if not jti or not exp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token missing required claims (jti or exp)"
            )

        # Convert exp timestamp to datetime
        expires_at = datetime.fromtimestamp(exp)

        # Add token to blacklist
        blacklist_service = TokenBlacklistService(self.db)
        blacklist_service.revoke_token(
            token_jti=jti,
            user_id=user.id,
            expires_at=expires_at,
            reason="logout"
        )

        # Log logout event to audit log
        audit_service = AuditService(self.db)
        audit_service.log_authentication_event(
            user_id=user.id,
            user_email=user.email,
            user_role=user.role.value,
            action_type="LOGOUT",
            ip_address=request.client.host,
            user_agent=request.headers.get("User-Agent", "Unknown"),
            endpoint="/api/auth/logout",
            http_method="POST",
            request_id=getattr(request.state, "request_id", None),
            status="success"
        )

        logger.info(f"User {user.id} logged out successfully. Token {jti} revoked.")

        # Note: Refresh token should be discarded by client
        # We could track refresh tokens in future enhancement
