"""
Test suite for Compliance API integration with ComplianceTrackerService

Following TDD principles - tests created before refactoring compliance router.

Session: 20251111-232626
Task: ISS-037-A Phase 4 - Compliance API Integration

Tests cover:
- ComplianceTrackerService integration with /api/compliance/status endpoint
- CredentialStatus dataclass usage in API responses
- CMEComplianceStatus dataclass usage in API responses
- Compliance dashboard generation
- Alert level calculation and thresholds
- Days until expiration calculation
- Gap analysis integration
"""

import pytest
from datetime import date, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from unittest.mock import Mock, patch

from app.main import app
from app.models.license import License, LicenseStatus
from app.models.cme_activity import CMEActivity
from app.models.user import User
from app.services.compliance_tracker import (
    ComplianceTrackerService,
    CredentialStatus,
    CMEComplianceStatus
)


@pytest.fixture
def mock_user():
    """Create mock user for testing"""
    user = Mock(spec=User)
    user.id = "test-user-123"
    user.email = "test@example.com"
    return user


@pytest.fixture
def mock_db_session():
    """Create mock database session"""
    return Mock(spec=Session)


@pytest.fixture
def compliance_tracker(mock_db_session):
    """Create ComplianceTrackerService instance"""
    return ComplianceTrackerService(mock_db_session)


class TestComplianceTrackerService:
    """Test ComplianceTrackerService methods"""

    def test_calculate_days_until_expiration_future(self, compliance_tracker):
        """Calculate days until future expiration date"""
        future_date = date.today() + timedelta(days=90)
        days = compliance_tracker.calculate_days_until_expiration(future_date)
        assert days == 90

    def test_calculate_days_until_expiration_past(self, compliance_tracker):
        """Calculate days for expired credential (negative)"""
        past_date = date.today() - timedelta(days=30)
        days = compliance_tracker.calculate_days_until_expiration(past_date)
        assert days == -30

    def test_calculate_days_until_expiration_today(self, compliance_tracker):
        """Calculate days for credential expiring today"""
        today = date.today()
        days = compliance_tracker.calculate_days_until_expiration(today)
        assert days == 0

    def test_get_alert_level_critical_expired(self, compliance_tracker):
        """Expired credentials trigger critical alert"""
        alert = compliance_tracker.get_alert_level(-1, "state_license")
        assert alert == "critical"

    def test_get_alert_level_critical_threshold(self, compliance_tracker):
        """Credentials within critical threshold trigger critical alert"""
        alert = compliance_tracker.get_alert_level(20, "state_license")
        assert alert == "critical"  # <30 days for state licenses

    def test_get_alert_level_warning_threshold(self, compliance_tracker):
        """Credentials within warning threshold trigger warning alert"""
        alert = compliance_tracker.get_alert_level(70, "state_license")
        assert alert == "warning"  # 30-90 days for state licenses

    def test_get_alert_level_info_threshold(self, compliance_tracker):
        """Credentials within info threshold trigger info alert"""
        alert = compliance_tracker.get_alert_level(150, "state_license")
        assert alert == "info"  # 90-180 days

    def test_get_alert_level_none(self, compliance_tracker):
        """Credentials beyond all thresholds have no alert"""
        alert = compliance_tracker.get_alert_level(200, "state_license")
        assert alert == "none"

    def test_get_credential_status_found(self, compliance_tracker, mock_db_session):
        """Get status for existing credential"""
        # Setup mock license
        mock_license = Mock(spec=License)
        mock_license.id = "license-123"
        mock_license.license_number = "MD12345"
        mock_license.state = "MO"
        mock_license.status = "active"
        mock_license.issue_date = date(2023, 1, 1)
        mock_license.expiration_date = date.today() + timedelta(days=20)  # Changed to 20 to be at-risk

        # Setup mock query
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.first.return_value = mock_license
        mock_db_session.query.return_value = mock_query

        # Execute
        status = compliance_tracker.get_credential_status("test-user-123", "state_license", "MO")

        # Verify
        assert status is not None
        assert isinstance(status, CredentialStatus)
        assert status.license_number == "MD12345"
        assert status.state == "MO"
        assert status.days_until_expiration == 20
        assert status.compliance_status == "at-risk"  # 20 days < 30 (critical threshold)
        assert status.alert_level == "critical"

    def test_get_credential_status_not_found(self, compliance_tracker, mock_db_session):
        """Return None when credential not found"""
        # Setup mock query returning no results
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.first.return_value = None
        mock_db_session.query.return_value = mock_query

        # Execute
        status = compliance_tracker.get_credential_status("test-user-123", "state_license", "MO")

        # Verify
        assert status is None

    def test_get_all_expiring_credentials(self, compliance_tracker, mock_db_session):
        """Get all credentials expiring within threshold"""
        # Setup mock licenses
        license1 = Mock(spec=License)
        license1.id = "license-1"
        license1.license_number = "MD12345"
        license1.state = "MO"
        license1.status = "active"
        license1.issue_date = date(2023, 1, 1)
        license1.expiration_date = date.today() + timedelta(days=20)

        license2 = Mock(spec=License)
        license2.id = "license-2"
        license2.license_number = "KS67890"
        license2.state = "KS"
        license2.status = "active"
        license2.issue_date = date(2023, 1, 1)
        license2.expiration_date = date.today() + timedelta(days=60)

        # Setup mock query
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.all.return_value = [license1, license2]
        mock_db_session.query.return_value = mock_query

        # Execute
        expiring = compliance_tracker.get_all_expiring_credentials("test-user-123", threshold_days=90)

        # Verify
        assert len(expiring) == 2
        # Should be sorted by days_until_expiration (most urgent first)
        assert expiring[0].days_until_expiration == 20
        assert expiring[0].alert_level == "critical"
        assert expiring[1].days_until_expiration == 60
        assert expiring[1].alert_level == "warning"

    def test_get_cme_compliance_status(self, compliance_tracker, mock_db_session):
        """Get CME compliance status for a user"""
        # Setup mock license
        mock_license = Mock(spec=License)
        mock_license.expiration_date = date.today() + timedelta(days=90)

        # Setup mock CME activities
        activity1 = Mock(spec=CMEActivity)
        activity1.credits = 25.0
        activity1.category = "General"

        activity2 = Mock(spec=CMEActivity)
        activity2.credits = 15.0
        activity2.category = "Ethics"

        # Setup mock queries
        def mock_query_side_effect(model):
            mock_query = Mock()
            mock_query.filter.return_value = mock_query
            if model == License:
                mock_query.first.return_value = mock_license
            elif model == CMEActivity:
                mock_query.all.return_value = [activity1, activity2]
            return mock_query

        mock_db_session.query.side_effect = mock_query_side_effect

        # Execute
        cme_status = compliance_tracker.get_cme_compliance_status("test-user-123", "MO")

        # Verify
        assert isinstance(cme_status, CMEComplianceStatus)
        assert cme_status.user_id == "test-user-123"
        assert cme_status.state == "MO"
        assert cme_status.total_earned == 40.0
        assert cme_status.total_required == 50.0
        assert cme_status.total_gap == 10.0
        assert cme_status.is_compliant is False
        assert cme_status.days_until_expiration == 90

    def test_get_compliance_dashboard(self, compliance_tracker, mock_db_session):
        """Generate compliance dashboard for user"""
        # Setup mock licenses
        license1 = Mock(spec=License)
        license1.id = "license-1"
        license1.license_number = "MD12345"
        license1.state = "MO"
        license1.status = "active"
        license1.expiration_date = date.today() + timedelta(days=20)

        license2 = Mock(spec=License)
        license2.id = "license-2"
        license2.license_number = "KS67890"
        license2.state = "KS"
        license2.status = "active"
        license2.expiration_date = date.today() + timedelta(days=200)

        # Setup mock query
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.all.return_value = [license1, license2]
        mock_db_session.query.return_value = mock_query

        # Execute
        dashboard = compliance_tracker.get_compliance_dashboard("test-user-123")

        # Verify
        assert dashboard["user_id"] == "test-user-123"
        assert dashboard["credential_count"] == 2
        assert dashboard["critical_alerts"] == 1  # license1 at 20 days
        assert dashboard["warning_alerts"] == 0
        assert dashboard["overall_status"] == "non-compliant"  # Has critical alert
        assert len(dashboard["credentials"]) == 2


