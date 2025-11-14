"""
Password reset service for secure password reset flow.

HIPAA Compliance:
- All password reset attempts logged (45 CFR 164.312(b))
- Tokens expire after 1 hour
- Single-use tokens prevent replay attacks
- Rate limiting prevents abuse

Author: Claude Code
Module: auth
"""

from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional
import logging

from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.services.audit_service import AuditService
from app.services.email_service import EmailService
from app.core.security import hash_password
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)


class PasswordResetService:
    """Service for handling password reset requests."""

    def __init__(self, db: Session):
        self.db = db
        self.audit_service = AuditService(db)
        self.email_service = EmailService(db)

    def request_password_reset(
        self,
        email: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> dict:
        """
        Request a password reset token.

        Security considerations:
        - Don't reveal if email exists (prevent user enumeration)
        - Always return success message
        - Log all attempts for security monitoring
        - Rate limiting applied at router level

        Args:
            email: User's email address
            ip_address: Request IP for audit trail
            user_agent: Request user agent for audit trail

        Returns:
            dict with success message (always same message)
        """
        # Always invalidate old tokens for this email (cleanup)
        self._invalidate_old_tokens_by_email(email)

        # Look up user by email
        user = self.db.query(User).filter(User.email == email).first()

        if user:
            # Create password reset token
            reset_token = PasswordResetToken(
                user_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.db.add(reset_token)
            self.db.commit()
            self.db.refresh(reset_token)

            # Send password reset email
            try:
                self._send_reset_email(user, reset_token.token)
                logger.info(f"Password reset email sent to user {user.id}")
            except Exception as e:
                logger.error(f"Failed to send password reset email: {e}")
                # Don't reveal email sending failure to user

            # Log password reset request
            self.audit_service.log_system_event(
                action_type="PASSWORD_RESET_REQUESTED",
                resource_type="User",
                resource_id=user.id,
                details={
                    "email": email,
                    "ip_address": ip_address,
                    "user_agent": user_agent
                },
                user_id=user.id,
                status="success"
            )
        else:
            # User doesn't exist, but don't reveal this (security)
            logger.info(f"Password reset requested for non-existent email: {email}")

        # Always return same message (prevent user enumeration)
        return {
            "message": "If an account exists with this email, you will receive a password reset link shortly."
        }

    def verify_reset_token(self, token: str) -> PasswordResetToken:
        """
        Verify password reset token is valid.

        Args:
            token: The reset token to verify

        Returns:
            PasswordResetToken if valid

        Raises:
            HTTPException if token invalid or expired
        """
        reset_token = self.db.query(PasswordResetToken).filter(
            PasswordResetToken.token == token
        ).first()

        if not reset_token:
            logger.warning(f"Invalid password reset token attempted")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired password reset token"
            )

        if not reset_token.is_valid():
            logger.warning(f"Expired password reset token attempted for user {reset_token.user_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired password reset token"
            )

        return reset_token

    def reset_password(
        self,
        token: str,
        new_password: str,
        ip_address: Optional[str] = None
    ) -> dict:
        """
        Reset user password using valid token.

        Args:
            token: Password reset token
            new_password: New password (will be hashed)
            ip_address: Request IP for audit trail

        Returns:
            dict with success message

        Raises:
            HTTPException if token invalid
        """
        # Verify token is valid
        reset_token = self.verify_reset_token(token)

        # Get user
        user = self.db.query(User).filter(User.id == reset_token.user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Update password
        user.hashed_password = hash_password(new_password)
        user.updated_at = datetime.utcnow()

        # Mark token as used (single-use)
        reset_token.mark_as_used()

        self.db.commit()

        # Log password reset
        self.audit_service.log_system_event(
            action_type="PASSWORD_RESET_COMPLETED",
            resource_type="User",
            resource_id=user.id,
            details={
                "ip_address": ip_address,
                "reset_method": "email_token"
            },
            user_id=user.id,
            status="success"
        )

        # Invalidate all user sessions (force re-login with new password)
        # This will be handled by token blacklist in future enhancement

        logger.info(f"Password reset successful for user {user.id}")

        return {
            "message": "Password reset successful. You can now log in with your new password."
        }

    def _send_reset_email(self, user: User, token: str) -> None:
        """
        Send password reset email to user.

        Args:
            user: User to send email to
            token: Password reset token
        """
        # Build reset URL (frontend URL)
        reset_url = f"http://localhost:3000/reset-password?token={token}"

        # Email subject
        subject = "CredentialMate - Password Reset Request"

        # Email body (HTML)
        html_body = f"""
        <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background-color: #4F46E5; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0; }}
                    .content {{ background-color: #f9f9f9; padding: 30px; border-radius: 0 0 5px 5px; }}
                    .button {{ display: inline-block; background-color: #4F46E5; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
                    .footer {{ text-align: center; margin-top: 20px; font-size: 12px; color: #666; }}
                    .warning {{ background-color: #FEF3C7; border-left: 4px solid #F59E0B; padding: 10px; margin: 15px 0; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>Password Reset Request</h1>
                    </div>
                    <div class="content">
                        <p>Hello,</p>
                        <p>We received a request to reset your password for your CredentialMate account.</p>
                        <p>Click the button below to reset your password:</p>
                        <p style="text-align: center;">
                            <a href="{reset_url}" class="button">Reset Password</a>
                        </p>
                        <p>Or copy and paste this link into your browser:</p>
                        <p style="word-break: break-all; background: #fff; padding: 10px; border-radius: 3px;">{reset_url}</p>

                        <div class="warning">
                            <strong>⚠️ Security Notice:</strong>
                            <ul>
                                <li>This link expires in 1 hour</li>
                                <li>Can only be used once</li>
                                <li>If you didn't request this reset, please ignore this email</li>
                            </ul>
                        </div>

                        <p>If you didn't request a password reset, you can safely ignore this email. Your password will not be changed.</p>
                    </div>
                    <div class="footer">
                        <p>This is an automated message from CredentialMate.</p>
                        <p>HIPAA-Compliant Physician Credentialing & CME Tracking</p>
                    </div>
                </div>
            </body>
        </html>
        """

        # Plain text fallback
        text_body = f"""
        Password Reset Request

        Hello,

        We received a request to reset your password for your CredentialMate account.

        Click the link below to reset your password:
        {reset_url}

        Security Notice:
        - This link expires in 1 hour
        - Can only be used once
        - If you didn't request this reset, please ignore this email

        If you didn't request a password reset, you can safely ignore this email. Your password will not be changed.

        ---
        This is an automated message from CredentialMate.
        HIPAA-Compliant Physician Credentialing & CME Tracking
        """

        # Send email
        self.email_service.send_email(
            to=user.email,
            subject=subject,
            html_body=html_body,
            text_body=text_body
        )

    def _invalidate_old_tokens_by_email(self, email: str) -> None:
        """
        Invalidate all existing password reset tokens for email.

        Args:
            email: Email address
        """
        user = self.db.query(User).filter(User.email == email).first()
        if user:
            old_tokens = self.db.query(PasswordResetToken).filter(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.is_used == False
            ).all()

            for token in old_tokens:
                token.mark_as_used()

            if old_tokens:
                self.db.commit()
                logger.info(f"Invalidated {len(old_tokens)} old password reset tokens for user {user.id}")

    def cleanup_expired_tokens(self) -> int:
        """
        Delete expired password reset tokens (maintenance job).

        Should be run daily via cron/scheduler.

        Returns:
            Number of tokens deleted
        """
        deleted = self.db.query(PasswordResetToken).filter(
            PasswordResetToken.expires_at < datetime.utcnow()
        ).delete()

        self.db.commit()
        logger.info(f"Cleaned up {deleted} expired password reset tokens")
        return deleted
