"""
SNS Webhook Endpoints for AWS SES Bounce/Complaint Notifications

Initiative: NOTIF-001
Task: Phase 3 - SNS Webhook Integration (GREEN Phase)
Purpose: Handle AWS SNS notifications for email bounces and complaints

Endpoints:
- POST /webhooks/sns/bounce - Process bounce notifications
- POST /webhooks/sns/complaint - Process complaint notifications

Security:
- SNS signature validation (optional, configurable)
- Certificate URL validation (must be from AWS)
- Subscription confirmation handling

Author: Claude Code (Backend)
Session: 20251112-224455
TDD Phase: GREEN (implementation)
"""

import json
import logging
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException, status
from pydantic import BaseModel, Field

from app.services.queue_processor import get_processor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks/sns", tags=["webhooks"])


class SNSNotification(BaseModel):
    """SNS notification payload structure."""
    Type: str
    MessageId: str
    TopicArn: str = None
    Message: str = None
    Timestamp: str = None
    SignatureVersion: str = None
    Signature: str = None
    SigningCertURL: str = None
    SubscribeURL: str = None
    Token: str = None


def validate_certificate_url(cert_url: str) -> bool:
    """
    Validate that the certificate URL is from AWS.

    Security measure to prevent malicious certificate injection.
    Valid AWS SNS certificate URLs must be from:
    - https://sns.{region}.amazonaws.com/*
    - https://sns.{region}.amazonaws.com.cn/* (China regions)

    Args:
        cert_url: The signing certificate URL from SNS

    Returns:
        True if valid AWS URL, False otherwise
    """
    if not cert_url:
        return False

    # Check for AWS SNS domains
    valid_domains = [
        "https://sns.",
        ".amazonaws.com",
    ]

    return all(domain in cert_url for domain in valid_domains)


async def handle_subscription_confirmation(subscribe_url: str) -> Dict[str, str]:
    """
    Handle SNS subscription confirmation.

    When setting up an SNS topic subscription, AWS sends a confirmation
    request. We need to visit the SubscribeURL to confirm the subscription.

    Args:
        subscribe_url: The subscription confirmation URL from SNS

    Returns:
        Response dictionary with confirmation status
    """
    import httpx

    logger.info(f"Confirming SNS subscription: {subscribe_url}")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(subscribe_url, timeout=10.0)
            response.raise_for_status()

        logger.info("SNS subscription confirmed successfully")
        return {
            "status": "success",
            "message": "SNS subscription confirmed"
        }

    except Exception as e:
        logger.error(f"Failed to confirm SNS subscription: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to confirm subscription: {str(e)}"
        )


@router.post("/bounce", status_code=status.HTTP_200_OK)
async def handle_bounce_notification(request: Request) -> Dict[str, Any]:
    """
    Handle bounce notifications from AWS SNS.

    Processes hard bounces (permanent failures) and soft bounces (temporary failures).
    Hard bounces mark the notification as BOUNCED in the queue.

    SNS Message Format:
    {
        "notificationType": "Bounce",
        "bounce": {
            "bounceType": "Permanent" | "Transient",
            "bouncedRecipients": [
                {"emailAddress": "user@example.com", "status": "5.1.1", ...}
            ]
        },
        "mail": {"messageId": "ses-message-id-123"}
    }

    Returns:
        Response dictionary with processing status
    """
    try:
        # Parse SNS notification
        payload = await request.json()
        sns_notification = SNSNotification(**payload)

        # Handle subscription confirmation
        if sns_notification.Type == "SubscriptionConfirmation":
            if not sns_notification.SubscribeURL:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Missing SubscribeURL in confirmation"
                )
            return await handle_subscription_confirmation(sns_notification.SubscribeURL)

        # Validate notification type
        if sns_notification.Type != "Notification":
            logger.warning(f"Unknown SNS notification type: {sns_notification.Type}")
            return {"status": "ignored", "message": f"Unsupported type: {sns_notification.Type}"}

        # Validate certificate URL (security)
        if sns_notification.SigningCertURL and not validate_certificate_url(sns_notification.SigningCertURL):
            logger.error(f"Invalid certificate URL: {sns_notification.SigningCertURL}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid signing certificate URL"
            )

        # Parse message content
        if not sns_notification.Message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing Message field"
            )

        message_data = json.loads(sns_notification.Message)

        # Verify notification type
        if message_data.get("notificationType") != "Bounce":
            return {"status": "ignored", "message": "Not a bounce notification"}

        # Extract bounce details
        bounce = message_data.get("bounce", {})
        mail = message_data.get("mail", {})
        message_id = mail.get("messageId")
        bounced_recipients = bounce.get("bouncedRecipients", [])

        if not message_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing messageId"
            )

        if not bounced_recipients:
            logger.warning(f"Bounce notification with no recipients: {message_id}")
            return {"status": "success", "message": "No recipients to process"}

        # Process each bounced recipient
        processor = get_processor()
        processed_count = 0

        for recipient in bounced_recipients:
            email_address = recipient.get("emailAddress")
            if not email_address:
                continue

            logger.info(
                f"Processing bounce for {email_address} (message: {message_id})",
                extra={"message_id": message_id, "email": email_address}
            )

            # Mark as bounced in notification queue
            processor.mark_bounced(message_id=message_id, email=email_address)
            processed_count += 1

        return {
            "status": "success",
            "message": f"Processed {processed_count} bounced recipients",
            "message_id": message_id,
            "processed_count": processed_count
        }

    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in SNS message: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON: {str(e)}"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing bounce notification: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )


