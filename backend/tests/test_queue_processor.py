"""
Notification Queue Processor Tests (TDD RED Phase).

These are failing tests that define the required behavior for:
1. NotificationProcessor - queue processing with retry logic
2. NotificationTriggerService - notification creation
3. Bounce/complaint handling
4. Dead letter queue management

All tests written FIRST (RED phase) before implementation.
"""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4
from unittest.mock import Mock, patch, MagicMock

from sqlalchemy.orm import Session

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
from app.services.queue_processor import NotificationProcessor, RETRY_CONFIG
from app.services.notification_trigger import NotificationTriggerService


class TestNotificationProcessorBasics:
    """Test basic queue processor functionality."""

    def test_processor_initializes_successfully(self):
        """Processor should initialize with email and template services."""
        processor = NotificationProcessor()
        assert processor is not None
        assert processor.email_service is not None
        assert processor.template_service is not None

    def test_calculate_next_retry_exponential_backoff(self):
        """Retry delay should increase exponentially."""
        processor = NotificationProcessor()

        # Retry 0: 60 seconds
        retry_0 = processor.calculate_next_retry(0)
        delay_0 = (retry_0 - datetime.utcnow()).total_seconds()
        assert 55 < delay_0 < 65  # ~60 seconds

        # Retry 1: 120 seconds
        retry_1 = processor.calculate_next_retry(1)
        delay_1 = (retry_1 - datetime.utcnow()).total_seconds()
        assert 115 < delay_1 < 125  # ~120 seconds

        # Retry 2: 240 seconds
        retry_2 = processor.calculate_next_retry(2)
        delay_2 = (retry_2 - datetime.utcnow()).total_seconds()
        assert 235 < delay_2 < 245  # ~240 seconds

        # Verify exponential growth
        assert delay_1 > delay_0
        assert delay_2 > delay_1

    def test_calculate_next_retry_capped_at_max_delay(self):
        """Retry delay should not exceed max_delay_seconds."""
        processor = NotificationProcessor()

        # Very high retry count should cap at max_delay
        retry_max = processor.calculate_next_retry(100)
        delay_max = (retry_max - datetime.utcnow()).total_seconds()
        assert delay_max <= RETRY_CONFIG["max_delay_seconds"] + 10


class TestNotificationProcessing:
    """Test actual notification processing."""

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_process_single_notification_success(self, db: Session):
        """Successfully process a queued notification."""
        # Setup
        notification = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.LICENSE_EXPIRATION,
            template_id="license_expiration/30_days",
            recipient_email="test@example.com",
            subject="License Expiration Notice",
            context={"days_remaining": 30},
            status=NotificationStatus.QUEUED,
        )
        db.add(notification)
        db.commit()

        processor = NotificationProcessor()

        # Act
        with patch.object(processor.email_service, 'send_email') as mock_send:
            mock_send.return_value = "test-message-id-123"
            success = processor.process_notification(notification, db)

        # Assert
        assert success is True
        assert notification.status == NotificationStatus.SENT
        assert notification.message_id == "test-message-id-123"
        assert notification.sent_at is not None
        mock_send.assert_called_once()

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_process_notification_marks_as_processing(self, db: Session):
        """Notification should be marked as PROCESSING while sending."""
        notification = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.LICENSE_EXPIRATION,
            template_id="license_expiration/30_days",
            recipient_email="test@example.com",
            subject="License Expiration",
            context={},
            status=NotificationStatus.QUEUED,
        )
        db.add(notification)
        db.commit()

        processor = NotificationProcessor()

        # Mock template rendering
        with patch.object(processor.template_service, 'render_template') as mock_render:
            mock_render.return_value = "<html>Test</html>"
            with patch.object(processor.email_service, 'send_email') as mock_send:
                mock_send.return_value = "msg-123"

                # Monitor status changes during processing
                statuses_seen = []

                def track_status(*args, **kwargs):
                    statuses_seen.append(notification.status)

                mock_send.side_effect = track_status

                processor.process_notification(notification, db)

                # Should have seen PROCESSING status
                assert NotificationStatus.PROCESSING in statuses_seen

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_process_notification_renders_template(self, db: Session):
        """Processor should render template with context."""
        notification = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.LICENSE_EXPIRATION,
            template_id="license_expiration/30_days",
            recipient_email="test@example.com",
            subject="License Expiration",
            context={"days_remaining": 30, "license_type": "MD"},
            status=NotificationStatus.QUEUED,
        )
        db.add(notification)
        db.commit()

        processor = NotificationProcessor()

        with patch.object(processor.template_service, 'render_template') as mock_render:
            mock_render.return_value = "<html>Rendered</html>"
            with patch.object(processor.email_service, 'send_email') as mock_send:
                mock_send.return_value = "msg-123"

                processor.process_notification(notification, db)

                # Verify template was rendered with correct context
                mock_render.assert_called_once_with(
                    "license_expiration/30_days",
                    {"days_remaining": 30, "license_type": "MD"}
                )


