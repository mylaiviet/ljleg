"""
Email Service for AWS SES Integration

Initiative: NOTIF-001
Task: P1-T3 - Email Service Implementation (GREEN Phase)
Purpose: Send emails via AWS SES with retry logic, bounce/complaint handling, and HIPAA-compliant audit logging

Features:
- Single and bulk email sending
- Retry mechanism with exponential backoff
- Rate limiting (14 messages/second SES default)
- Bounce and complaint handling
- XSS sanitization
- HIPAA-compliant audit logging
- Attachment support (up to 10MB)

Author: Agent 1 (Backend)
Module: services
Compliance: HIPAA 45 CFR 164.312(e)(1) - Transmission Security (TLS 1.2+)
"""

import boto3
from botocore.exceptions import ClientError
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID
import asyncio
import time
import re
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email import encoders
import html
import logging
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services.audit_service import AuditService

logger = logging.getLogger(__name__)


# Constants
class EmailConstants:
    """Email service configuration constants"""

    # Size limits
    MAX_EMAIL_SIZE_MB: int = 10
    MAX_EMAIL_SIZE_BYTES: int = MAX_EMAIL_SIZE_MB * 1024 * 1024

    # Retry configuration
    DEFAULT_RETRY_ATTEMPTS: int = 3
    DEFAULT_RETRY_DELAY_SECONDS: int = 2

    # Rate limiting
    DEFAULT_RATE_LIMIT: int = 14  # AWS SES default
    RATE_LIMIT_WINDOW_SECONDS: float = 1.0

    # Email validation (RFC 5322 simplified)
    EMAIL_REGEX_PATTERN: str = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

    # XSS dangerous patterns
    XSS_PATTERNS: list = [
        r'<script[^>]*>.*?</script>',
        r'javascript:',
        r'on\w+\s*=',  # onclick, onerror, etc.
        r'<iframe[^>]*>.*?</iframe>',
        r'<object[^>]*>.*?</object>',
        r'<embed[^>]*>',
    ]

    # Retryable AWS SES error codes
    RETRYABLE_ERROR_CODES: set = {'Throttling', 'ServiceUnavailable', 'InternalError'}

    # Allowed attachment MIME types (security)
    ALLOWED_MIME_TYPES: set = {
        'application/pdf',
        'application/msword',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/vnd.ms-excel',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'image/jpeg',
        'image/png',
        'image/gif',
        'text/plain',
        'text/csv',
    }


@dataclass
class EmailResult:
    """Result of email send operation"""
    success: bool
    message_id: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    html_sent: bool = False
    text_sent: bool = False
    attachments_count: int = 0
    sanitized_html: Optional[str] = None


@dataclass
class EmailMessage:
    """Email message data structure"""
    to: str
    subject: str
    html_body: str
    text_body: str
    from_email: Optional[str] = None
    reply_to: Optional[str] = None
    attachments: Optional[List[Dict[str, Any]]] = None
    user_id: Optional[int] = None
    template_id: Optional[str] = None


