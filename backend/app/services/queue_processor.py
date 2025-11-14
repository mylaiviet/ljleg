"""
Notification Queue Processor for CredentialMate.

Processes queued notifications with:
- Exponential backoff retry logic
- Dead letter queue for failed messages
- Bounce and complaint handling
- Delivery status tracking
- HIPAA-compliant audit logging

Process Flow:
1. Poll queue for QUEUED notifications
2. Render template with context
3. Send via EmailService
4. Track delivery (sent, bounced, complained, failed)
5. Retry failed notifications with exponential backoff
6. Archive completed notifications

Thread-safe and production-ready.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from sqlalchemy.exc import SQLAlchemyError
from prometheus_client import Counter, Gauge, Histogram

from app.models import NotificationQueue, NotificationStatus, NotificationType
from app.services.email_service import EmailService
from app.services.template_service import TemplateService
from app.core.config import settings
from app.core.database import SessionLocal

try:
    asyncio.get_running_loop()
    IN_ASYNC_CONTEXT = True
except RuntimeError:
    IN_ASYNC_CONTEXT = False

logger = logging.getLogger(__name__)

# Prometheus Metrics for Notification Queue (NOTIF-001 Phase 3)
notifications_queue_depth = Gauge(
    'notifications_queue_depth',
    'Number of notifications in queue by status',
    ['status']
)
notifications_sent_total = Counter(
    'notifications_sent_total',
    'Total number of notifications sent successfully',
    ['notification_type']
)
notifications_failed_total = Counter(
    'notifications_failed_total',
    'Total number of notifications that failed',
    ['notification_type', 'reason']
)
notifications_processing_duration_seconds = Histogram(
    'notifications_processing_duration_seconds',
    'Time spent processing a single notification',
    ['notification_type', 'status']
)

# Retry configuration
RETRY_CONFIG = {
    "max_retries": 5,
    "initial_delay_seconds": 60,  # 1 minute
    "backoff_factor": 2,  # Double delay each retry
    "max_delay_seconds": 3600,  # 1 hour
}


class NotificationProcessor:
    """
    Processes queued notifications with exponential backoff retry logic.

    Features:
    - Async/await support
    - Batch processing
    - Transaction management
    - Error handling and logging
    - Dead letter queue for failed messages
    - Bounce/complaint handling
    """

    def __init__(self):
        """Initialize processor with services."""
        self.email_service = EmailService()
        self.template_service = TemplateService()
        self.logger = logger

    def calculate_next_retry(self, retry_count: int) -> datetime:
        """
        Calculate next retry time with exponential backoff.

        Formula: min(initial_delay * (backoff_factor ^ retry_count), max_delay)

        Examples:
        - Retry 0: 60 seconds
        - Retry 1: 120 seconds (2 min)
        - Retry 2: 240 seconds (4 min)
        - Retry 3: 480 seconds (8 min)
        - Retry 4: 960 seconds (16 min)
        - Retry 5+: 3600 seconds (1 hour)
        """
        delay = RETRY_CONFIG["initial_delay_seconds"] * (
            RETRY_CONFIG["backoff_factor"] ** retry_count
        )
        delay = min(delay, RETRY_CONFIG["max_delay_seconds"])
        return datetime.utcnow() + timedelta(seconds=delay)

    async def process_notification(
        self,
        notification: NotificationQueue,
        db: Session
    ) -> bool:
        """
        Process a single notification asynchronously.

        Returns True if successful, False if failed (will be retried).

        Process:
        1. Mark as PROCESSING
        2. Render template with context
        3. Convert HTML to plain text
        4. Send email via EmailService
        5. Update status (SENT or schedule retry via _handle_send_failure)
        """
        # Start timing for metrics
        start_time = datetime.utcnow()

        try:
            # Mark as processing
            notification.status = NotificationStatus.PROCESSING
            notification.updated_at = datetime.utcnow()
            db.add(notification)
            db.commit()

            self.logger.info(
                f"Processing notification {notification.id} (type: {notification.notification_type.value})",
                extra={"notification_id": str(notification.id), "type": notification.notification_type.value}
            )

            # Render template with context
            self.logger.info(
                f"Rendering template {notification.template_id} for notification {notification.id}",
                extra={"notification_id": str(notification.id), "template_id": notification.template_id}
            )

            html_content = await self.template_service.render_template(
                notification.template_id,
                notification.context or {}
            )

            # Convert HTML to plain text
            text_content = self._html_to_text(html_content)

            # Send email via EmailService
            self.logger.info(
                f"Sending email notification {notification.id} to {notification.recipient_email}",
                extra={"notification_id": str(notification.id), "recipient": notification.recipient_email}
            )

            result = await self.email_service.send_email(
                to=notification.recipient_email,
                subject=notification.subject,
                html_body=html_content,
                text_body=text_content,
                reply_to=settings.AWS_SES_REPLY_TO,
                template_id=notification.template_id,
            )

            # Check if send was successful
            if result.success and result.message_id:
                # Mark as sent successfully
                notification.status = NotificationStatus.SENT
                notification.message_id = result.message_id
                notification.sent_at = datetime.utcnow()
                notification.updated_at = datetime.utcnow()
                notification.retry_count = 0  # Reset retry count on success
                notification.error_message = None
                db.add(notification)
                db.commit()

                # Record metrics
                duration = (datetime.utcnow() - start_time).total_seconds()
                notifications_sent_total.labels(
                    notification_type=notification.notification_type.value
                ).inc()
                notifications_processing_duration_seconds.labels(
                    notification_type=notification.notification_type.value,
                    status='sent'
                ).observe(duration)

                self.logger.info(
                    f"Notification {notification.id} sent successfully (MessageId: {result.message_id})",
                    extra={"notification_id": str(notification.id), "message_id": result.message_id}
                )

                return True
            else:
                # Email service returned failure
                error_msg = result.error_message or "Unknown email service error"
                self.logger.warning(
                    f"Email service failed to send notification {notification.id}: {error_msg}",
                    extra={"notification_id": str(notification.id), "error": error_msg}
                )
                return self._handle_send_failure(notification, error_msg, db)

        except Exception as e:
            self.logger.warning(
                f"Exception occurred while processing notification {notification.id}: {str(e)}",
                extra={"notification_id": str(notification.id), "error": str(e)},
                exc_info=True
            )
            return self._handle_send_failure(notification, str(e), db)

    def _handle_send_failure(
        self,
        notification: NotificationQueue,
        error_message: str,
        db: Session
    ) -> bool:
        """
        Handle failed notification with retry logic.

        Returns True if will retry, False if moved to dead letter queue.
        """
        notification.retry_count += 1
        notification.error_message = error_message

        if notification.retry_count < RETRY_CONFIG["max_retries"]:
            # Schedule retry with exponential backoff
            notification.status = NotificationStatus.DEFERRED
            notification.next_retry_at = self.calculate_next_retry(
                notification.retry_count - 1
            )
            notification.updated_at = datetime.utcnow()

            self.logger.info(
                f"Notification {notification.id} scheduled for retry "
                f"(attempt {notification.retry_count}/{RETRY_CONFIG['max_retries']}) "
                f"at {notification.next_retry_at}",
                extra={
                    "notification_id": str(notification.id),
                    "retry_count": notification.retry_count,
                    "next_retry": notification.next_retry_at.isoformat(),
                }
            )

            db.add(notification)
            db.commit()
            return True

        else:
            # Max retries exceeded - move to dead letter queue
            notification.status = NotificationStatus.FAILED
            notification.updated_at = datetime.utcnow()

            # Record failed notification metric
            notifications_failed_total.labels(
                notification_type=notification.notification_type.value,
                reason='max_retries_exceeded'
            ).inc()

            self.logger.error(
                f"Notification {notification.id} moved to dead letter queue "
                f"(failed after {notification.retry_count} attempts)",
                extra={
                    "notification_id": str(notification.id),
                    "retry_count": notification.retry_count,
                    "user_id": str(notification.user_id),
                }
            )

            db.add(notification)
            db.commit()
            return False

    def process_batch(
        self,
        batch_size: int = 10,
        db: Optional[Session] = None
    ) -> Dict[str, int]:
        """
        Process a batch of queued notifications synchronously.

        This method wraps the async process_notification() by running it in
        an event loop. Intended for use in scheduled background tasks.

        Returns stats: {sent: int, failed: int, deferred: int, errors: int}
        """
        if db is None:
            db = SessionLocal()

        stats = {"sent": 0, "failed": 0, "deferred": 0, "errors": 0}

        try:
            # Get queued notifications (order by created_at ASC for FIFO)
            queued = db.query(NotificationQueue).filter(
                NotificationQueue.status == NotificationStatus.QUEUED,
                NotificationQueue.scheduled_at <= datetime.utcnow()
            ).order_by(
                NotificationQueue.created_at.asc()
            ).limit(batch_size).all()

            if not queued:
                self.logger.debug("No queued notifications to process")
                return stats

            self.logger.info(
                f"Processing batch of {len(queued)} notifications",
                extra={"batch_size": len(queued), "scheduled_for": "QUEUED notifications"}
            )

            # Use asyncio to run async process_notification for each queued notification
            for notification in queued:
                try:
                    # Run async method in event loop
                    success = asyncio.run(self.process_notification(notification, db))

                    # Update stats based on final notification status
                    if notification.status == NotificationStatus.SENT:
                        stats["sent"] += 1
                    elif notification.status == NotificationStatus.DEFERRED:
                        stats["deferred"] += 1
                    elif notification.status == NotificationStatus.FAILED:
                        stats["failed"] += 1

                except Exception as e:
                    stats["errors"] += 1
                    self.logger.error(
                        f"Error processing notification {notification.id}: {str(e)}",
                        extra={"notification_id": str(notification.id)},
                        exc_info=True
                    )

            # Process deferred notifications that are due for retry
            self.process_deferred_batch(batch_size, db)

            self.logger.info(
                f"Batch processing complete: {stats}",
                extra={"stats": stats}
            )

            return stats

        finally:
            if db:
                db.close()

    def process_deferred_batch(
        self,
        batch_size: int = 10,
        db: Optional[Session] = None
    ) -> Dict[str, int]:
        """
        Process deferred notifications that are due for retry.

        Queries for DEFERRED notifications with next_retry_at <= now(),
        resets them to QUEUED, and processes them.

        Returns stats: {sent: int, failed: int, deferred: int}
        """
        if db is None:
            db = SessionLocal()

        stats = {"sent": 0, "failed": 0, "deferred": 0}

        try:
            # Get deferred notifications that are due for retry
            deferred = db.query(NotificationQueue).filter(
                and_(
                    NotificationQueue.status == NotificationStatus.DEFERRED,
                    NotificationQueue.next_retry_at <= datetime.utcnow()
                )
            ).order_by(
                NotificationQueue.next_retry_at.asc()
            ).limit(batch_size).all()

            if not deferred:
                self.logger.debug("No deferred notifications due for retry")
                return stats

            self.logger.info(
                f"Processing {len(deferred)} deferred notifications for retry",
                extra={"batch_size": len(deferred)}
            )

            for notification in deferred:
                try:
                    # Reset to QUEUED for retry
                    notification.status = NotificationStatus.QUEUED
                    notification.next_retry_at = None
                    db.add(notification)
                    db.commit()

                    self.logger.debug(
                        f"Retrying deferred notification {notification.id} (attempt {notification.retry_count + 1})",
                        extra={"notification_id": str(notification.id), "retry_attempt": notification.retry_count + 1}
                    )

                    # Run async method in event loop
                    success = asyncio.run(self.process_notification(notification, db))

                    # Update stats based on final notification status
                    if notification.status == NotificationStatus.SENT:
                        stats["sent"] += 1
                    elif notification.status == NotificationStatus.DEFERRED:
                        stats["deferred"] += 1
                    elif notification.status == NotificationStatus.FAILED:
                        stats["failed"] += 1

                except Exception as e:
                    self.logger.error(
                        f"Error retrying deferred notification {notification.id}: {str(e)}",
                        extra={"notification_id": str(notification.id)},
                        exc_info=True
                    )

            self.logger.info(
                f"Deferred batch processing complete: {stats}",
                extra={"stats": stats}
            )

            return stats

        finally:
            if db:
                db.close()

    def mark_bounced(
        self,
        message_id: str,
        email: str,
        db: Optional[Session] = None
    ) -> bool:
        """
        Mark notification as bounced (from SNS event).

        Hard bounces are permanent failures.
        """
        if db is None:
            db = SessionLocal()

        try:
            notification = db.query(NotificationQueue).filter(
                and_(
                    NotificationQueue.message_id == message_id,
                    NotificationQueue.recipient_email == email
                )
            ).first()

            if not notification:
                self.logger.warning(
                    f"Bounce notification for unknown message {message_id}",
                    extra={"message_id": message_id, "email": email}
                )
                return False

            notification.status = NotificationStatus.BOUNCED
            notification.error_message = f"Hard bounce from AWS SES"
            notification.updated_at = datetime.utcnow()
            db.add(notification)
            db.commit()

            self.logger.info(
                f"Marked notification {notification.id} as bounced",
                extra={"notification_id": str(notification.id), "email": email}
            )

            return True

        finally:
            if db:
                db.close()

    def mark_complained(
        self,
        message_id: str,
        email: str,
        db: Optional[Session] = None
    ) -> bool:
        """
        Mark notification as complained (from SNS event).

        User marked as spam - no further attempts.
        """
        if db is None:
            db = SessionLocal()

        try:
            notification = db.query(NotificationQueue).filter(
                and_(
                    NotificationQueue.message_id == message_id,
                    NotificationQueue.recipient_email == email
                )
            ).first()

            if not notification:
                self.logger.warning(
                    f"Complaint notification for unknown message {message_id}",
                    extra={"message_id": message_id, "email": email}
                )
                return False

            notification.status = NotificationStatus.COMPLAINED
            notification.error_message = f"User marked as spam"
            notification.updated_at = datetime.utcnow()
            db.add(notification)
            db.commit()

            # TODO: Add user to suppression list
            # TODO: Update user notification preferences

            self.logger.warning(
                f"Marked notification {notification.id} as complained",
                extra={"notification_id": str(notification.id), "email": email}
            )

            return True

        finally:
            if db:
                db.close()

    def get_queue_stats(self, db: Optional[Session] = None) -> Dict[str, Any]:
        """
        Get current queue statistics.

        Returns: {
            queued: int,
            processing: int,
            sent: int,
            failed: int,
            bounced: int,
            complained: int,
            deferred: int,
            cancelled: int,
            total: int,
            oldest_queued_at: datetime,
        }
        """
        if db is None:
            db = SessionLocal()

        try:
            stats = {}

            # Count by status and update Prometheus metrics
            for status in NotificationStatus:
                count = db.query(NotificationQueue).filter(
                    NotificationQueue.status == status
                ).count()
                stats[status.value] = count

                # Update Prometheus gauge for queue depth by status
                notifications_queue_depth.labels(status=status.value).set(count)

            # Total count
            stats["total"] = db.query(NotificationQueue).count()

            # Oldest queued notification
            oldest = db.query(NotificationQueue).filter(
                NotificationQueue.status == NotificationStatus.QUEUED
            ).order_by(
                NotificationQueue.created_at.asc()
            ).first()

            if oldest:
                stats["oldest_queued_at"] = oldest.created_at.isoformat()
                stats["oldest_queued_age_seconds"] = (
                    datetime.utcnow() - oldest.created_at
                ).total_seconds()
            else:
                stats["oldest_queued_at"] = None
                stats["oldest_queued_age_seconds"] = 0

            return stats

        finally:
            if db:
                db.close()

    def get_failed_notifications(
        self,
        limit: int = 100,
        db: Optional[Session] = None
    ) -> List[NotificationQueue]:
        """
        Get failed notifications in dead letter queue.

        Returns: List of failed NotificationQueue records
        """
        if db is None:
            db = SessionLocal()

        try:
            return db.query(NotificationQueue).filter(
                NotificationQueue.status == NotificationStatus.FAILED
            ).order_by(
                NotificationQueue.updated_at.desc()
            ).limit(limit).all()

        finally:
            if db:
                db.close()

    def retry_failed_notification(
        self,
        notification_id: str,
        db: Optional[Session] = None
    ) -> bool:
        """
        Manually retry a failed notification.

        Resets retry count and schedules for immediate processing.
        """
        if db is None:
            db = SessionLocal()

        try:
            from uuid import UUID
            notification = db.query(NotificationQueue).filter(
                NotificationQueue.id == UUID(notification_id)
            ).first()

            if not notification:
                self.logger.warning(
                    f"Notification {notification_id} not found",
                    extra={"notification_id": notification_id}
                )
                return False

            if notification.status not in (NotificationStatus.FAILED, NotificationStatus.DEFERRED):
                self.logger.warning(
                    f"Cannot retry notification in status {notification.status}",
                    extra={"notification_id": notification_id, "status": notification.status.value}
                )
                return False

            # Reset for retry
            notification.status = NotificationStatus.QUEUED
            notification.retry_count = 0
            notification.error_message = None
            notification.next_retry_at = None
            notification.updated_at = datetime.utcnow()
            db.add(notification)
            db.commit()

            self.logger.info(
                f"Manually retried notification {notification_id}",
                extra={"notification_id": notification_id}
            )

            return True

        finally:
            if db:
                db.close()

    @staticmethod
    def _html_to_text(html: str) -> str:
        """
        Convert HTML to plain text (basic implementation).

        For production, consider using html2text or BeautifulSoup.
        """
        import re

        # Remove script and style tags
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)

        # Remove HTML tags
        html = re.sub(r'<[^>]+>', '\n', html)

        # Decode HTML entities
        import html as html_module
        html = html_module.unescape(html)

        # Clean up whitespace
        lines = [line.strip() for line in html.split('\n')]
        lines = [line for line in lines if line]
        return '\n'.join(lines)


# Singleton instance
_processor: Optional[NotificationProcessor] = None


def get_processor() -> NotificationProcessor:
    """Get or create singleton processor instance."""
    global _processor
    if _processor is None:
        _processor = NotificationProcessor()
    return _processor
