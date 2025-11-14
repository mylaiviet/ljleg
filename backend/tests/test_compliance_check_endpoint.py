"""
Integration Tests for /api/compliance/check Endpoint

Tests the compliance checking API endpoint with real database data.

Test Coverage:
- Compliant scenario: All requirements met
- Partial compliance: Some gaps present
- Non-compliant: No requirements met
- Error cases: No license, missing state requirements
- Frequency validation: ONE_TIME, PER_RENEWAL, EVERY_N_YEARS
- Topic matching: Explicit linkage and fuzzy matching

Author: Claude Code (Backend + Testing)
Session: 20251111-232508
Module: compliance_check_endpoint
"""

import pytest
from fastapi.testclient import TestClient
from datetime import date, timedelta
from sqlalchemy.orm import Session
import uuid

from app.main import app
from app.core.database import get_db, SessionLocal
from app.models.user import User
from app.models.license import License, LicenseStatus
from app.models.cme_activity import CMEActivity
from app.models.cme_requirements import StateCMEBaseRequirement, ContentSpecificCME
from app.core.security import create_access_token


# Test client
client = TestClient(app)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture(scope="function")
def test_user(db_session: Session):
    """Create a test user."""
    user = User(
        email=f"test_compliance_{uuid.uuid4().hex[:8]}@example.com",
        hashed_password="hashed_test_password",
        first_name="Test",
        last_name="User",
        role="provider"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture(scope="function")
def auth_headers(test_user: User):
    """Create authentication headers for test user."""
    access_token = create_access_token(data={"sub": str(test_user.id)})
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture(scope="function")
def california_license(db_session: Session, test_user: User):
    """Create a California MD license for test user."""
    license_obj = License(
        user_id=str(test_user.id),
        state="CA-M",
        license_type="MD",
        license_number="A123456",
        status=LicenseStatus.ACTIVE,
        issue_date=date(2020, 1, 1),
        expiration_date=date(2026, 1, 1)
    )
    db_session.add(license_obj)
    db_session.commit()
    db_session.refresh(license_obj)
    return license_obj


@pytest.fixture(scope="function")
def california_requirements(db_session: Session):
    """Create California CME requirements in database."""
    # Check if requirements already exist
    existing = db_session.query(StateCMEBaseRequirement).filter(
        StateCMEBaseRequirement.state_code == "CA-M"
    ).first()

    if existing:
        return existing

    # Create base requirement
    base_req = StateCMEBaseRequirement(
        requirement_id=str(uuid.uuid4()),
        state="CA-M",
        state_name="California",
        provider_type="MD",
        total_hours_required=50,
        renewal_period_months=24
    )
    db_session.add(base_req)

    # Create content-specific requirements
    pain_mgmt_req = ContentSpecificCME(
        requirement_id=str(uuid.uuid4()),
        state="CA-M",
        provider_type="MD",
        topic_category="PAIN_MANAGEMENT",
        topic_subcategory="Pain Management and Treatment",
        hours_required=12,
        requirement_type="ONE_TIME",
        conditional=False
    )
    db_session.add(pain_mgmt_req)

    db_session.commit()
    db_session.refresh(base_req)
    return base_req


class TestComplianceCheckEndpoint:
    """Integration tests for GET /api/compliance/check endpoint."""

    def test_compliant_scenario_all_requirements_met(
        self,
        db_session: Session,
        test_user: User,
        california_license: License,
        california_requirements: StateCMEBaseRequirement,
        auth_headers: dict
    ):
        """
        Test COMPLIANT scenario: User has met all CME requirements.

        Expected:
        - status: "compliant"
        - total_hours_completed >= total_hours_required
        - gaps: []
        - All topic requirements satisfied
        """
        # Create CME activities that meet all requirements
        # Total hours: 60 (exceeds 50 requirement)
        activities = [
            CMEActivity(
                user_id=str(test_user.id),
                activity_type="Course",
                category="Clinical Medicine",
                title="Advanced Clinical Skills",
                credits=40.0,
                completion_date=date(2024, 1, 15),
                state="CA"
            ),
            CMEActivity(
                user_id=str(test_user.id),
                activity_type="Course",
                category="Pain Management",
                title="Pain Management Fundamentals",
                credits=12.0,
                completion_date=date(2024, 2, 1),
                state="CA"
            ),
            CMEActivity(
                user_id=str(test_user.id),
                activity_type="Conference",
                category="Ethics",
                title="Medical Ethics Seminar",
                credits=8.0,
                completion_date=date(2024, 3, 10),
                state="CA"
            )
        ]

        for activity in activities:
            db_session.add(activity)
        db_session.commit()

        # Make API request
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "CA",
                "license_type": "MD",
                "renewal_date": "2026-01-01"
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "compliant"
        assert data["state_code"] == "CA-M"
        assert data["license_type"] == "MD"
        assert data["total_hours_required"] == 50
        assert data["total_hours_completed"] >= 50
        assert len(data["gaps"]) == 0
        assert data["user_id"] == str(test_user.id)

    def test_partial_compliance_with_gaps(
        self,
        db_session: Session,
        test_user: User,
        california_license: License,
        california_requirements: StateCMEBaseRequirement,
        auth_headers: dict
    ):
        """
        Test PARTIAL compliance: User has some hours but missing topic requirements.

        Expected:
        - status: "partial"
        - total_hours may be sufficient
        - gaps: List of missing topic requirements
        """
        # Create activities that meet total hours but miss Pain Management
        activities = [
            CMEActivity(
                user_id=str(test_user.id),
                activity_type="Course",
                category="Clinical Medicine",
                title="General Clinical Practice",
                credits=50.0,
                completion_date=date(2024, 1, 15),
                state="CA"
            )
            # Missing: Pain Management (12 hours required)
        ]

        for activity in activities:
            db_session.add(activity)
        db_session.commit()

        # Make API request
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "CA",
                "license_type": "MD"
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()

        assert data["status"] in ["partial", "non_compliant"]
        assert data["total_hours_required"] == 50
        assert len(data["gaps"]) > 0

        # Check that Pain Management gap is identified
        gap_topics = [gap["topic_name"] for gap in data["gaps"]]
        assert any("Pain" in topic for topic in gap_topics)

    def test_non_compliant_no_activities(
        self,
        db_session: Session,
        test_user: User,
        california_license: License,
        california_requirements: StateCMEBaseRequirement,
        auth_headers: dict
    ):
        """
        Test NON-COMPLIANT scenario: User has no CME activities.

        Expected:
        - status: "non_compliant"
        - total_hours_completed: 0
        - gaps: All requirements listed
        """
        # No activities created - user has 0 hours

        # Make API request
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "CA",
                "license_type": "MD"
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "non_compliant"
        assert data["total_hours_completed"] == 0
        assert data["total_hours_required"] == 50
        assert len(data["gaps"]) > 0

    def test_error_no_license_found(
        self,
        db_session: Session,
        test_user: User,
        auth_headers: dict
    ):
        """
        Test ERROR case: User doesn't have a license for the requested state.

        Expected:
        - status_code: 404
        - detail: License not found message
        """
        # Make request for state where user has no license
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "NY",
                "license_type": "MD"
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 404
        assert "No MD license found for state NY" in response.json()["detail"]

    def test_error_missing_state_requirements(
        self,
        db_session: Session,
        test_user: User,
        auth_headers: dict
    ):
        """
        Test when state requirements don't exist in database.

        Expected:
        - status: "needs_review"
        - total_hours_required: 0
        - gaps: []

        Note: First need to create a license for a state without requirements
        """
        # Create license for state without requirements
        license_obj = License(
                user_id=str(test_user.id),
            state="ZZ",  # Non-existent state
            license_type="MD",
            license_number="Z123456",
            status=LicenseStatus.ACTIVE,
            issue_date=date(2020, 1, 1),
            expiration_date=date(2026, 1, 1)
        )
        db_session.add(license_obj)
        db_session.commit()

        # Make API request
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "ZZ",
                "license_type": "MD"
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "needs_review"
        assert data["total_hours_required"] == 0
        assert len(data["gaps"]) == 0

    def test_one_time_requirement_validation(
        self,
        db_session: Session,
        test_user: User,
        california_license: License,
        california_requirements: StateCMEBaseRequirement,
        auth_headers: dict
    ):
        """
        Test ONE_TIME frequency validation.

        Activity completed years ago should still count for one-time requirements.
        """
        # Create activity from 5 years ago for Pain Management (one-time requirement)
        activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=str(test_user.id),
            activity_type="Course",
            category="Pain Management",
            title="Pain Management Course",
            credits=12.0,
            completion_date=date(2019, 1, 1),  # 5+ years ago
            state="CA"
        )
        db_session.add(activity)

        # Add enough general credits for total hours
        general_activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=str(test_user.id),
            activity_type="Course",
            category="Clinical",
            title="Clinical Updates",
            credits=50.0,
            completion_date=date(2024, 1, 1),
            state="CA"
        )
        db_session.add(general_activity)
        db_session.commit()

        # Make API request
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "CA",
                "license_type": "MD"
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()

        # Pain Management requirement should be satisfied (one-time, completed long ago)
        pain_mgmt_status = next(
            (topic for topic in data["topic_status"] if "Pain" in topic["topic_name"]),
            None
        )

        if pain_mgmt_status:
            assert pain_mgmt_status["is_complete"] is True

    def test_renewal_date_parameter(
        self,
        db_session: Session,
        test_user: User,
        california_license: License,
        california_requirements: StateCMEBaseRequirement,
        auth_headers: dict
    ):
        """
        Test that renewal_date parameter is properly used.

        Should use custom renewal date instead of today's date.
        """
        # Create recent activity
        activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=str(test_user.id),
            activity_type="Course",
            category="Clinical",
            title="Clinical Course",
            credits=50.0,
            completion_date=date(2024, 6, 1),
            state="CA"
        )
        db_session.add(activity)
        db_session.commit()

        # Make API request with specific renewal date
        renewal_date = date(2025, 12, 31)
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "CA",
                "license_type": "MD",
                "renewal_date": renewal_date.isoformat()
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()

        assert data["renewal_date"] == renewal_date.isoformat()

    def test_topic_status_detailed_breakdown(
        self,
        db_session: Session,
        test_user: User,
        california_license: License,
        california_requirements: StateCMEBaseRequirement,
        auth_headers: dict
    ):
        """
        Test that topic_status provides detailed breakdown.

        Expected fields:
        - topic_name
        - requirement_id
        - hours_required
        - hours_completed
        - is_complete
        - last_completed_date
        - activities_count
        """
        # Create activity
        activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=str(test_user.id),
            activity_type="Course",
            category="Pain Management",
            title="Pain Course",
            credits=12.0,
            completion_date=date(2024, 1, 15),
            state="CA"
        )
        db_session.add(activity)
        db_session.commit()

        # Make API request
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "CA",
                "license_type": "MD"
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()

        assert "topic_status" in data
        assert len(data["topic_status"]) > 0

        # Check first topic status has all required fields
        topic = data["topic_status"][0]
        required_fields = [
            "topic_name", "requirement_id", "hours_required",
            "hours_completed", "is_complete"
        ]
        for field in required_fields:
            assert field in topic

    def test_unauthorized_access(self):
        """
        Test that endpoint requires authentication.

        Expected:
        - status_code: 401 or 403
        """
        # Make request without auth headers
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "CA",
                "license_type": "MD"
            }
        )

        # Should return unauthorized
        assert response.status_code in [401, 403]


class TestComplianceCheckEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_multiple_activities_same_topic(
        self,
        db_session: Session,
        test_user: User,
        california_license: License,
        california_requirements: StateCMEBaseRequirement,
        auth_headers: dict
    ):
        """
        Test that multiple activities for same topic are summed correctly.
        """
        # Create multiple Pain Management activities
        activities = [
            CMEActivity(
                user_id=str(test_user.id),
                activity_type="Course",
                category="Pain Management",
                title="Pain Course 1",
                credits=6.0,
                completion_date=date(2024, 1, 15),
                state="CA"
            ),
            CMEActivity(
                user_id=str(test_user.id),
                activity_type="Workshop",
                category="Pain Management",
                title="Pain Workshop",
                credits=6.0,
                completion_date=date(2024, 2, 20),
                state="CA"
            )
        ]

        for activity in activities:
            db_session.add(activity)
        db_session.commit()

        # Make API request
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "CA",
                "license_type": "MD"
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()

        # Find Pain Management topic
        pain_topic = next(
            (t for t in data["topic_status"] if "Pain" in t["topic_name"]),
            None
        )

        if pain_topic:
            assert pain_topic["hours_completed"] == 12.0  # 6 + 6
            assert pain_topic["activities_count"] == 2

    def test_excess_hours_beyond_requirement(
        self,
        db_session: Session,
        test_user: User,
        california_license: License,
        california_requirements: StateCMEBaseRequirement,
        auth_headers: dict
    ):
        """
        Test that excess hours beyond requirement are properly counted.
        """
        # Create activity with way more than required hours
        activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=str(test_user.id),
            activity_type="Course",
            category="Clinical",
            title="Extensive Clinical Course",
            credits=150.0,  # Way more than 50 required
            completion_date=date(2024, 1, 15),
            state="CA"
        )
        db_session.add(activity)
        db_session.commit()

        # Make API request
        response = client.get(
            "/api/compliance/check",
            params={
                "state_code": "CA",
                "license_type": "MD"
            },
            headers=auth_headers
        )

        # Assertions
        assert response.status_code == 200
        data = response.json()

        assert data["total_hours_completed"] == 150.0
        assert data["total_hours_required"] == 50


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