class TestNotificationRetry:
    """Test retry logic for failed notifications."""

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_failed_notification_scheduled_for_retry(self, db: Session):
        """Failed notification should be deferred for retry."""
        notification = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.LICENSE_EXPIRATION,
            template_id="license_expiration/30_days",
            recipient_email="test@example.com",
            subject="Test",
            context={},
            status=NotificationStatus.QUEUED,
            retry_count=0,
        )
        db.add(notification)
        db.commit()

        processor = NotificationProcessor()

        # Mock email service to fail
        with patch.object(processor.email_service, 'send_email') as mock_send:
            mock_send.side_effect = Exception("Connection failed")

            success = processor.process_notification(notification, db)

        # Verify
        assert success is False
        assert notification.status == NotificationStatus.DEFERRED
        assert notification.retry_count == 1
        assert notification.next_retry_at is not None
        assert notification.error_message == "Connection failed"

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_notification_retry_count_increments(self, db: Session):
        """Retry count should increment on each failure."""
        notification = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.CME_DEADLINE,
            template_id="cme_deadline/30_days",
            recipient_email="test@example.com",
            subject="Test",
            context={},
            status=NotificationStatus.QUEUED,
            retry_count=0,
        )
        db.add(notification)
        db.commit()

        processor = NotificationProcessor()

        # First failure
        with patch.object(processor.email_service, 'send_email') as mock_send:
            mock_send.side_effect = Exception("Fail 1")
            processor.process_notification(notification, db)
            assert notification.retry_count == 1

        # Second failure
        notification.status = NotificationStatus.QUEUED
        with patch.object(processor.email_service, 'send_email') as mock_send:
            mock_send.side_effect = Exception("Fail 2")
            processor.process_notification(notification, db)
            assert notification.retry_count == 2

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_notification_moved_to_dead_letter_after_max_retries(self, db: Session):
        """After max retries, notification should be moved to FAILED."""
        notification = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.COMPLIANCE_ALERT,
            template_id="compliance/status_at_risk",
            recipient_email="test@example.com",
            subject="Test",
            context={},
            status=NotificationStatus.QUEUED,
            retry_count=RETRY_CONFIG["max_retries"] - 1,  # One before max
        )
        db.add(notification)
        db.commit()

        processor = NotificationProcessor()

        with patch.object(processor.email_service, 'send_email') as mock_send:
            mock_send.side_effect = Exception("Still failing")
            success = processor.process_notification(notification, db)

        # Should move to dead letter queue
        assert success is False
        assert notification.status == NotificationStatus.FAILED
        assert notification.retry_count == RETRY_CONFIG["max_retries"]


class TestBatchProcessing:
    """Test batch notification processing."""

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_process_batch_returns_stats(self, db: Session):
        """Batch processing should return statistics."""
        # Create test notifications
        for i in range(3):
            notification = NotificationQueue(
                id=uuid4(),
                user_id=uuid4(),
                notification_type=NotificationType.LICENSE_EXPIRATION,
                template_id="license_expiration/30_days",
                recipient_email=f"test{i}@example.com",
                subject="Test",
                context={},
                status=NotificationStatus.QUEUED,
            )
            db.add(notification)
        db.commit()

        processor = NotificationProcessor()

        with patch.object(processor.email_service, 'send_email') as mock_send:
            mock_send.return_value = "msg-123"

            stats = processor.process_batch(batch_size=10, db=db)

        # Verify stats returned
        assert "sent" in stats
        assert "failed" in stats
        assert "deferred" in stats
        assert stats["sent"] == 3

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_process_batch_respects_batch_size(self, db: Session):
        """Batch processing should respect batch_size limit."""
        # Create 10 notifications
        for i in range(10):
            notification = NotificationQueue(
                id=uuid4(),
                user_id=uuid4(),
                notification_type=NotificationType.LICENSE_EXPIRATION,
                template_id="license_expiration/30_days",
                recipient_email=f"test{i}@example.com",
                subject="Test",
                context={},
                status=NotificationStatus.QUEUED,
            )
            db.add(notification)
        db.commit()

        processor = NotificationProcessor()

        with patch.object(processor.email_service, 'send_email') as mock_send:
            mock_send.return_value = "msg-123"

            # Process with batch_size=5
            stats = processor.process_batch(batch_size=5, db=db)

        # Should only process 5
        assert mock_send.call_count == 5


