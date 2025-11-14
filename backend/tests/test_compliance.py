"""
Tests for compliance API endpoints.

Tests:
- GET /api/compliance/status - Compliance status endpoint
- GET /api/compliance/gap-analysis - Gap analysis endpoint
- GET /api/compliance/reports/summary - Summary report endpoint
- GET /api/compliance/reports/activities - Activity export endpoint

Author: Claude Code
Module: compliance
"""

import pytest
from datetime import date, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.license import License, LicenseStatus
from app.models.cme_activity import CMEActivity
from app.core.security import create_access_token


# ===== Fixtures =====

@pytest.fixture
def test_user(db_session: Session) -> User:
    """Create a test user."""
    user = User(
        email="compliance.test@example.com",
        npi="1234567890",
        first_name="Test",
        last_name="User",
        hashed_password="dummy_hash"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_user: User) -> dict:
    """Create authentication headers for test user."""
    token = create_access_token({"sub": str(test_user.id)})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def compliant_license(db_session: Session, test_user: User) -> License:
    """Create a compliant license (CA, expires in 1 year, CME complete)."""
    license = License(
        user_id=test_user.id,
        state="CA",
        license_number="CA123456",
        license_type="MD",
        issue_date=date.today() - timedelta(days=365),
        expiration_date=date.today() + timedelta(days=365),
        status=LicenseStatus.ACTIVE,
        renewal_cycle_months=24
    )
    db_session.add(license)
    db_session.commit()
    db_session.refresh(license)

    # Add CME activities to meet CA requirements (50 hours)
    for i in range(5):
        activity = CMEActivity(
            user_id=test_user.id,
            title=f"CA Activity {i+1}",
            provider="Test Provider",
            activity_type="Course",
            category="General CME",
            credits=10.0,
            completion_date=date.today() - timedelta(days=30*(i+1)),
            state="CA"
        )
        db_session.add(activity)

    db_session.commit()
    return license


@pytest.fixture
def at_risk_license(db_session: Session, test_user: User) -> License:
    """Create an at-risk license (TX, expires in 60 days, partial CME)."""
    license = License(
        user_id=test_user.id,
        state="TX",
        license_number="TX789012",
        license_type="MD",
        issue_date=date.today() - timedelta(days=670),
        expiration_date=date.today() + timedelta(days=60),
        status=LicenseStatus.ACTIVE,
        renewal_cycle_months=24
    )
    db_session.add(license)
    db_session.commit()
    db_session.refresh(license)

    # Add only 30 hours (TX requires 48)
    for i in range(3):
        activity = CMEActivity(
            user_id=test_user.id,
            title=f"TX Activity {i+1}",
            provider="Test Provider",
            activity_type="Course",
            category="General CME",
            credits=10.0,
            completion_date=date.today() - timedelta(days=15*(i+1)),
            state="TX"
        )
        db_session.add(activity)

    db_session.commit()
    return license


@pytest.fixture
def expired_license(db_session: Session, test_user: User) -> License:
    """Create an expired license (NY, already expired)."""
    license = License(
        user_id=test_user.id,
        state="NY",
        license_number="NY345678",
        license_type="MD",
        issue_date=date.today() - timedelta(days=800),
        expiration_date=date.today() - timedelta(days=30),
        status=LicenseStatus.EXPIRED,
        renewal_cycle_months=24
    )
    db_session.add(license)
    db_session.commit()
    db_session.refresh(license)
    return license


# ===== GET /api/compliance/status Tests =====

