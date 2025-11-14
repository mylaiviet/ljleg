"""
Tests for Notification Settings API endpoints.

Following TDD RED phase: These tests are written BEFORE implementation.
They define the expected behavior of the notification settings API.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from uuid import uuid4

from main import app
from app.models.user import User, UserRole
from app.models.notification_settings import NotificationSettings
from app.core.security import create_access_token


@pytest.fixture
def test_user(db_session: Session):
    """Create a test user."""
    user = User(
        id=uuid4(),
        email="user@example.com",
        first_name="Test",
        last_name="User",
        hashed_password="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyWAhqKHxDAe",
        role=UserRole.PROVIDER,
        metadata={}
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def user_token(test_user):
    """Create JWT token for test user."""
    return create_access_token({"sub": str(test_user.id)})


class TestGetNotificationSettings:
    """Tests for GET /api/settings/notifications endpoint."""

    def test_get_settings_default(self, client: TestClient, user_token: str):
        """Test getting default settings for new user."""
        response = client.get(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Check default values
        assert data["email_enabled"] is True
        assert data["license_expiration_days"] == 30
        assert data["cme_deadline_days"] == 60
        assert data["compliance_status_changes"] is True
        assert data["weekly_summary"] is False

    def test_get_settings_existing(self, client: TestClient, user_token: str, test_user: User, db_session: Session):
        """Test getting existing settings."""
        # Create settings
        settings = NotificationSettings(
            id=uuid4(),
            user_id=test_user.id,
            email_enabled=False,
            license_expiration_days=45,
            cme_deadline_days=90,
            compliance_status_changes=False,
            weekly_summary=True
        )
        db_session.add(settings)
        db_session.commit()

        response = client.get(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["email_enabled"] is False
        assert data["license_expiration_days"] == 45
        assert data["cme_deadline_days"] == 90
        assert data["compliance_status_changes"] is False
        assert data["weekly_summary"] is True
        assert data["user_id"] == str(test_user.id)
        assert "created_at" in data
        assert "updated_at" in data

    def test_get_settings_unauthorized(self, client: TestClient):
        """Test getting settings without authentication fails."""
        response = client.get("/api/settings/notifications")

        assert response.status_code == 401


class TestUpdateNotificationSettings:
    """Tests for PUT /api/settings/notifications endpoint."""

    def test_update_settings_create_new(self, client: TestClient, user_token: str, test_user: User, db_session: Session):
        """Test creating settings on first update."""
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "email_enabled": False,
                "license_expiration_days": 45,
                "cme_deadline_days": 90,
                "compliance_status_changes": False,
                "weekly_summary": True
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["email_enabled"] is False
        assert data["license_expiration_days"] == 45
        assert data["cme_deadline_days"] == 90
        assert data["compliance_status_changes"] is False
        assert data["weekly_summary"] is True
        assert data["user_id"] == str(test_user.id)

        # Verify created in database
        settings = db_session.query(NotificationSettings).filter(NotificationSettings.user_id == test_user.id).first()
        assert settings is not None
        assert settings.email_enabled is False

    def test_update_settings_existing(self, client: TestClient, user_token: str, test_user: User, db_session: Session):
        """Test updating existing settings."""
        # Create initial settings
        settings = NotificationSettings(
            id=uuid4(),
            user_id=test_user.id,
            email_enabled=True,
            license_expiration_days=30,
            cme_deadline_days=60,
            compliance_status_changes=True,
            weekly_summary=False
        )
        db_session.add(settings)
        db_session.commit()

        # Update settings
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "email_enabled": False,
                "weekly_summary": True
            }
        )

        assert response.status_code == 200
        data = response.json()

        # Updated fields
        assert data["email_enabled"] is False
        assert data["weekly_summary"] is True

        # Unchanged fields
        assert data["license_expiration_days"] == 30
        assert data["cme_deadline_days"] == 60
        assert data["compliance_status_changes"] is True

    def test_update_settings_partial(self, client: TestClient, user_token: str, test_user: User, db_session: Session):
        """Test partial update (only some fields)."""
        # Create initial settings
        settings = NotificationSettings(
            id=uuid4(),
            user_id=test_user.id,
            email_enabled=True,
            license_expiration_days=30,
            cme_deadline_days=60,
            compliance_status_changes=True,
            weekly_summary=False
        )
        db_session.add(settings)
        db_session.commit()

        # Update only one field
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"license_expiration_days": 90}
        )

        assert response.status_code == 200
        data = response.json()

        # Updated field
        assert data["license_expiration_days"] == 90

        # All other fields unchanged
        assert data["email_enabled"] is True
        assert data["cme_deadline_days"] == 60
        assert data["compliance_status_changes"] is True
        assert data["weekly_summary"] is False

    def test_update_settings_validate_range_license_days(self, client: TestClient, user_token: str):
        """Test validation for license_expiration_days range."""
        # Test negative value
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"license_expiration_days": -1}
        )
        assert response.status_code == 422

        # Test value > 365
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"license_expiration_days": 500}
        )
        assert response.status_code == 422

        # Test valid boundary values
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"license_expiration_days": 0}
        )
        assert response.status_code == 200

        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"license_expiration_days": 365}
        )
        assert response.status_code == 200

    def test_update_settings_validate_range_cme_days(self, client: TestClient, user_token: str):
        """Test validation for cme_deadline_days range."""
        # Test negative value
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"cme_deadline_days": -1}
        )
        assert response.status_code == 422

        # Test value > 365
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"cme_deadline_days": 400}
        )
        assert response.status_code == 422

        # Test valid boundary values
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"cme_deadline_days": 0}
        )
        assert response.status_code == 200

        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"cme_deadline_days": 365}
        )
        assert response.status_code == 200

    def test_update_settings_unauthorized(self, client: TestClient):
        """Test updating settings without authentication fails."""
        response = client.put(
            "/api/settings/notifications",
            json={"email_enabled": False}
        )

        assert response.status_code == 401

    def test_update_settings_only_own(self, client: TestClient, user_token: str, test_user: User, db_session: Session):
        """Test user can only update their own settings."""
        # Create another user with settings
        other_user = User(
            id=uuid4(),
            email="other@example.com",
            first_name="Other",
            last_name="User",
            hashed_password="hash",
            role=UserRole.PROVIDER,
            metadata={}
        )
        other_settings = NotificationSettings(
            id=uuid4(),
            user_id=other_user.id,
            email_enabled=True,
            license_expiration_days=30,
            cme_deadline_days=60,
            compliance_status_changes=True,
            weekly_summary=False
        )
        db_session.add_all([other_user, other_settings])
        db_session.commit()

        # Update settings (should create/update own settings, not other user's)
        response = client.put(
            "/api/settings/notifications",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"email_enabled": False}
        )

        assert response.status_code == 200

        # Verify other user's settings unchanged
        db_session.refresh(other_settings)
        assert other_settings.email_enabled is True

        # Verify own settings created
        own_settings = db_session.query(NotificationSettings).filter(NotificationSettings.user_id == test_user.id).first()
        assert own_settings is not None
        assert own_settings.email_enabled is False