class TestBounceComplaintHandling:
    """Test bounce and complaint handling from SNS."""

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_mark_bounced_updates_status(self, db: Session):
        """Hard bounce should mark notification as BOUNCED."""
        notification = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.LICENSE_EXPIRATION,
            template_id="license_expiration/30_days",
            recipient_email="invalid@example.com",
            subject="Test",
            context={},
            status=NotificationStatus.SENT,
            message_id="msg-123",
        )
        db.add(notification)
        db.commit()

        processor = NotificationProcessor()
        result = processor.mark_bounced("msg-123", "invalid@example.com", db=db)

        assert result is True
        assert notification.status == NotificationStatus.BOUNCED
        assert "bounce" in notification.error_message.lower()

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_mark_complained_updates_status(self, db: Session):
        """Complaint should mark notification as COMPLAINED."""
        notification = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.LICENSE_EXPIRATION,
            template_id="license_expiration/30_days",
            recipient_email="spam@example.com",
            subject="Test",
            context={},
            status=NotificationStatus.SENT,
            message_id="msg-456",
        )
        db.add(notification)
        db.commit()

        processor = NotificationProcessor()
        result = processor.mark_complained("msg-456", "spam@example.com", db=db)

        assert result is True
        assert notification.status == NotificationStatus.COMPLAINED
        assert "spam" in notification.error_message.lower()


class TestQueueStatistics:
    """Test queue statistics and monitoring."""

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_get_queue_stats_counts_by_status(self, db: Session):
        """Queue stats should count notifications by status."""
        # Create notifications in different statuses
        for _ in range(3):
            db.add(NotificationQueue(
                id=uuid4(),
                user_id=uuid4(),
                notification_type=NotificationType.LICENSE_EXPIRATION,
                template_id="license_expiration/30_days",
                recipient_email="test@example.com",
                subject="Test",
                context={},
                status=NotificationStatus.QUEUED,
            ))

        for _ in range(2):
            db.add(NotificationQueue(
                id=uuid4(),
                user_id=uuid4(),
                notification_type=NotificationType.LICENSE_EXPIRATION,
                template_id="license_expiration/30_days",
                recipient_email="test@example.com",
                subject="Test",
                context={},
                status=NotificationStatus.SENT,
            ))

        db.commit()

        processor = NotificationProcessor()
        stats = processor.get_queue_stats(db=db)

        assert stats["queued"] == 3
        assert stats["sent"] == 2
        assert stats["total"] == 5


