"""
Tests for Admin Notification API Endpoints

Initiative: NOTIF-001
Task: Phase 3 - Admin API Integration (RED Phase)
Purpose: Test admin endpoints for queue management and history

Test Coverage:
- GET /api/notifications/queue - List queued notifications with filtering
- GET /api/notifications/history - List notification history with pagination
- POST /api/notifications/retry/{id} - Manual retry of failed notification
- Admin authentication/authorization

Author: Claude Code (Backend)
Session: 20251112-225441
TDD Phase: RED (failing tests)
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from uuid import uuid4

from app.main import app
from app.models import NotificationQueue, NotificationStatus, NotificationType
from app.core.database import SessionLocal

client = TestClient(app)


@pytest.fixture
def auth_headers():
    """Mock admin authentication headers."""
    # TODO: Replace with actual admin token generation
    return {"Authorization": "Bearer admin-test-token"}


@pytest.fixture
def sample_notifications(db_session):
    """Create sample notifications for testing."""
    notifications = []

    # Create queued notifications
    for i in range(5):
        notif = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.LICENSE_EXPIRATION,
            template_id=f"test_template_{i}",
            recipient_email=f"user{i}@example.com",
            subject=f"Test Subject {i}",
            context={"test": True},
            status=NotificationStatus.QUEUED,
            scheduled_at=datetime.utcnow() + timedelta(minutes=i)
        )
        notifications.append(notif)
        db_session.add(notif)

    # Create sent notifications (history)
    for i in range(10):
        notif = NotificationQueue(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.PASSWORD_RESET,
            template_id=f"sent_template_{i}",
            recipient_email=f"sent{i}@example.com",
            subject=f"Sent Subject {i}",
            context={"test": True},
            status=NotificationStatus.SENT,
            scheduled_at=datetime.utcnow() - timedelta(days=i),
            sent_at=datetime.utcnow() - timedelta(days=i, hours=1)
        )
        notifications.append(notif)
        db_session.add(notif)

    # Create failed notification for retry test
    failed_notif = NotificationQueue(
        id=uuid4(),
        user_id=uuid4(),
        notification_type=NotificationType.SYSTEM_ALERT,
        template_id="failed_template",
        recipient_email="failed@example.com",
        subject="Failed Notification",
        context={"test": True},
        status=NotificationStatus.FAILED,
        retry_count=5,
        error_message="Max retries exceeded",
        scheduled_at=datetime.utcnow() - timedelta(hours=1)
    )
    db_session.add(failed_notif)
    notifications.append(failed_notif)

    db_session.commit()
    return notifications


class TestNotificationQueueEndpoint:
    """Test GET /api/notifications/queue endpoint."""

    def test_queue_endpoint_exists(self, auth_headers):
        """Queue endpoint should exist and require authentication."""
        response = client.get("/api/notifications/queue")
        # Should not return 404
        assert response.status_code != 404

    def test_queue_requires_authentication(self):
        """Queue endpoint should require authentication."""
        response = client.get("/api/notifications/queue")
        # Should return 401 or 403 without auth
        assert response.status_code in [401, 403]

    def test_queue_returns_queued_notifications(self, auth_headers, sample_notifications):
        """Queue endpoint should return only queued notifications."""
        response = client.get("/api/notifications/queue", headers=auth_headers)
        assert response.status_code == 200

        data = response.json()
        assert "notifications" in data
        assert "total" in data

        # Should have 5 queued notifications
        assert len(data["notifications"]) == 5
        assert data["total"] == 5

        # All should be in QUEUED status
        for notif in data["notifications"]:
            assert notif["status"] == "queued"

    def test_queue_supports_status_filter(self, auth_headers, sample_notifications):
        """Queue endpoint should support filtering by status."""
        response = client.get(
            "/api/notifications/queue?status=processing",
            headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        # Should return empty list for PROCESSING status
        assert len(data["notifications"]) == 0

    def test_queue_supports_pagination(self, auth_headers, sample_notifications):
        """Queue endpoint should support pagination."""
        response = client.get(
            "/api/notifications/queue?limit=2&offset=0",
            headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data["notifications"]) == 2
        assert data["total"] == 5

    def test_queue_returns_sorted_by_scheduled_at(self, auth_headers, sample_notifications):
        """Queue should be sorted by scheduled_at ASC."""
        response = client.get("/api/notifications/queue", headers=auth_headers)
        assert response.status_code == 200

        data = response.json()
        notifications = data["notifications"]

        # Verify ascending order
        for i in range(len(notifications) - 1):
            curr_time = datetime.fromisoformat(notifications[i]["scheduled_at"])
            next_time = datetime.fromisoformat(notifications[i + 1]["scheduled_at"])
            assert curr_time <= next_time


class TestNotificationHistoryEndpoint:
    """Test GET /api/notifications/history endpoint."""

    def test_history_endpoint_exists(self, auth_headers):
        """History endpoint should exist and require authentication."""
        response = client.get("/api/notifications/history")
        # Should not return 404
        assert response.status_code != 404

    def test_history_requires_authentication(self):
        """History endpoint should require authentication."""
        response = client.get("/api/notifications/history")
        # Should return 401 or 403 without auth
        assert response.status_code in [401, 403]

    def test_history_returns_sent_notifications(self, auth_headers, sample_notifications):
        """History endpoint should return sent notifications."""
        response = client.get("/api/notifications/history", headers=auth_headers)
        assert response.status_code == 200

        data = response.json()
        assert "notifications" in data
        assert "total" in data

        # Should have 10 sent notifications
        assert len(data["notifications"]) == 10
        assert data["total"] == 10

    def test_history_supports_pagination(self, auth_headers, sample_notifications):
        """History endpoint should support pagination."""
        response = client.get(
            "/api/notifications/history?limit=5&offset=0",
            headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data["notifications"]) == 5
        assert data["total"] == 10

    def test_history_returns_sorted_by_sent_at_desc(self, auth_headers, sample_notifications):
        """History should be sorted by sent_at DESC (most recent first)."""
        response = client.get("/api/notifications/history", headers=auth_headers)
        assert response.status_code == 200

        data = response.json()
        notifications = data["notifications"]

        # Verify descending order
        for i in range(len(notifications) - 1):
            curr_time = datetime.fromisoformat(notifications[i]["sent_at"])
            next_time = datetime.fromisoformat(notifications[i + 1]["sent_at"])
            assert curr_time >= next_time

    def test_history_supports_status_filter(self, auth_headers, sample_notifications):
        """History endpoint should support status filtering."""
        response = client.get(
            "/api/notifications/history?status=sent",
            headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        for notif in data["notifications"]:
            assert notif["status"] == "sent"

    def test_history_supports_date_range_filter(self, auth_headers, sample_notifications):
        """History endpoint should support date range filtering."""
        start_date = (datetime.utcnow() - timedelta(days=5)).isoformat()
        end_date = datetime.utcnow().isoformat()

        response = client.get(
            f"/api/notifications/history?start_date={start_date}&end_date={end_date}",
            headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        # Should return notifications within the date range
        assert len(data["notifications"]) > 0


class TestNotificationRetryEndpoint:
    """Test POST /api/notifications/retry/{id} endpoint."""

    def test_retry_endpoint_exists(self, auth_headers):
        """Retry endpoint should exist and require authentication."""
        test_id = str(uuid4())
        response = client.post(f"/api/notifications/retry/{test_id}")
        # Should not return 404
        assert response.status_code != 404

    def test_retry_requires_authentication(self):
        """Retry endpoint should require authentication."""
        test_id = str(uuid4())
        response = client.post(f"/api/notifications/retry/{test_id}")
        # Should return 401 or 403 without auth
        assert response.status_code in [401, 403]

    def test_retry_failed_notification_succeeds(self, auth_headers, sample_notifications):
        """Retry endpoint should reset failed notification to queued."""
        # Get the failed notification ID
        failed_notif = [n for n in sample_notifications if n.status == NotificationStatus.FAILED][0]

        response = client.post(
            f"/api/notifications/retry/{failed_notif.id}",
            headers=auth_headers
        )
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "success"
        assert data["notification_id"] == str(failed_notif.id)
        assert "retry_count_reset" in data["message"].lower()

    def test_retry_nonexistent_notification_returns_404(self, auth_headers):
        """Retry endpoint should return 404 for nonexistent notification."""
        fake_id = str(uuid4())
        response = client.post(
            f"/api/notifications/retry/{fake_id}",
            headers=auth_headers
        )
        assert response.status_code == 404

    def test_retry_sent_notification_returns_error(self, auth_headers, sample_notifications):
        """Retry endpoint should not allow retrying already-sent notifications."""
        # Get a sent notification ID
        sent_notif = [n for n in sample_notifications if n.status == NotificationStatus.SENT][0]

        response = client.post(
            f"/api/notifications/retry/{sent_notif.id}",
            headers=auth_headers
        )
        assert response.status_code == 400

        data = response.json()
        assert "cannot retry" in data["detail"].lower()

    def test_retry_resets_retry_count_and_error_message(self, auth_headers, sample_notifications):
        """Retry should reset retry_count and clear error_message."""
        failed_notif = [n for n in sample_notifications if n.status == NotificationStatus.FAILED][0]

        response = client.post(
            f"/api/notifications/retry/{failed_notif.id}",
            headers=auth_headers
        )
        assert response.status_code == 200

        # Verify notification was reset
        db = SessionLocal()
        updated_notif = db.query(NotificationQueue).filter(
            NotificationQueue.id == failed_notif.id
        ).first()

        assert updated_notif.status == NotificationStatus.QUEUED
        assert updated_notif.retry_count == 0
        assert updated_notif.error_message is None

        db.close()