class EmailService:
    """
    Service for sending emails via AWS SES

    This service provides:
    - Email sending with HTML and plain text support
    - Retry mechanism with exponential backoff
    - Rate limiting to prevent SES throttling
    - Bounce and complaint handling
    - XSS sanitization for user-generated content
    - HIPAA-compliant audit logging

    Usage:
        email_service = EmailService()
        result = await email_service.send_email(
            to="user@example.com",
            subject="License Expiration Alert",
            html_body="<p>Your license expires in 30 days</p>",
            text_body="Your license expires in 30 days"
        )
    """

    # Compiled regex patterns for performance (class-level, compiled once)
    _email_regex = re.compile(EmailConstants.EMAIL_REGEX_PATTERN)
    _xss_patterns = [
        re.compile(pattern, flags=re.IGNORECASE | re.DOTALL)
        for pattern in EmailConstants.XSS_PATTERNS
    ]

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize Email Service with AWS SES client

        Args:
            db: SQLAlchemy database session for audit logging (optional)
        """
        if not settings.EMAIL_ENABLED:
            logger.warning("Email service disabled via EMAIL_ENABLED=False")

        # Validate required configuration
        if not settings.AWS_SES_REGION:
            raise ValueError("AWS_SES_REGION environment variable is required")

        if not settings.AWS_SES_FROM_EMAIL:
            raise ValueError("AWS_SES_FROM_EMAIL environment variable is required")

        # Initialize SES client
        self.ses_client = boto3.client(
            'ses',
            region_name=settings.AWS_SES_REGION,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        )

        # Initialize audit service if database session provided
        self.db = db
        self.audit_service = AuditService(db) if db else None

        self.from_email = settings.AWS_SES_FROM_EMAIL
        self.from_name = settings.AWS_SES_FROM_NAME
        self.reply_to = settings.AWS_SES_REPLY_TO
        self.configuration_set = settings.AWS_SES_CONFIGURATION_SET
        self.rate_limit = settings.AWS_SES_RATE_LIMIT
        self.retry_attempts = settings.EMAIL_RETRY_ATTEMPTS
        self.retry_delay = settings.EMAIL_RETRY_DELAY_SECONDS
        self.max_size_bytes = settings.EMAIL_MAX_SIZE_MB * 1024 * 1024

        # Domain verification cache
        self._verified_domains = set()
        self._verification_checked = False

        logger.info(f"Email service initialized (provider: {settings.EMAIL_PROVIDER}, rate_limit: {self.rate_limit}/s)")

    def _validate_email(self, email: str) -> bool:
        """
        Validate email address format using RFC 5322 simplified pattern

        Args:
            email: Email address to validate

        Returns:
            True if valid, False otherwise

        Example:
            >>> service._validate_email("user@example.com")
            True
            >>> service._validate_email("invalid-email")
            False
        """
        if not email or not isinstance(email, str):
            return False
        return bool(self._email_regex.match(email))

    def _sanitize_html(self, html_content: str) -> str:
        """
        Sanitize HTML content to prevent XSS attacks

        Removes dangerous patterns that could be exploited:
        - <script> tags and JavaScript execution
        - javascript: URLs in links
        - Event handlers (onclick, onerror, onload, etc.)
        - <iframe>, <object>, <embed> tags for embedding

        Args:
            html_content: Raw HTML content from user input or templates

        Returns:
            Sanitized HTML content safe for email transmission

        Note:
            Safe HTML tags for email formatting are preserved.
            For complete sanitization, use html.escape(content).

        Example:
            >>> service._sanitize_html("<p>Hello</p><script>alert('xss')</script>")
            "<p>Hello</p>"
        """
        sanitized = html_content

        # Remove XSS patterns using precompiled regex for performance
        for compiled_pattern in self._xss_patterns:
            sanitized = compiled_pattern.sub('', sanitized)

        return sanitized

    def _validate_attachment_mime_type(self, mimetype: str, filename: str) -> None:
        """
        Validate attachment MIME type for security

        Only allows specific, safe MIME types to prevent malicious file uploads.
        Blocks executable files, scripts, and other dangerous file types.

        Args:
            mimetype: MIME type of the attachment
            filename: Name of the file being attached

        Raises:
            ValueError: If MIME type is not in the allowed list

        Example:
            >>> service._validate_attachment_mime_type("application/pdf", "document.pdf")
            # Returns None (success)
            >>> service._validate_attachment_mime_type("application/x-executable", "malware.exe")
            # Raises ValueError
        """
        if mimetype not in EmailConstants.ALLOWED_MIME_TYPES:
            allowed_types_str = ', '.join(sorted(EmailConstants.ALLOWED_MIME_TYPES))
            raise ValueError(
                f"Attachment MIME type '{mimetype}' is not allowed for security reasons. "
                f"File: '{filename}'. "
                f"Allowed types: {allowed_types_str}"
            )

    def _calculate_email_size(
        self,
        subject: str,
        html_body: str,
        text_body: str,
        attachments: Optional[List[Dict[str, Any]]] = None
    ) -> int:
        """
        Calculate total email size in bytes including all content and attachments

        Args:
            subject: Email subject line
            html_body: HTML formatted body
            text_body: Plain text body
            attachments: List of attachment dictionaries with 'content' and 'filename' keys

        Returns:
            Total size in bytes (UTF-8 encoded)

        Note:
            AWS SES has a maximum message size of 10MB including attachments
        """
        size = len(subject.encode('utf-8'))
        size += len(html_body.encode('utf-8'))
        size += len(text_body.encode('utf-8'))

        if attachments:
            for attachment in attachments:
                content = attachment.get('content', b'')
                if isinstance(content, str):
                    content = content.encode('utf-8')
                size += len(content)

        return size

    async def _check_domain_verification(self, email: str) -> bool:
        """
        Check if the sending domain is verified in AWS SES

        Args:
            email: Email address to check

        Returns:
            True if domain is verified, False otherwise
        """
        if self._verification_checked:
            domain = email.split('@')[1]
            return domain in self._verified_domains

        try:
            # Get all verified identities
            response = self.ses_client.get_identity_verification_attributes(
                Identities=[email.split('@')[1]]
            )

            attrs = response.get('VerificationAttributes', {})
            domain = email.split('@')[1]

            if domain in attrs:
                status = attrs[domain].get('VerificationStatus')
                if status == 'Success':
                    self._verified_domains.add(domain)
                    self._verification_checked = True
                    return True

            return False

        except ClientError as e:
            logger.warning(f"Could not check domain verification: {e}")
            # Don't fail on verification check - let SES return the error if domain not verified
            return True

    async def send_email(
        self,
        to: str,
        subject: str,
        html_body: str,
        text_body: str,
        from_email: Optional[str] = None,
        reply_to: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        user_id: Optional[int] = None,
        template_id: Optional[str] = None
    ) -> EmailResult:
        """
        Send a single email via AWS SES

        Args:
            to: Recipient email address
            subject: Email subject
            html_body: HTML email body
            text_body: Plain text email body (fallback)
            from_email: Override default sender email
            reply_to: Override default reply-to email
            attachments: List of dicts with {filename, content, mimetype}
            user_id: User ID for audit logging (optional)
            template_id: Template ID for tracking (optional)

        Returns:
            EmailResult with send status

        Raises:
            ValueError: If email address is invalid or email exceeds size limit
        """
        # Validate recipient email
        if not self._validate_email(to):
            raise ValueError(
                f"Invalid email address format: '{to}'. "
                f"Email must match pattern: user@domain.com"
            )

        # Validate attachments MIME types (security)
        if attachments:
            for attachment in attachments:
                filename = attachment.get('filename', 'unknown')
                mimetype = attachment.get('mimetype', 'application/octet-stream')
                self._validate_attachment_mime_type(mimetype, filename)

        # Sanitize HTML content to prevent XSS
        sanitized_html = self._sanitize_html(html_body)

        # Check email size against AWS SES 10MB limit
        email_size = self._calculate_email_size(subject, sanitized_html, text_body, attachments)
        if email_size > self.max_size_bytes:
            size_mb = email_size / 1024 / 1024
            limit_mb = self.max_size_bytes / 1024 / 1024
            raise ValueError(
                f"Email size ({size_mb:.2f}MB) exceeds AWS SES limit ({limit_mb:.0f}MB). "
                f"Please reduce content or attachment sizes."
            )

        # Use default values if not provided
        sender_email = from_email or self.from_email
        reply_to_email = reply_to or self.reply_to

        # Check domain verification
        await self._check_domain_verification(sender_email)

        # Attempt to send with retry logic
        last_error = None
        for attempt in range(self.retry_attempts):
            try:
                if attachments:
                    # Use send_raw_email for attachments
                    message_id = await self._send_with_attachments(
                        to=to,
                        subject=subject,
                        html_body=sanitized_html,
                        text_body=text_body,
                        from_email=sender_email,
                        reply_to_email=reply_to_email,
                        attachments=attachments
                    )
                else:
                    # Use send_email for simple emails
                    message_id = await self._send_simple_email(
                        to=to,
                        subject=subject,
                        html_body=sanitized_html,
                        text_body=text_body,
                        from_email=sender_email,
                        reply_to_email=reply_to_email
                    )

                # Success! Log to audit
                if self.audit_service and user_id:
                    try:
                        self.audit_service.log_system_event(
                            action_type="EMAIL_SENT",
                            resource_type="Email",
                            user_id=user_id,
                            details={
                                "recipient": to,
                                "template_id": template_id,
                                "message_id": message_id,
                                "subject": subject,
                                "has_attachments": bool(attachments),
                                "attachments_count": len(attachments) if attachments else 0,
                                "retry_count": attempt
                            },
                            status="success"
                        )
                    except Exception as audit_error:
                        # Don't fail email send if audit logging fails
                        logger.error(f"Failed to log email send to audit: {audit_error}")

                return EmailResult(
                    success=True,
                    message_id=message_id,
                    retry_count=attempt,
                    html_sent=True,
                    text_sent=True,
                    attachments_count=len(attachments) if attachments else 0,
                    sanitized_html=sanitized_html
                )

            except ClientError as e:
                error_code = e.response['Error']['Code']
                error_message = e.response['Error'].get('Message', str(e))
                last_error = e

                # Check if error is retryable (transient AWS errors)
                if error_code in EmailConstants.RETRYABLE_ERROR_CODES:
                    # Transient error - retry with exponential backoff
                    if attempt < self.retry_attempts - 1:
                        delay = self.retry_delay * (2 ** attempt)  # Exponential backoff
                        logger.warning(
                            f"Email send attempt {attempt + 1}/{self.retry_attempts} failed: "
                            f"[{error_code}] {error_message}. Retrying in {delay}s..."
                        )
                        await asyncio.sleep(delay)
                        continue

                # Non-retryable error or max retries reached
                logger.error(
                    f"Email send failed after {attempt + 1} attempts. "
                    f"Error: [{error_code}] {error_message}. Recipient: {to}"
                )
                break

        # All retries failed - Log to audit
        error_message = str(last_error) if last_error else "Unknown error"

        if self.audit_service and user_id:
            try:
                self.audit_service.log_system_event(
                    action_type="EMAIL_FAILED",
                    resource_type="Email",
                    user_id=user_id,
                    details={
                        "recipient": to,
                        "template_id": template_id,
                        "subject": subject,
                        "error": error_message,
                        "retry_count": self.retry_attempts
                    },
                    status="failure",
                    error_message=error_message
                )
            except Exception as audit_error:
                # Don't fail email send if audit logging fails
                logger.error(f"Failed to log email failure to audit: {audit_error}")

        return EmailResult(
            success=False,
            error_message=error_message,
            retry_count=self.retry_attempts
        )

    async def _send_simple_email(
        self,
        to: str,
        subject: str,
        html_body: str,
        text_body: str,
        from_email: str,
        reply_to_email: str
    ) -> str:
        """
        Send simple email without attachments using SES send_email API

        Args:
            to: Recipient email
            subject: Email subject
            html_body: HTML body
            text_body: Plain text body
            from_email: Sender email
            reply_to_email: Reply-to email

        Returns:
            Message ID from SES

        Raises:
            ClientError: If SES API call fails
        """
        # Build message
        message = {
            'Subject': {'Data': subject, 'Charset': 'UTF-8'},
            'Body': {
                'Html': {'Data': html_body, 'Charset': 'UTF-8'},
                'Text': {'Data': text_body, 'Charset': 'UTF-8'}
            }
        }

        # Build destination
        destination = {'ToAddresses': [to]}

        # Build kwargs
        kwargs = {
            'Source': f"{self.from_name} <{from_email}>",
            'Destination': destination,
            'Message': message,
            'ReplyToAddresses': [reply_to_email]
        }

        # Add configuration set if configured
        if self.configuration_set:
            kwargs['ConfigurationSetName'] = self.configuration_set

        # Send via SES
        response = self.ses_client.send_email(**kwargs)

        return response['MessageId']

    async def _send_with_attachments(
        self,
        to: str,
        subject: str,
        html_body: str,
        text_body: str,
        from_email: str,
        reply_to_email: str,
        attachments: List[Dict[str, Any]]
    ) -> str:
        """
        Send email with attachments using SES send_raw_email API

        Args:
            to: Recipient email
            subject: Email subject
            html_body: HTML body
            text_body: Plain text body
            from_email: Sender email
            reply_to_email: Reply-to email
            attachments: List of attachment dicts

        Returns:
            Message ID from SES

        Raises:
            ClientError: If SES API call fails
        """
        # Create MIME multipart message
        msg = MIMEMultipart('mixed')
        msg['Subject'] = subject
        msg['From'] = f"{self.from_name} <{from_email}>"
        msg['To'] = to
        msg['Reply-To'] = reply_to_email

        # Create multipart/alternative for HTML and text
        msg_body = MIMEMultipart('alternative')

        # Add text part
        text_part = MIMEText(text_body, 'plain', 'utf-8')
        msg_body.attach(text_part)

        # Add HTML part
        html_part = MIMEText(html_body, 'html', 'utf-8')
        msg_body.attach(html_part)

        msg.attach(msg_body)

        # Add attachments
        for attachment in attachments:
            filename = attachment['filename']
            content = attachment['content']
            mimetype = attachment.get('mimetype', 'application/octet-stream')

            # Convert content to bytes if it's a string
            if isinstance(content, str):
                content = content.encode('utf-8')

            # Create attachment part
            att = MIMEApplication(content, _subtype=mimetype.split('/')[-1])
            att.add_header('Content-Disposition', 'attachment', filename=filename)
            msg.attach(att)

        # Send via SES
        kwargs = {
            'Source': from_email,
            'Destinations': [to],
            'RawMessage': {'Data': msg.as_string()}
        }

        if self.configuration_set:
            kwargs['ConfigurationSetName'] = self.configuration_set

        response = self.ses_client.send_raw_email(**kwargs)

        return response['MessageId']

    async def send_bulk_emails(
        self,
        messages: List[EmailMessage]
    ) -> List[EmailResult]:
        """
        Send multiple emails with rate limiting

        Args:
            messages: List of EmailMessage objects to send

        Returns:
            List of EmailResult objects (one per message)
        """
        results = []
        batch_start_time = time.time()
        messages_in_current_second = 0

        for i, message in enumerate(messages):
            # Check if we need to rate limit
            if messages_in_current_second >= self.rate_limit:
                # Wait until next second
                elapsed = time.time() - batch_start_time
                if elapsed < 1.0:
                    await asyncio.sleep(1.0 - elapsed)

                # Reset counters
                batch_start_time = time.time()
                messages_in_current_second = 0

            # Send email
            result = await self.send_email(
                to=message.to,
                subject=message.subject,
                html_body=message.html_body,
                text_body=message.text_body,
                from_email=message.from_email,
                reply_to=message.reply_to,
                attachments=message.attachments,
                user_id=message.user_id,
                template_id=message.template_id
            )

            results.append(result)
            messages_in_current_second += 1

        return results

    async def handle_bounce(self, bounce_data: Dict[str, Any], user_id: Optional[UUID] = None) -> None:
        """
        Handle email bounce notification from AWS SES

        Args:
            bounce_data: Bounce notification data from SES/SNS
            user_id: User ID for audit logging (optional)
        """
        bounce = bounce_data.get('bounce', {})
        bounce_type = bounce.get('bounceType')
        bounced_recipients = bounce.get('bouncedRecipients', [])
        message_id = bounce_data.get('mail', {}).get('messageId')

        logger.info(
            f"Processing bounce notification: type={bounce_type}, "
            f"message_id={message_id}, recipients={len(bounced_recipients)}"
        )

        # TODO: Update notification_queue status to 'bounced'
        # TODO: Mark email addresses as undeliverable

        # Log each bounce to audit
        for recipient in bounced_recipients:
            email_address = recipient.get('emailAddress')
            bounce_sub_type = recipient.get('diagnosticCode', 'unknown')

            logger.warning(f"Email bounced: {email_address} (type: {bounce_type})")

            # Log bounce event to audit
            if self.audit_service:
                try:
                    self.audit_service.log_system_event(
                        action_type="EMAIL_BOUNCED",
                        resource_type="Email",
                        user_id=user_id,
                        details={
                            "recipient": email_address,
                            "bounce_type": bounce_type,
                            "bounce_sub_type": bounce_sub_type,
                            "message_id": message_id
                        },
                        status="failure",
                        error_message=f"Email bounced: {bounce_type}"
                    )
                except Exception as audit_error:
                    logger.error(f"Failed to log bounce to audit: {audit_error}")

    async def handle_complaint(self, complaint_data: Dict[str, Any], user_id: Optional[UUID] = None) -> None:
        """
        Handle spam complaint notification from AWS SES

        Args:
            complaint_data: Complaint notification data from SES/SNS
            user_id: User ID for audit logging (optional)
        """
        complaint = complaint_data.get('complaint', {})
        complained_recipients = complaint.get('complainedRecipients', [])
        feedback_type = complaint.get('complaintFeedbackType', 'unknown')
        message_id = complaint_data.get('mail', {}).get('messageId')

        logger.warning(
            f"Processing complaint notification: type={feedback_type}, "
            f"message_id={message_id}, recipients={len(complained_recipients)}"
        )

        # TODO: Update notification_queue status to 'complained'
        # TODO: Immediately unsubscribe user from all emails
        # TODO: Alert admin team (high complaint rate can suspend SES account)

        # Log each complaint to audit
        for recipient in complained_recipients:
            email_address = recipient.get('emailAddress')

            logger.error(
                f"Spam complaint received from: {email_address} "
                f"(type: {feedback_type}, message_id: {message_id})"
            )

            # Log complaint event to audit (HIGH SEVERITY)
            if self.audit_service:
                try:
                    self.audit_service.log_system_event(
                        action_type="EMAIL_COMPLAINT",
                        resource_type="Email",
                        user_id=user_id,
                        details={
                            "recipient": email_address,
                            "complaint_type": feedback_type,
                            "message_id": message_id,
                            "severity": "high"  # Complaints can suspend SES account
                        },
                        status="failure",
                        error_message=f"Spam complaint: {feedback_type}"
                    )
                except Exception as audit_error:
                    logger.error(f"Failed to log complaint to audit: {audit_error}")


# Global email service instance (lazy-loaded)
_email_service: Optional[EmailService] = None


def get_email_service() -> EmailService:
    """
    Get singleton instance of EmailService

    Returns:
        EmailService instance
    """
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
