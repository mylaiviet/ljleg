"""
API endpoint tests for CME Activity management.

Tests for the /api/cme-activities endpoints including CRUD operations.
Following TDD Red-Green-Refactor cycle.

Author: Claude Code
Module: cme
"""

import pytest
from datetime import date
from fastapi.testclient import TestClient


class TestCMEActivityEndpoints:
    """Test suite for CME Activity API endpoints."""

    def test_get_cme_activities_empty(self, client, auth_headers):
        """Test getting CME activities when user has none."""
        response = client.get("/api/cme-activities", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data == []

    def test_create_cme_activity(self, client, auth_headers):
        """Test creating a new CME activity."""
        activity_data = {
            "title": "Pain Management Course",
            "provider": "American Medical Association",
            "activity_type": "Course",
            "category": "Pain Management",
            "credits": 5.0,
            "completion_date": "2024-06-15",
        }

        response = client.post("/api/cme-activities", json=activity_data, headers=auth_headers)

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Pain Management Course"
        assert data["provider"] == "American Medical Association"
        assert data["activity_type"] == "Course"
        assert data["category"] == "Pain Management"
        assert data["credits"] == 5.0
        assert "id" in data
        assert "created_at" in data

    def test_create_cme_activity_with_state(self, client, auth_headers):
        """Test creating state-specific CME activity."""
        activity_data = {
            "title": "Texas Ethics Course",
            "provider": "Texas Medical Board",
            "activity_type": "Course",
            "category": "Ethics",
            "credits": 2.0,
            "completion_date": "2024-03-01",
            "state": "TX",
        }

        response = client.post("/api/cme-activities", json=activity_data, headers=auth_headers)

        assert response.status_code == 201
        data = response.json()
        assert data["state"] == "TX"

    def test_create_cme_activity_missing_required_field(self, client, auth_headers):
        """Test creating CME activity with missing required field."""
        activity_data = {
            "provider": "Test Provider",
            "activity_type": "Course",
            "category": "General",
            "credits": 2.0,
            "completion_date": "2024-01-01",
        }

        response = client.post("/api/cme-activities", json=activity_data, headers=auth_headers)

        assert response.status_code == 422

    def test_create_cme_activity_negative_credits(self, client, auth_headers):
        """Test creating CME activity with negative credits."""
        activity_data = {
            "title": "Test Course",
            "provider": "Test Provider",
            "activity_type": "Course",
            "category": "General",
            "credits": -5.0,  # Negative credits
            "completion_date": "2024-01-01",
        }

        response = client.post("/api/cme-activities", json=activity_data, headers=auth_headers)

        assert response.status_code == 422

    def test_get_cme_activities_returns_user_activities(self, client, auth_headers, sample_user, db_session):
        """Test getting all CME activities for authenticated user."""
        from app.models.cme_activity import CMEActivity

        # Create activities for user
        activity1 = CMEActivity(
            user_id=sample_user.id,
            title="Course 1",
            provider="Provider A",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        activity2 = CMEActivity(
            user_id=sample_user.id,
            title="Course 2",
            provider="Provider B",
            activity_type="Conference",
            category="Ethics",
            credits=3.0,
            completion_date=date(2024, 2, 1),
        )
        db_session.add(activity1)
        db_session.add(activity2)
        db_session.commit()

        response = client.get("/api/cme-activities", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        titles = [act["title"] for act in data]
        assert "Course 1" in titles
        assert "Course 2" in titles

    def test_get_cme_activity_by_id(self, client, auth_headers, sample_user, db_session):
        """Test getting a specific CME activity by ID."""
        from app.models.cme_activity import CMEActivity

        activity = CMEActivity(
            user_id=sample_user.id,
            title="Pain Management Course",
            provider="AMA",
            activity_type="Course",
            category="Pain Management",
            credits=5.0,
            completion_date=date(2024, 6, 15),
        )
        db_session.add(activity)
        db_session.commit()

        response = client.get(f"/api/cme-activities/{activity.id}", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(activity.id)
        assert data["title"] == "Pain Management Course"

    def test_get_cme_activity_not_found(self, client, auth_headers):
        """Test getting a CME activity that doesn't exist."""
        fake_id = "00000000-0000-0000-0000-000000000000"

        response = client.get(f"/api/cme-activities/{fake_id}", headers=auth_headers)

        assert response.status_code == 404

    def test_get_cme_activity_unauthorized(self, client, auth_headers, sample_admin, db_session):
        """Test that users cannot access other users' CME activities."""
        from app.models.cme_activity import CMEActivity

        # Create activity for different user
        activity = CMEActivity(
            user_id=sample_admin.id,
            title="Admin Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)
        db_session.commit()

        # Try to access with different user's auth
        response = client.get(f"/api/cme-activities/{activity.id}", headers=auth_headers)

        assert response.status_code == 403

    def test_update_cme_activity(self, client, auth_headers, sample_user, db_session):
        """Test updating a CME activity."""
        from app.models.cme_activity import CMEActivity

        activity = CMEActivity(
            user_id=sample_user.id,
            title="Original Title",
            provider="Original Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)
        db_session.commit()

        update_data = {
            "title": "Updated Title",
            "provider": "Updated Provider",
            "activity_type": "Course",
            "category": "General",
            "credits": 3.0,
            "completion_date": "2024-01-01"
        }

        response = client.put(f"/api/cme-activities/{activity.id}", json=update_data, headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"
        assert data["provider"] == "Updated Provider"
        assert data["credits"] == 3.0

    def test_update_cme_activity_not_found(self, client, auth_headers):
        """Test updating a CME activity that doesn't exist."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        update_data = {
            "title": "Updated",
            "provider": "Provider",
            "activity_type": "Course",
            "category": "General",
            "credits": 2.0,
            "completion_date": "2024-01-01"
        }

        response = client.put(f"/api/cme-activities/{fake_id}", json=update_data, headers=auth_headers)

        assert response.status_code == 404

    def test_update_cme_activity_unauthorized(self, client, auth_headers, sample_admin, db_session):
        """Test that users cannot update other users' CME activities."""
        from app.models.cme_activity import CMEActivity

        activity = CMEActivity(
            user_id=sample_admin.id,
            title="Admin Course",
            provider="Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)
        db_session.commit()

        update_data = {
            "title": "Hacked",
            "provider": "Provider",
            "activity_type": "Course",
            "category": "General",
            "credits": 2.0,
            "completion_date": "2024-01-01"
        }

        response = client.put(f"/api/cme-activities/{activity.id}", json=update_data, headers=auth_headers)

        assert response.status_code == 403

    def test_delete_cme_activity(self, client, auth_headers, sample_user, db_session):
        """Test deleting a CME activity."""
        from app.models.cme_activity import CMEActivity

        activity = CMEActivity(
            user_id=sample_user.id,
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)
        db_session.commit()

        activity_id = activity.id

        response = client.delete(f"/api/cme-activities/{activity_id}", headers=auth_headers)

        assert response.status_code == 204

        # Verify activity is deleted
        deleted = db_session.query(CMEActivity).filter_by(id=activity_id).first()
        assert deleted is None

    def test_delete_cme_activity_not_found(self, client, auth_headers):
        """Test deleting a CME activity that doesn't exist."""
        fake_id = "00000000-0000-0000-0000-000000000000"

        response = client.delete(f"/api/cme-activities/{fake_id}", headers=auth_headers)

        assert response.status_code == 404

    def test_delete_cme_activity_unauthorized(self, client, auth_headers, sample_admin, db_session):
        """Test that users cannot delete other users' CME activities."""
        from app.models.cme_activity import CMEActivity

        activity = CMEActivity(
            user_id=sample_admin.id,
            title="Admin Course",
            provider="Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)
        db_session.commit()

        response = client.delete(f"/api/cme-activities/{activity.id}", headers=auth_headers)

        assert response.status_code == 403

    def test_get_cme_activities_requires_authentication(self, client):
        """Test that endpoints require authentication."""
        response = client.get("/api/cme-activities")

        assert response.status_code == 403

    def test_create_cme_activity_requires_authentication(self, client):
        """Test that creating CME activity requires authentication."""
        activity_data = {
            "title": "Test Course",
            "provider": "Test Provider",
            "activity_type": "Course",
            "category": "General",
            "credits": 2.0,
            "completion_date": "2024-01-01",
        }

        response = client.post("/api/cme-activities", json=activity_data)

        assert response.status_code == 403

    def test_get_cme_activities_by_state(self, client, auth_headers, sample_user, db_session):
        """Test filtering CME activities by state."""
        from app.models.cme_activity import CMEActivity

        # Create activities for different states
        activity_tx = CMEActivity(
            user_id=sample_user.id,
            title="Texas Course",
            provider="Provider",
            activity_type="Course",
            category="Ethics",
            credits=2.0,
            completion_date=date(2024, 1, 1),
            state="TX",
        )
        activity_ca = CMEActivity(
            user_id=sample_user.id,
            title="California Course",
            provider="Provider",
            activity_type="Course",
            category="General",
            credits=3.0,
            completion_date=date(2024, 2, 1),
            state="CA",
        )
        activity_general = CMEActivity(
            user_id=sample_user.id,
            title="General Course",
            provider="Provider",
            activity_type="Course",
            category="General",
            credits=1.0,
            completion_date=date(2024, 3, 1),
        )
        db_session.add_all([activity_tx, activity_ca, activity_general])
        db_session.commit()

        response = client.get("/api/cme-activities?state=TX", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["state"] == "TX"

    def test_full_cme_activity_crud_flow(self, client, auth_headers):
        """Test complete CRUD flow for CME activities."""
        # Create
        activity_data = {
            "title": "Test Course",
            "provider": "Test Provider",
            "activity_type": "Course",
            "category": "General",
            "credits": 2.0,
            "completion_date": "2024-01-01",
        }
        create_response = client.post("/api/cme-activities", json=activity_data, headers=auth_headers)
        assert create_response.status_code == 201
        activity_id = create_response.json()["id"]

        # Read
        get_response = client.get(f"/api/cme-activities/{activity_id}", headers=auth_headers)
        assert get_response.status_code == 200

        # Update
        update_data = activity_data.copy()
        update_data["credits"] = 3.0
        update_response = client.put(f"/api/cme-activities/{activity_id}", json=update_data, headers=auth_headers)
        assert update_response.status_code == 200
        assert update_response.json()["credits"] == 3.0

        # Delete
        delete_response = client.delete(f"/api/cme-activities/{activity_id}", headers=auth_headers)
        assert delete_response.status_code == 204