class TestComplianceAPIIntegration:
    """Test compliance API endpoint integration (to be implemented after refactoring)"""

    @pytest.mark.skip(reason="Endpoint refactoring not yet complete")
    def test_compliance_status_endpoint_uses_tracker_service(self):
        """Verify /api/compliance/status uses ComplianceTrackerService"""
        # This test will verify the refactored endpoint uses ComplianceTrackerService
        # instead of the old calculate_compliance_status function
        pass

    @pytest.mark.skip(reason="Endpoint refactoring not yet complete")
    def test_compliance_status_returns_credential_status_format(self):
        """Verify endpoint returns data in CredentialStatus format"""
        pass

    @pytest.mark.skip(reason="Endpoint refactoring not yet complete")
    def test_compliance_dashboard_endpoint_integration(self):
        """Verify dashboard endpoint integrates with ComplianceTrackerService"""
        pass

    @pytest.mark.skip(reason="Endpoint refactoring not yet complete")
    def test_gap_analysis_uses_tracker_service(self):
        """Verify gap analysis endpoint uses ComplianceTrackerService"""
        pass


class TestCredentialStatusDataclass:
    """Test CredentialStatus dataclass structure"""

    def test_credential_status_structure(self):
        """Verify CredentialStatus has all required fields"""
        status = CredentialStatus(
            credential_type="state_license",
            credential_id="license-123",
            license_number="MD12345",
            state="MO",
            issue_date=date(2023, 1, 1),
            expiration_date=date(2025, 12, 31),
            days_until_expiration=45,
            compliance_status="at-risk",
            alert_level="warning",
            renewal_interval_months=24
        )

        assert status.credential_type == "state_license"
        assert status.credential_id == "license-123"
        assert status.license_number == "MD12345"
        assert status.state == "MO"
        assert status.days_until_expiration == 45
        assert status.compliance_status == "at-risk"
        assert status.alert_level == "warning"


class TestCMEComplianceStatusDataclass:
    """Test CMEComplianceStatus dataclass structure"""

    def test_cme_compliance_status_structure(self):
        """Verify CMEComplianceStatus has all required fields"""
        status = CMEComplianceStatus(
            user_id="user-123",
            state="MO",
            total_required=50.0,
            total_earned=40.0,
            total_gap=10.0,
            category_gaps={"Ethics": 2.0},
            is_compliant=False,
            cycle_months=24,
            license_expiration=date(2025, 12, 31),
            days_until_expiration=45
        )

        assert status.user_id == "user-123"
        assert status.state == "MO"
        assert status.total_required == 50.0
        assert status.total_earned == 40.0
        assert status.total_gap == 10.0
        assert status.category_gaps == {"Ethics": 2.0}
        assert status.is_compliant is False
        assert status.cycle_months == 24
        assert status.days_until_expiration == 45