def test_get_compliance_status_no_licenses(client: TestClient, db_session: Session, test_user: User, auth_headers: dict):
    """Test compliance status with no licenses."""
    response = client.get("/api/compliance/status", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    assert data["user_id"] == str(test_user.id)
    assert data["total_licenses"] == 0
    assert data["compliant_count"] == 0
    assert data["at_risk_count"] == 0
    assert data["non_compliant_count"] == 0
    assert data["overall_status"] == "compliant"
    assert data["overall_color"] == "green"
    assert data["states"] == []


def test_get_compliance_status_compliant(
    db_session: Session, test_user: User, compliant_license: License, auth_headers: dict
):
    """Test compliance status with compliant license."""
    response = client.get("/api/compliance/status", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    assert data["total_licenses"] == 1
    assert data["compliant_count"] == 1
    assert data["overall_status"] == "compliant"
    assert data["overall_color"] == "green"

    # Check CA state
    ca_status = data["states"][0]
    assert ca_status["state"] == "CA"
    assert ca_status["compliance_status"] == "compliant"
    assert ca_status["compliance_color"] == "green"
    assert ca_status["total_cme_required"] == 50.0
    assert ca_status["total_cme_earned"] == 50.0
    assert ca_status["cme_percentage"] == 100.0
    assert ca_status["days_until_expiration"] == 365


def test_get_compliance_status_at_risk(
    db_session: Session, test_user: User, at_risk_license: License, auth_headers: dict
):
    """Test compliance status with at-risk license."""
    response = client.get("/api/compliance/status", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    assert data["total_licenses"] == 1
    assert data["at_risk_count"] == 1
    assert data["overall_status"] == "at-risk"
    assert data["overall_color"] == "yellow"

    # Check TX state
    tx_status = data["states"][0]
    assert tx_status["state"] == "TX"
    assert tx_status["compliance_status"] == "non-compliant"  # Expiring soon + incomplete CME
    assert tx_status["compliance_color"] == "red"
    assert tx_status["total_cme_required"] == 48.0
    assert tx_status["total_cme_earned"] == 30.0
    assert tx_status["days_until_expiration"] == 60
    assert len(tx_status["action_items"]) > 0


def test_get_compliance_status_expired(
    db_session: Session, test_user: User, expired_license: License, auth_headers: dict
):
    """Test compliance status with expired license."""
    response = client.get("/api/compliance/status", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    assert data["total_licenses"] == 1
    assert data["at_risk_count"] == 1  # Expired counts as at-risk
    assert data["overall_status"] == "at-risk"

    # Check NY state
    ny_status = data["states"][0]
    assert ny_status["state"] == "NY"
    assert ny_status["compliance_status"] == "expired"
    assert ny_status["compliance_color"] == "red"
    assert ny_status["days_until_expiration"] < 0
    assert any("expired" in item.lower() for item in ny_status["action_items"])


def test_get_compliance_status_multiple_licenses(
    db_session: Session,
    test_user: User,
    compliant_license: License,
    at_risk_license: License,
    auth_headers: dict
):
    """Test compliance status with multiple licenses."""
    response = client.get("/api/compliance/status", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    assert data["total_licenses"] == 2
    assert data["compliant_count"] == 1
    assert data["at_risk_count"] == 0
    assert data["non_compliant_count"] == 1
    assert data["overall_status"] == "non-compliant"  # One non-compliant overrides
    assert data["overall_color"] == "red"

    # Should have both CA and TX
    states = [s["state"] for s in data["states"]]
    assert "CA" in states
    assert "TX" in states


def test_get_compliance_status_unauthenticated(client: TestClient):
    """Test compliance status without authentication."""
    response = client.get("/api/compliance/status")
    assert response.status_code == 401


# ===== GET /api/compliance/gap-analysis Tests =====

def test_get_gap_analysis_no_licenses(client: TestClient, db_session: Session, test_user: User, auth_headers: dict):
    """Test gap analysis with no licenses."""
    response = client.get("/api/compliance/gap-analysis", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    assert data["user_id"] == str(test_user.id)
    assert data["total_licenses"] == 0
    assert data["states"] == []


def test_get_gap_analysis_compliant(
    db_session: Session, test_user: User, compliant_license: License, auth_headers: dict
):
    """Test gap analysis with compliant license."""
    response = client.get("/api/compliance/gap-analysis", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    assert data["total_licenses"] == 1

    # Check CA gap analysis
    ca_gap = data["states"][0]
    assert ca_gap["state"] == "CA"
    assert ca_gap["total_required"] == 50.0
    assert ca_gap["total_earned"] == 50.0
    assert ca_gap["total_remaining"] == 0.0
    assert ca_gap["is_on_track"] is True
    assert ca_gap["urgency_level"] == "low"
    assert len(ca_gap["recommendations"]) > 0


def test_get_gap_analysis_incomplete(
    db_session: Session, test_user: User, at_risk_license: License, auth_headers: dict
):
    """Test gap analysis with incomplete CME."""
    response = client.get("/api/compliance/gap-analysis", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    # Check TX gap analysis
    tx_gap = data["states"][0]
    assert tx_gap["state"] == "TX"
    assert tx_gap["total_required"] == 48.0
    assert tx_gap["total_earned"] == 30.0
    assert tx_gap["total_remaining"] == 18.0
    assert tx_gap["is_on_track"] is False
    assert tx_gap["urgency_level"] == "high"  # Expiring in 60 days with gap
    assert len(tx_gap["recommendations"]) > 0


def test_get_gap_analysis_with_categories(
    db_session: Session, test_user: User, compliant_license: License, auth_headers: dict
):
    """Test gap analysis shows category breakdown."""
    response = client.get("/api/compliance/gap-analysis", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    ca_gap = data["states"][0]

    # CA has mandatory categories (Pain Management, etc.)
    if len(ca_gap["category_gaps"]) > 0:
        for cat_gap in ca_gap["category_gaps"]:
            assert "category" in cat_gap
            assert "required" in cat_gap
            assert "earned" in cat_gap
            assert "remaining" in cat_gap
            assert "is_complete" in cat_gap


def test_get_gap_analysis_urgency_levels(
    db_session: Session, test_user: User, auth_headers: dict
):
    """Test gap analysis urgency calculation."""
    # Create license expiring in 20 days with missing CME
    license = License(
        user_id=test_user.id,
        state="FL",
        license_number="FL111222",
        license_type="MD",
        issue_date=date.today() - timedelta(days=710),
        expiration_date=date.today() + timedelta(days=20),
        status=LicenseStatus.ACTIVE,
        renewal_cycle_months=24
    )
    db_session.add(license)
    db_session.commit()

    response = client.get("/api/compliance/gap-analysis", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    fl_gap = data["states"][0]
    assert fl_gap["urgency_level"] == "critical"  # Expiring soon + incomplete


def test_get_gap_analysis_unauthenticated(client: TestClient):
    """Test gap analysis without authentication."""
    response = client.get("/api/compliance/gap-analysis")
    assert response.status_code == 401


# ===== GET /api/compliance/reports/summary Tests =====

def test_get_compliance_summary_report(
    db_session: Session, test_user: User, compliant_license: License, auth_headers: dict
):
    """Test compliance summary report generation."""
    response = client.get("/api/compliance/reports/summary", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    assert data["user_id"] == str(test_user.id)
    assert data["total_licenses"] == 1
    assert data["compliant_licenses"] == 1
    assert len(data["states"]) == 1
    assert data["states"][0]["state"] == "CA"


def test_get_compliance_summary_report_no_licenses(
    db_session: Session, test_user: User, auth_headers: dict
):
    """Test compliance summary report with no licenses."""
    response = client.get("/api/compliance/reports/summary", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    assert data["total_licenses"] == 0
    assert data["compliant_licenses"] == 0
    assert data["states"] == []


def test_get_compliance_summary_report_unauthenticated(client: TestClient):
    """Test compliance summary report without authentication."""
    response = client.get("/api/compliance/reports/summary")
    assert response.status_code == 401


# ===== GET /api/compliance/reports/activities Tests =====

def test_export_activities_csv(
    db_session: Session, test_user: User, compliant_license: License, auth_headers: dict
):
    """Test CME activities CSV export."""
    response = client.get("/api/compliance/reports/activities", headers=auth_headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert "attachment" in response.headers["content-disposition"]
    assert "cme_activities" in response.headers["content-disposition"]

    # Check CSV content
    csv_content = response.text
    lines = csv_content.strip().split("\n")

    # Should have header + 5 activities
    assert len(lines) == 6

    # Check header
    header = lines[0]
    assert "Completion Date" in header
    assert "Title" in header
    assert "Provider" in header
    assert "Credits" in header

    # Check first data row
    first_row = lines[1]
    assert "CA Activity" in first_row
    assert "Test Provider" in first_row
    assert "10.0" in first_row or "10" in first_row


def test_export_activities_no_activities(
    db_session: Session, test_user: User, auth_headers: dict
):
    """Test CSV export with no activities."""
    response = client.get("/api/compliance/reports/activities", headers=auth_headers)

    assert response.status_code == 200

    csv_content = response.text
    lines = csv_content.strip().split("\n")

    # Should have only header row
    assert len(lines) == 1


def test_export_activities_unauthenticated(client: TestClient):
    """Test activity export without authentication."""
    response = client.get("/api/compliance/reports/activities")
    assert response.status_code == 401


# ===== Edge Cases and Error Handling =====

def test_compliance_with_invalid_state_requirements(
    db_session: Session, test_user: User, auth_headers: dict
):
    """Test compliance handles missing state requirements gracefully."""
    # Create license for state not in requirements file
    license = License(
        user_id=test_user.id,
        state="XX",  # Fake state
        license_number="XX123456",
        license_type="MD",
        issue_date=date.today() - timedelta(days=365),
        expiration_date=date.today() + timedelta(days=365),
        status=LicenseStatus.ACTIVE,
        renewal_cycle_months=24
    )
    db.add(license)
    db.commit()

    response = client.get("/api/compliance/status", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    # Should use default requirements (50 hours)
    xx_status = data["states"][0]
    assert xx_status["state"] == "XX"
    assert xx_status["total_cme_required"] == 50.0


def test_compliance_with_zero_credits(
    db_session: Session, test_user: User, auth_headers: dict
):
    """Test compliance handles zero CME credits."""
    license = License(
        user_id=test_user.id,
        state="CA",
        license_number="CA999888",
        license_type="MD",
        issue_date=date.today() - timedelta(days=365),
        expiration_date=date.today() + timedelta(days=365),
        status=LicenseStatus.ACTIVE,
        renewal_cycle_months=24
    )
    db_session.add(license)
    db_session.commit()

    response = client.get("/api/compliance/status", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    ca_status = data["states"][0]
    assert ca_status["total_cme_earned"] == 0.0
    assert ca_status["cme_percentage"] == 0.0
    assert ca_status["compliance_status"] == "at-risk"


def test_compliance_percentage_over_100(
    db_session: Session, test_user: User, auth_headers: dict
):
    """Test compliance handles CME credits over requirements."""
    license = License(
        user_id=test_user.id,
        state="CA",
        license_number="CA777666",
        license_type="MD",
        issue_date=date.today() - timedelta(days=365),
        expiration_date=date.today() + timedelta(days=365),
        status=LicenseStatus.ACTIVE,
        renewal_cycle_months=24
    )
    db_session.add(license)

    # Add 100 hours (CA requires 50)
    for i in range(10):
        activity = CMEActivity(
            user_id=test_user.id,
            title=f"Extra Activity {i+1}",
            provider="Test Provider",
            activity_type="Course",
            category="General CME",
            credits=10.0,
            completion_date=date.today() - timedelta(days=i*10),
            state="CA"
        )
        db_session.add(activity)

    db_session.commit()

    response = client.get("/api/compliance/status", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()

    ca_status = data["states"][0]
    assert ca_status["total_cme_earned"] == 100.0
    assert ca_status["cme_percentage"] == 200.0
    assert ca_status["compliance_status"] == "compliant"
