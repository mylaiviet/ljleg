"""
Test suite for compliance tracker service

Following TDD principles - tests created before implementation.

Session: 20251111-CSV-PARSER
Task: CSV-005

Tests cover:
- Days until expiration calculation
- Compliance status determination
- Alert threshold triggering
- CME gap analysis
- Renewal interval calculation
"""

import pytest
from datetime import date, datetime, timedelta

from app.config.compliance_rules import (
    get_renewal_interval,
    get_cme_requirements,
    get_alert_threshold,
    calculate_compliance_status,
    get_cme_gap_analysis
)


class TestRenewalIntervals:
    """Test renewal interval configuration"""

    def test_state_license_default_interval(self):
        """State licenses default to 24 months"""
        interval = get_renewal_interval("state_license")
        assert interval == 24

    def test_controlled_substance_interval(self):
        """Controlled substance licenses renew annually"""
        interval = get_renewal_interval("controlled_substance")
        assert interval == 12

    def test_dea_interval(self):
        """DEA licenses renew every 3 years"""
        interval = get_renewal_interval("dea")
        assert interval == 36

    def test_cme_default_interval(self):
        """CME cycles default to 24 months"""
        interval = get_renewal_interval("cme")
        assert interval == 24

    def test_state_specific_override_ny(self):
        """New York has 3-year medical license renewal"""
        interval = get_renewal_interval("state_license", "NY")
        assert interval == 36

    def test_state_specific_override_mo(self):
        """Missouri has 2-year medical license renewal"""
        interval = get_renewal_interval("state_license", "MO")
        assert interval == 24

    def test_dea_ignores_state(self):
        """DEA is federal, state doesn't matter"""
        interval_ca = get_renewal_interval("dea", "CA")
        interval_ny = get_renewal_interval("dea", "NY")
        assert interval_ca == interval_ny == 36


class TestCMERequirements:
    """Test CME requirements configuration"""

    def test_mo_cme_requirements(self):
        """Missouri requires 50 hours with specific breakdowns"""
        req = get_cme_requirements("MO")
        assert req.total_hours == 50.0
        assert req.category_breakdowns["Ethics"] == 2.0
        assert req.category_breakdowns["Pain Management"] == 2.0
        assert req.cycle_months == 24

    def test_ny_cme_requirements(self):
        """New York has 3-year cycle"""
        req = get_cme_requirements("NY")
        assert req.total_hours == 50.0
        assert req.cycle_months == 36  # 3 years

    def test_default_cme_requirements(self):
        """Unknown states get default requirements"""
        req = get_cme_requirements("ZZ")  # Invalid state
        assert req.total_hours == 50.0
        assert req.cycle_months == 24


class TestAlertThresholds:
    """Test alert threshold configuration"""

    def test_critical_threshold_state_license(self):
        """State license critical alert at 30 days"""
        threshold = get_alert_threshold("state_license", "critical")
        assert threshold == 30

    def test_warning_threshold_dea(self):
        """DEA warning alert at 180 days"""
        threshold = get_alert_threshold("dea", "warning")
        assert threshold == 180

    def test_info_threshold_cme(self):
        """CME info alert at 365 days"""
        threshold = get_alert_threshold("cme", "info")
        assert threshold == 365


class TestComplianceStatus:
    """Test compliance status calculation"""

    def test_compliant_status(self):
        """License with >30 days is compliant"""
        status = calculate_compliance_status(90, "state_license")
        assert status == "compliant"

    def test_at_risk_status(self):
        """License with <30 days is at-risk"""
        status = calculate_compliance_status(20, "state_license")
        assert status == "at-risk"

    def test_non_compliant_status(self):
        """Expired license is non-compliant"""
        status = calculate_compliance_status(-5, "state_license")
        assert status == "non-compliant"

    def test_boundary_at_critical_threshold(self):
        """Exactly at threshold is at-risk"""
        status = calculate_compliance_status(30, "state_license")
        assert status == "at-risk"

    def test_dea_longer_critical_period(self):
        """DEA has 60-day critical threshold"""
        status = calculate_compliance_status(50, "dea")
        assert status == "at-risk"  # 50 < 60


class TestCMEGapAnalysis:
    """Test CME gap analysis"""

    def test_compliant_cme_no_gaps(self):
        """Full CME credits with no gaps"""
        analysis = get_cme_gap_analysis(
            earned_credits=50.0,
            state="MO",
            category_credits={
                "General": 44.0,
                "Ethics": 2.0,
                "Pain Management": 2.0,
                "Prescribing Controlled Substances": 2.0
            }
        )
        assert analysis["is_compliant"] is True
        assert analysis["total_gap"] == 0
        assert len(analysis["category_gaps"]) == 0

    def test_total_hours_gap(self):
        """Insufficient total hours"""
        analysis = get_cme_gap_analysis(
            earned_credits=40.0,
            state="MO"
        )
        assert analysis["is_compliant"] is False
        assert analysis["total_gap"] == 10.0

    def test_category_specific_gap(self):
        """Missing ethics credits"""
        analysis = get_cme_gap_analysis(
            earned_credits=50.0,
            state="MO",
            category_credits={
                "General": 49.0,
                "Ethics": 1.0,  # Need 2.0
                "Pain Management": 0.0,  # Need 2.0
                "Prescribing Controlled Substances": 0.0  # Need 2.0
            }
        )
        assert analysis["is_compliant"] is False
        assert analysis["category_gaps"]["Ethics"] == 1.0
        assert analysis["category_gaps"]["Pain Management"] == 2.0
        assert analysis["category_gaps"]["Prescribing Controlled Substances"] == 2.0

    def test_excess_credits_no_penalty(self):
        """Extra credits don't cause issues"""
        analysis = get_cme_gap_analysis(
            earned_credits=60.0,
            state="MO",
            category_credits={
                "General": 54.0,
                "Ethics": 2.0,
                "Pain Management": 2.0,
                "Prescribing Controlled Substances": 2.0
            }
        )
        assert analysis["is_compliant"] is True
        assert analysis["total_gap"] == 0

    def test_no_category_breakdown(self):
        """Gap analysis without category details"""
        analysis = get_cme_gap_analysis(
            earned_credits=45.0,
            state="CA"
        )
        assert analysis["total_gap"] == 5.0
        assert "category_gaps" in analysis


# Integration tests for ComplianiceTracker service
# These will be implemented after service is created

@pytest.mark.skip(reason="Service not yet implemented")
class TestComplianceTrackerService:
    """Tests for ComplianceTrackerService (to be implemented)"""

    def test_calculate_days_until_expiration(self):
        """Calculate days until license expires"""
        pass

    def test_get_license_status(self):
        """Get compliance status for a license"""
        pass

    def test_get_cme_status(self):
        """Get CME compliance status"""
        pass

    def test_get_all_expiring_credentials(self):
        """Get all credentials expiring within threshold"""
        pass

    def test_compliance_dashboard_summary(self):
        """Generate compliance dashboard data"""
        pass