class TestNotificationTriggerService:
    """Test notification trigger service."""

    def test_trigger_service_initializes(self):
        """Trigger service should initialize successfully."""
        service = NotificationTriggerService()
        assert service is not None

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_queue_license_expiration_notifications(self, db: Session):
        """Should queue license expiration notifications."""
        # Setup user with notification settings
        user = User(
            id=uuid4(),
            email="user@example.com",
            first_name="John",
            last_name="Doe",
        )
        db.add(user)

        settings = NotificationSettings(
            user_id=user.id,
            email_enabled=True,
            license_expiration_days=30,
        )
        db.add(settings)

        # Setup license expiring in 20 days
        license_obj = License(
            id=uuid4(),
            user_id=user.id,
            license_type="MD",
            state="CA",
            expiration_date=datetime.now().date() + timedelta(days=20),
            status=LicenseStatus.ACTIVE,
        )
        db.add(license_obj)
        db.commit()

        service = NotificationTriggerService()
        stats = service.queue_license_expiration_notifications(db=db)

        # Should have queued one notification
        assert stats["queued"] >= 1

        # Verify notification was created
        notification = db.query(NotificationQueue).filter(
            NotificationQueue.user_id == user.id,
            NotificationQueue.notification_type == NotificationType.LICENSE_EXPIRATION,
        ).first()

        assert notification is not None
        assert notification.status == NotificationStatus.QUEUED

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_queue_cme_deadline_notifications(self, db: Session):
        """Should queue CME deadline notifications."""
        user = User(
            id=uuid4(),
            email="user@example.com",
            first_name="Jane",
            last_name="Smith",
        )
        db.add(user)

        settings = NotificationSettings(
            user_id=user.id,
            email_enabled=True,
            cme_deadline_days=60,
        )
        db.add(settings)

        # CME activity with deadline in 45 days
        activity = CMEActivity(
            id=uuid4(),
            user_id=user.id,
            activity_type="Conference",
            deadline_date=datetime.now().date() + timedelta(days=45),
            hours_required=30,
        )
        db.add(activity)
        db.commit()

        service = NotificationTriggerService()
        stats = service.queue_cme_deadline_notifications(db=db)

        assert stats["queued"] >= 1

        notification = db.query(NotificationQueue).filter(
            NotificationQueue.user_id == user.id,
            NotificationQueue.notification_type == NotificationType.CME_DEADLINE,
        ).first()

        assert notification is not None

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_respects_user_notification_preferences(self, db: Session):
        """Should respect user's notification settings."""
        user = User(
            id=uuid4(),
            email="user@example.com",
            first_name="Bob",
            last_name="Jones",
        )
        db.add(user)

        # User has notifications disabled
        settings = NotificationSettings(
            user_id=user.id,
            email_enabled=False,
            license_expiration_days=30,
        )
        db.add(settings)

        license_obj = License(
            id=uuid4(),
            user_id=user.id,
            license_type="MD",
            state="NY",
            expiration_date=datetime.now().date() + timedelta(days=20),
            status=LicenseStatus.ACTIVE,
        )
        db.add(license_obj)
        db.commit()

        service = NotificationTriggerService()
        stats = service.queue_license_expiration_notifications(db=db)

        # Should not queue (notifications disabled)
        assert stats["skipped"] >= 1
        assert stats["queued"] == 0

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_does_not_duplicate_recent_notifications(self, db: Session):
        """Should not queue duplicate notifications within 24 hours."""
        user = User(
            id=uuid4(),
            email="user@example.com",
            first_name="Alice",
            last_name="Brown",
        )
        db.add(user)

        settings = NotificationSettings(
            user_id=user.id,
            email_enabled=True,
            license_expiration_days=30,
        )
        db.add(settings)

        license_obj = License(
            id=uuid4(),
            user_id=user.id,
            license_type="MD",
            state="TX",
            expiration_date=datetime.now().date() + timedelta(days=20),
            status=LicenseStatus.ACTIVE,
        )
        db.add(license_obj)

        # Create a recent notification
        existing = NotificationQueue(
            id=uuid4(),
            user_id=user.id,
            notification_type=NotificationType.LICENSE_EXPIRATION,
            template_id="license_expiration/30_days",
            recipient_email=user.email,
            subject="License Expiring",
            context={"license_id": str(license_obj.id)},
            status=NotificationStatus.QUEUED,
            created_at=datetime.utcnow() - timedelta(hours=2),  # Recent
        )
        db.add(existing)
        db.commit()

        service = NotificationTriggerService()
        stats = service.queue_license_expiration_notifications(db=db)

        # Should skip due to recent duplicate
        assert stats["skipped"] >= 1

    @pytest.mark.skip(reason="RED phase - not yet implemented")
    def test_queue_compliance_alert(self, db: Session):
        """Should queue compliance alert notifications."""
        user = User(
            id=uuid4(),
            email="user@example.com",
            first_name="Charlie",
            last_name="White",
        )
        db.add(user)

        settings = NotificationSettings(
            user_id=user.id,
            email_enabled=True,
            compliance_status_changes=True,
        )
        db.add(settings)
        db.commit()

        service = NotificationTriggerService()
        result = service.queue_compliance_alert(
            user_id=str(user.id),
            alert_type="at_risk",
            context={"issues_count": 3},
            db=db,
        )

        assert result is True

        notification = db.query(NotificationQueue).filter(
            NotificationQueue.user_id == user.id,
            NotificationQueue.notification_type == NotificationType.COMPLIANCE_ALERT,
        ).first()

        assert notification is not None
        assert "at_risk" in notification.template_id