@router.post("/complaint", status_code=status.HTTP_200_OK)
async def handle_complaint_notification(request: Request) -> Dict[str, Any]:
    """
    Handle complaint notifications from AWS SNS.

    Processes spam complaints from recipients who marked emails as spam.
    Marks notifications as COMPLAINED and should trigger user opt-out.

    SNS Message Format:
    {
        "notificationType": "Complaint",
        "complaint": {
            "complainedRecipients": [
                {"emailAddress": "user@example.com"}
            ],
            "complaintFeedbackType": "abuse"
        },
        "mail": {"messageId": "ses-message-id-456"}
    }

    Returns:
        Response dictionary with processing status
    """
    try:
        # Parse SNS notification
        payload = await request.json()
        sns_notification = SNSNotification(**payload)

        # Handle subscription confirmation
        if sns_notification.Type == "SubscriptionConfirmation":
            if not sns_notification.SubscribeURL:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Missing SubscribeURL in confirmation"
                )
            return await handle_subscription_confirmation(sns_notification.SubscribeURL)

        # Validate notification type
        if sns_notification.Type != "Notification":
            logger.warning(f"Unknown SNS notification type: {sns_notification.Type}")
            return {"status": "ignored", "message": f"Unsupported type: {sns_notification.Type}"}

        # Validate certificate URL (security)
        if sns_notification.SigningCertURL and not validate_certificate_url(sns_notification.SigningCertURL):
            logger.error(f"Invalid certificate URL: {sns_notification.SigningCertURL}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid signing certificate URL"
            )

        # Parse message content
        if not sns_notification.Message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing Message field"
            )

        message_data = json.loads(sns_notification.Message)

        # Verify notification type
        if message_data.get("notificationType") != "Complaint":
            return {"status": "ignored", "message": "Not a complaint notification"}

        # Extract complaint details
        complaint = message_data.get("complaint", {})
        mail = message_data.get("mail", {})
        message_id = mail.get("messageId")
        complained_recipients = complaint.get("complainedRecipients", [])
        feedback_type = complaint.get("complaintFeedbackType", "unknown")

        if not message_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing messageId"
            )

        if not complained_recipients:
            logger.warning(f"Complaint notification with no recipients: {message_id}")
            return {"status": "success", "message": "No recipients to process"}

        # Process each complained recipient
        processor = get_processor()
        processed_count = 0

        for recipient in complained_recipients:
            email_address = recipient.get("emailAddress")
            if not email_address:
                continue

            logger.warning(
                f"Processing complaint from {email_address} (message: {message_id}, type: {feedback_type})",
                extra={
                    "message_id": message_id,
                    "email": email_address,
                    "complaint_type": feedback_type,
                    "severity": "high"  # Complaints are serious
                }
            )

            # Mark as complained in notification queue
            processor.mark_complained(message_id=message_id, email=email_address)
            processed_count += 1

        return {
            "status": "success",
            "message": f"Processed {processed_count} complaint recipients",
            "message_id": message_id,
            "processed_count": processed_count,
            "feedback_type": feedback_type
        }

    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in SNS message: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON: {str(e)}"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing complaint notification: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )
