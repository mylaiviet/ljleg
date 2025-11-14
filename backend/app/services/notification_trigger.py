"""
Notification Trigger Service for CredentialMate.

Handles creating notification queue entries for various events:
- License expiration reminders
- CME deadline reminders
- Compliance status changes
- Weekly summary reports
- System alerts

Integrates with NotificationSettings to respect user preferences.

HIPAA Compliance:
- No PHI in queue (uses IDs and template references only)
- Audit logged for each trigger event
- Respects user notification preferences
- User can disable notifications via settings
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models import (
    NotificationQueue,
    NotificationStatus,
    NotificationType,
    User,
    License,
    LicenseStatus,
    CMEActivity,
    NotificationSettings,
)
from app.core.database import SessionLocal
from app.core.config import settings

logger = logging.getLogger(__name__)


class NotificationTriggerService:
    """
    Service for creating notification queue entries.

    Methods are called by:
    1. Scheduled jobs (daily checks for licenses, CME)
    2. Event handlers (compliance status changes)
    3. Admin endpoints (manual triggers for testing)

    All methods:
    - Check user notification preferences
    - Create NotificationQueue records
    - Log audit events
    - Handle errors gracefully
    """

    def __init__(self):
        """Initialize service."""
        self.logger = logger

    # ============================================================================
    # License Expiration Notifications
    # ============================================================================

    def queue_license_expiration_notifications(
        self,
        db: Optional[Session] = None
    ) -> Dict[str, int]:
        """
        Queue license expiration reminders.

        Checks for licenses expiring soon and creates notifications if:
        - License expires within user's notification window
        - User has notifications enabled
        - No notification already queued for this license/date

        Returns: {
            queued: int,
            skipped: int,
            errors: int,
        }
        """
        if db is None:
            db = SessionLocal()

        stats = {"queued": 0, "skipped": 0, "errors": 0}

        try:
            # Get all active licenses
            licenses = db.query(License).filter(
                License.status == LicenseStatus.ACTIVE
            ).all()

            self.logger.info(
                f"Checking {len(licenses)} active licenses for expiration",
                extra={"license_count": len(licenses)}
            )

            for license_obj in licenses:
                try:
                    # Get user's notification settings
                    settings_obj = db.query(NotificationSettings).filter(
                        NotificationSettings.user_id == license_obj.user_id
                    ).first()

                    if not settings_obj or not settings_obj.email_enabled:
                        stats["skipped"] += 1
                        continue

                    # Calculate days until expiration
                    days_until_expiration = (
                        license_obj.expiration_date - datetime.now().date()
                    ).days

                    # Check if within notification window
                    if days_until_expiration > settings_obj.license_expiration_days:
                        stats["skipped"] += 1
                        continue

                    # Skip if already queued recently (within last 24 hours)
                    existing = db.query(NotificationQueue).filter(
                        and_(
                            NotificationQueue.user_id == license_obj.user_id,
                            NotificationQueue.notification_type == NotificationType.LICENSE_EXPIRATION,
                            NotificationQueue.context.op('->')('license_id').astext == str(license_obj.id),
                            NotificationQueue.created_at >= datetime.utcnow() - timedelta(hours=24)
                        )
                    ).first()

                    if existing:
                        self.logger.debug(
                            f"Notification already queued for license {license_obj.id}",
                            extra={"license_id": str(license_obj.id)}
                        )
                        stats["skipped"] += 1
                        continue

                    # Determine template based on days remaining
                    if days_until_expiration <= 7:
                        template_id = "license_expiration/7_days"
                    elif days_until_expiration <= 14:
                        template_id = "license_expiration/14_days"
                    elif days_until_expiration <= 30:
                        template_id = "license_expiration/30_days"
                    elif days_until_expiration <= 60:
                        template_id = "license_expiration/60_days"
                    else:
                        template_id = "license_expiration/90_days"

                    # Create queue entry
                    queued = self._queue_notification(
                        user_id=license_obj.user_id,
                        notification_type=NotificationType.LICENSE_EXPIRATION,
                        template_id=template_id,
                        subject=f"License Renewal: {days_until_expiration} Days Remaining",
                        context={
                            "license_id": str(license_obj.id),
                            "license_type": license_obj.license_type,
                            "state": license_obj.state,
                            "expiration_date": license_obj.expiration_date.isoformat(),
                            "days_remaining": days_until_expiration,
                            "renewal_url": f"{settings.FRONTEND_URL}/licenses/{license_obj.id}/renew",
                        },
                        db=db,
                    )

                    if queued:
                        stats["queued"] += 1
                    else:
                        stats["skipped"] += 1

                except Exception as e:
                    stats["errors"] += 1
                    self.logger.error(
                        f"Error queueing license expiration notification: {str(e)}",
                        extra={"license_id": str(license_obj.id)},
                        exc_info=True
                    )

            self.logger.info(
                f"License expiration check complete: {stats}",
                extra={"stats": stats}
            )

            return stats

        finally:
            if db:
                db.close()

    # ============================================================================
    # CME Deadline Notifications
    # ============================================================================

    def queue_cme_deadline_notifications(
        self,
        db: Optional[Session] = None
    ) -> Dict[str, int]:
        """
        Queue CME deadline reminders.

        Checks for CME deadlines coming up and creates notifications if:
        - Deadline is within user's notification window
        - User has notifications enabled
        - No notification already queued for this deadline/date

        Returns: {
            queued: int,
            skipped: int,
            errors: int,
        }
        """
        if db is None:
            db = SessionLocal()

        stats = {"queued": 0, "skipped": 0, "errors": 0}

        try:
            # Get all active CME activities with deadlines
            activities = db.query(CMEActivity).filter(
                CMEActivity.deadline_date >= datetime.now().date()
            ).all()

            self.logger.info(
                f"Checking {len(activities)} CME activities for upcoming deadlines",
                extra={"activity_count": len(activities)}
            )

            for activity in activities:
                try:
                    # Get user's notification settings
                    settings_obj = db.query(NotificationSettings).filter(
                        NotificationSettings.user_id == activity.user_id
                    ).first()

                    if not settings_obj or not settings_obj.email_enabled:
                        stats["skipped"] += 1
                        continue

                    # Calculate days until deadline
                    days_until_deadline = (
                        activity.deadline_date - datetime.now().date()
                    ).days

                    # Check if within notification window
                    if days_until_deadline > settings_obj.cme_deadline_days:
                        stats["skipped"] += 1
                        continue

                    # Skip if already queued recently
                    existing = db.query(NotificationQueue).filter(
                        and_(
                            NotificationQueue.user_id == activity.user_id,
                            NotificationQueue.notification_type == NotificationType.CME_DEADLINE,
                            NotificationQueue.context.op('->')('activity_id').astext == str(activity.id),
                            NotificationQueue.created_at >= datetime.utcnow() - timedelta(hours=24)
                        )
                    ).first()

                    if existing:
                        self.logger.debug(
                            f"CME notification already queued for activity {activity.id}",
                            extra={"activity_id": str(activity.id)}
                        )
                        stats["skipped"] += 1
                        continue

                    # Determine template based on days remaining
                    if days_until_deadline < 0:
                        template_id = "cme_deadline/overdue"
                    elif days_until_deadline <= 30:
                        template_id = "cme_deadline/30_days"
                    elif days_until_deadline <= 60:
                        template_id = "cme_deadline/60_days"
                    else:
                        template_id = "cme_deadline/90_days"

                    # Calculate hours still needed
                    hours_completed = activity.hours_completed or 0
                    hours_needed = max(0, (activity.hours_required or 0) - hours_completed)

                    # Create queue entry
                    queued = self._queue_notification(
                        user_id=activity.user_id,
                        notification_type=NotificationType.CME_DEADLINE,
                        template_id=template_id,
                        subject=f"CME Deadline: {days_until_deadline} Days Remaining",
                        context={
                            "activity_id": str(activity.id),
                            "activity_type": activity.activity_type,
                            "deadline_date": activity.deadline_date.isoformat(),
                            "days_remaining": max(0, days_until_deadline),
                            "cme_hours_required": activity.hours_required or 0,
                            "cme_hours_completed": hours_completed,
                            "cme_hours_needed": hours_needed,
                            "activity_url": f"{settings.FRONTEND_URL}/cme/{activity.id}",
                        },
                        db=db,
                    )

                    if queued:
                        stats["queued"] += 1
                    else:
                        stats["skipped"] += 1

                except Exception as e:
                    stats["errors"] += 1
                    self.logger.error(
                        f"Error queueing CME deadline notification: {str(e)}",
                        extra={"activity_id": str(activity.id)},
                        exc_info=True
                    )

            self.logger.info(
                f"CME deadline check complete: {stats}",
                extra={"stats": stats}
            )

            return stats

        finally:
            if db:
                db.close()

    # ============================================================================
    # Compliance Alert Notifications
    # ============================================================================

    def queue_compliance_alert(
        self,
        user_id: str,
        alert_type: str,
        context: Dict[str, Any],
        db: Optional[Session] = None
    ) -> bool:
        """
        Queue compliance status change notification.

        Called when:
        - Compliance status changes (at_risk, non_compliant, restored)
        - New compliance issues detected

        Args:
            user_id: User UUID
            alert_type: "at_risk", "non_compliant", or "restored"
            context: Alert-specific data
            db: Database session
        """
        if db is None:
            db = SessionLocal()

        try:
            # Get user's notification settings
            settings_obj = db.query(NotificationSettings).filter(
                NotificationSettings.user_id == UUID(user_id)
            ).first()

            if not settings_obj or not settings_obj.email_enabled:
                self.logger.info(
                    f"Compliance alert skipped (notifications disabled for user {user_id})",
                    extra={"user_id": user_id}
                )
                return False

            if not settings_obj.compliance_status_changes:
                self.logger.info(
                    f"Compliance alert skipped (user has disabled compliance alerts)",
                    extra={"user_id": user_id}
                )
                return False

            template_id = f"compliance/status_{alert_type}"
            subject = {
                "at_risk": "Your Compliance Status: At Risk",
                "non_compliant": "URGENT: Your Compliance Status: Non-Compliant",
                "restored": "Your Compliance Status: Restored",
            }.get(alert_type, "Compliance Status Update")

            return self._queue_notification(
                user_id=UUID(user_id),
                notification_type=NotificationType.COMPLIANCE_ALERT,
                template_id=template_id,
                subject=subject,
                context=context,
                db=db,
            )

        finally:
            if db:
                db.close()

    # ============================================================================
    # Password Reset Notifications
    # ============================================================================

    def queue_password_reset(
        self,
        user_id: str,
        reset_token: str,
        db: Optional[Session] = None
    ) -> bool:
        """
        Queue password reset email.

        Always sent regardless of notification preferences (security-critical).
        """
        if db is None:
            db = SessionLocal()

        try:
            reset_url = f"{settings.FRONTEND_URL}/auth/reset-password?token={reset_token}"

            return self._queue_notification(
                user_id=UUID(user_id),
                notification_type=NotificationType.PASSWORD_RESET,
                template_id="password_reset/request",  # TODO: Create template
                subject="Reset Your CredentialMate Password",
                context={
                    "reset_url": reset_url,
                    "expiration_minutes": 60,
                },
                db=db,
            )

        finally:
            if db:
                db.close()

    # ============================================================================
    # Weekly Summary Notifications
    # ============================================================================

    def queue_weekly_summary(
        self,
        user_id: str,
        summary_data: Dict[str, Any],
        db: Optional[Session] = None
    ) -> bool:
        """
        Queue weekly summary report.

        Only sent if user has enabled weekly summaries in NotificationSettings.
        """
        if db is None:
            db = SessionLocal()

        try:
            # Get user's notification settings
            settings_obj = db.query(NotificationSettings).filter(
                NotificationSettings.user_id == UUID(user_id)
            ).first()

            if not settings_obj or not settings_obj.email_enabled or not settings_obj.weekly_summary:
                self.logger.debug(
                    f"Weekly summary skipped (not enabled for user {user_id})",
                    extra={"user_id": user_id}
                )
                return False

            return self._queue_notification(
                user_id=UUID(user_id),
                notification_type=NotificationType.WEEKLY_SUMMARY,
                template_id="weekly_summary",  # TODO: Create template
                subject="Your CredentialMate Weekly Summary",
                context=summary_data,
                db=db,
            )

        finally:
            if db:
                db.close()

    # ============================================================================
    # Helper Methods
    # ============================================================================

    def _queue_notification(
        self,
        user_id: UUID,
        notification_type: NotificationType,
        template_id: str,
        subject: str,
        context: Dict[str, Any],
        db: Session,
    ) -> bool:
        """
        Create a notification queue entry.

        Internal helper used by all queue methods.

        Returns: True if queued, False if skipped
        """
        try:
            # Get user email
            user = db.query(User).filter(User.id == user_id).first()
            if not user or not user.email:
                self.logger.warning(
                    f"Cannot queue notification for user {user_id} (no email)",
                    extra={"user_id": str(user_id)}
                )
                return False

            # Create notification queue entry
            notification = NotificationQueue(
                user_id=user_id,
                notification_type=notification_type,
                template_id=template_id,
                recipient_email=user.email,
                subject=subject,
                context=context,
                status=NotificationStatus.QUEUED,
                scheduled_at=datetime.utcnow(),
            )

            db.add(notification)
            db.commit()

            self.logger.info(
                f"Queued {notification_type.value} notification for user {user_id}",
                extra={
                    "user_id": str(user_id),
                    "notification_id": str(notification.id),
                    "type": notification_type.value,
                }
            )

            return True

        except Exception as e:
            self.logger.error(
                f"Error creating notification queue entry: {str(e)}",
                extra={"user_id": str(user_id), "type": notification_type.value},
                exc_info=True
            )
            return False

    def get_user_notification_history(
        self,
        user_id: str,
        limit: int = 50,
        db: Optional[Session] = None
    ) -> List[NotificationQueue]:
        """
        Get user's notification history.

        Returns: List of NotificationQueue records ordered by created_at DESC
        """
        if db is None:
            db = SessionLocal()

        try:
            return db.query(NotificationQueue).filter(
                NotificationQueue.user_id == UUID(user_id)
            ).order_by(
                NotificationQueue.created_at.desc()
            ).limit(limit).all()

        finally:
            if db:
                db.close()

    def get_pending_notifications(
        self,
        user_id: str,
        db: Optional[Session] = None
    ) -> List[NotificationQueue]:
        """
        Get user's pending notifications (not yet sent or failed).

        Returns: List of NotificationQueue records with status in (queued, processing, deferred, failed)
        """
        if db is None:
            db = SessionLocal()

        try:
            return db.query(NotificationQueue).filter(
                and_(
                    NotificationQueue.user_id == UUID(user_id),
                    NotificationQueue.status.in_([
                        NotificationStatus.QUEUED,
                        NotificationStatus.PROCESSING,
                        NotificationStatus.DEFERRED,
                        NotificationStatus.FAILED,
                    ])
                )
            ).order_by(
                NotificationQueue.created_at.desc()
            ).all()

        finally:
            if db:
                db.close()


# Singleton instance
_trigger_service: Optional[NotificationTriggerService] = None


def get_trigger_service() -> NotificationTriggerService:
    """Get or create singleton trigger service instance."""
    global _trigger_service
    if _trigger_service is None:
        _trigger_service = NotificationTriggerService()
    return _trigger_service
