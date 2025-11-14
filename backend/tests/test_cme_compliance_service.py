"""
Tests for CME Compliance Service - Phase 6.

Following strict TDD principles:
1. Write test FIRST
2. Watch it FAIL
3. Write minimal code to PASS
4. REFACTOR
5. Repeat

Tests validate:
1. Provider license-state CME requirement mapping
2. CME activity credit allocation to requirements
3. Compliance calculation (hours remaining, gaps)
4. Conditional requirement evaluation (DEA, specialty, patient demographics)
5. Deadline and renewal period calculations

Author: Claude Code
Module: tests
Session: Phase 6 - Provider Compliance Tracking
"""

import pytest
from datetime import date, datetime, timedelta
from decimal import Decimal
import uuid

from app.models.user import User, UserRole
from app.models.license import License, LicenseStatus
from app.models.cme_activity import CMEActivity
from app.models.cme_requirements import (
    StateCMEBaseRequirement,
    ContentSpecificCME
)


# ===== Fixtures =====
# Note: db_session fixture is provided by conftest.py (uses PostgreSQL test database)


@pytest.fixture
def sample_user(db_session):
    """Create a sample user (provider)."""
    user = User(
        id=uuid.uuid4(),
        email="provider@test.com",
        hashed_password="$2b$12$test",
        first_name="John",
        last_name="Doe",
        role=UserRole.PROVIDER,
        is_active=True,
        is_verified=True
    )
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def california_license(db_session, sample_user):
    """Create a California medical license."""
    license = License(
        id=uuid.uuid4(),
        user_id=sample_user.id,
        state="CA",
        license_number="A12345",
        license_type="MD",
        issue_date=date(2020, 1, 1),
        expiration_date=date(2026, 1, 1),
        status=LicenseStatus.ACTIVE,
        renewal_cycle_months=24
    )
    db_session.add(license)
    db_session.commit()
    return license


@pytest.fixture
def texas_license(db_session, sample_user):
    """Create a Texas medical license."""
    license = License(
        id=uuid.uuid4(),
        user_id=sample_user.id,
        state="TX",
        license_number="TX67890",
        license_type="MD",
        issue_date=date(2021, 1, 1),
        expiration_date=date(2027, 1, 1),
        status=LicenseStatus.ACTIVE,
        renewal_cycle_months=24
    )
    db_session.add(license)
    db_session.commit()
    return license


@pytest.fixture
def california_base_requirement(db_session):
    """Create California base CME requirement."""
    req = StateCMEBaseRequirement(
        id=uuid.uuid4(),
        state_code='CA-M',
        state_name='California',
        board_type='MEDICAL',
        provider_type='BOTH',
        substantial_cme_required=True,
        cme_equivalent_accepted=False,
        total_hours_required=50,
        renewal_period_months=24,
        hours_per_year_equivalent=Decimal('25.00'),
        min_category1_hours=50,
        category1_percentage=Decimal('100.00'),
        rollover_allowed=False,
        accreditation_required='AMA PRA Category 1',
        effective_date=date(2018, 1, 1),
        last_updated=date.today(),
        statute_citation='Cal. Bus. & Prof. Code § 2190.5',
        notes='All hours must be AMA PRA Category 1.'
    )
    db_session.add(req)
    db_session.commit()
    return req


@pytest.fixture
def california_pain_management_requirement(db_session):
    """Create California pain management content requirement."""
    req = ContentSpecificCME(
        id=uuid.uuid4(),
        requirement_id='CA-PAIN-001',
        state_code='CA-M',
        board_type='MEDICAL',
        provider_type='BOTH',
        topic_category='PAIN_MANAGEMENT',
        topic_subcategory='Pain management and treatment of terminally ill patients',
        hours_required=Decimal('12.00'),
        requirement_type='ONE_TIME',
        frequency_description='One-time requirement',
        conditional=False,
        applies_to_new_licensees=False,
        effective_date=date(2018, 1, 1),
        statute_citation='Cal. Bus. & Prof. Code § 2190.5'
    )
    db_session.add(req)
    db_session.commit()
    return req


@pytest.fixture
def texas_base_requirement(db_session):
    """Create Texas base CME requirement."""
    req = StateCMEBaseRequirement(
        id=uuid.uuid4(),
        state_code='TX',
        state_name='Texas',
        board_type='MEDICAL',
        provider_type='BOTH',
        substantial_cme_required=True,
        cme_equivalent_accepted=False,
        total_hours_required=48,
        renewal_period_months=24,
        hours_per_year_equivalent=Decimal('24.00'),
        min_category1_hours=24,
        category1_percentage=Decimal('50.00'),
        rollover_allowed=True,
        accreditation_required='AMA PRA Category 1 or equivalent',
        effective_date=date(2019, 1, 1),
        last_updated=date.today(),
        statute_citation='22 Tex. Admin. Code § 184.5',
        notes='At least 50% must be Category 1.'
    )
    db_session.add(req)
    db_session.commit()
    return req


@pytest.fixture
def texas_opioid_requirement(db_session):
    """Create Texas opioid prescribing content requirement (conditional on DEA)."""
    req = ContentSpecificCME(
        id=uuid.uuid4(),
        requirement_id='TX-OPIOID-001',
        state_code='TX',
        board_type='MEDICAL',
        provider_type='BOTH',
        topic_category='OPIOID_PRESCRIBING',
        topic_subcategory='Opioid and controlled substance prescribing',
        hours_required=Decimal('2.00'),
        requirement_type='PER_RENEWAL',
        frequency_months=24,
        frequency_description='Every renewal (2 years)',
        conditional=True,
        condition_type='DEA_REGISTRATION',
        condition_description='Required for all providers with DEA registration',
        applies_to_new_licensees=False,
        effective_date=date(2019, 1, 1),
        statute_citation='22 Tex. Admin. Code § 184.5'
    )
    db_session.add(req)
    db_session.commit()
    return req


@pytest.fixture
def sample_cme_activity_pain(db_session, sample_user):
    """Create a sample CME activity for pain management."""
    activity = CMEActivity(
        id=uuid.uuid4(),
        user_id=sample_user.id,
        title="Pain Management Best Practices",
        provider="AMA",
        activity_type="Course",
        category="Pain Management",
        credits=12.0,
        completion_date=date(2024, 6, 15),
        state="CA"
    )
    db_session.add(activity)
    db_session.commit()
    return activity


@pytest.fixture
def sample_cme_activity_general(db_session, sample_user):
    """Create a sample general CME activity."""
    activity = CMEActivity(
        id=uuid.uuid4(),
        user_id=sample_user.id,
        title="Internal Medicine Update",
        provider="ACCME",
        activity_type="Conference",
        category="Clinical",
        credits=20.0,
        completion_date=date(2024, 8, 1),
        state="CA"
    )
    db_session.add(activity)
    db_session.commit()
    return activity


# ===== Test Suite 1: Get Requirements for User's Licenses =====

class TestGetUserRequirements:
    """Test retrieving CME requirements for a user's active licenses."""

    def test_get_requirements_for_single_license(
        self, db_session, sample_user, california_license,
        california_base_requirement, california_pain_management_requirement
    ):
        """
        Test: Get CME requirements for user with one license.

        Given: User has active California MD license
        When: Requesting CME requirements for user
        Then: Should return California requirements (base + content-specific)
        """
        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        requirements = service.get_user_requirements(sample_user.id)

        # Should have requirements for one state
        assert len(requirements) == 1
        assert requirements[0].state_code == "CA-M"
        assert requirements[0].total_hours == 50
        assert requirements[0].renewal_period_months == 24

        # Should include content-specific requirements
        assert len(requirements[0].topics) == 1
        assert requirements[0].topics[0].topic_category == "PAIN_MANAGEMENT"
        assert requirements[0].topics[0].required_hours == 12.0

    def test_get_requirements_for_multiple_licenses(
        self, db_session, sample_user, california_license, texas_license,
        california_base_requirement, california_pain_management_requirement,
        texas_base_requirement, texas_opioid_requirement
    ):
        """
        Test: Get CME requirements for user with multiple licenses.

        Given: User has active licenses in CA and TX
        When: Requesting CME requirements for user
        Then: Should return requirements for both states
        """
        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        requirements = service.get_user_requirements(sample_user.id)

        # Should have requirements for two states
        assert len(requirements) == 2

        state_codes = [req.state_code for req in requirements]
        assert "CA-M" in state_codes
        assert "TX" in state_codes

        # Find CA requirement
        ca_req = next(req for req in requirements if req.state_code == "CA-M")
        assert ca_req.total_hours == 50
        assert len(ca_req.topics) == 1

        # Find TX requirement
        tx_req = next(req for req in requirements if req.state_code == "TX")
        assert tx_req.total_hours == 48
        # TX opioid requirement is conditional on DEA, user doesn't have DEA, so 0 topics
        assert len(tx_req.topics) == 0

    def test_ignore_inactive_licenses(
        self, db_session, sample_user, california_license,
        california_base_requirement
    ):
        """
        Test: Should only return requirements for active licenses.

        Given: User has one active and one expired license
        When: Requesting CME requirements for user
        Then: Should only return requirements for active license
        """
        # Create expired license
        expired_license = License(
            id=uuid.uuid4(),
            user_id=sample_user.id,
            state="TX",
            license_number="TX67890",
            license_type="MD",
            issue_date=date(2015, 1, 1),
            expiration_date=date(2020, 1, 1),
            status=LicenseStatus.EXPIRED,
            renewal_cycle_months=24
        )
        db_session.add(expired_license)
        db_session.commit()

        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        requirements = service.get_user_requirements(sample_user.id)

        # Should only have requirements for active CA license
        assert len(requirements) == 1
        assert requirements[0].state_code == "CA-M"

    def test_no_requirements_for_user_without_licenses(
        self, db_session, sample_user
    ):
        """
        Test: User with no licenses should return empty list.

        Given: User has no licenses
        When: Requesting CME requirements for user
        Then: Should return empty list
        """
        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        requirements = service.get_user_requirements(sample_user.id)

        assert len(requirements) == 0


# ===== Test Suite 2: Calculate Compliance Status =====

class TestCalculateCompliance:
    """Test compliance calculation against state requirements."""

    def test_calculate_compliance_no_activities(
        self, db_session, sample_user, california_license,
        california_base_requirement, california_pain_management_requirement
    ):
        """
        Test: Calculate compliance for user with no CME activities.

        Given: User has CA license but no CME activities
        When: Calculating compliance status
        Then: Should show all hours as remaining/needed
        """
        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        compliance = service.calculate_compliance(
            sample_user.id,
            license_expiration_date=california_license.expiration_date
        )

        # Should have compliance for one state
        assert len(compliance) == 1

        ca_compliance = compliance[0]
        assert ca_compliance.state_code == "CA-M"
        assert ca_compliance.total_hours_required == 50
        assert ca_compliance.total_hours_completed == 0
        assert ca_compliance.total_hours_remaining == 50
        assert ca_compliance.is_compliant == False

        # Should have topic-specific gaps
        assert len(ca_compliance.topic_gaps) == 1
        pain_gap = ca_compliance.topic_gaps[0]
        assert pain_gap.topic_category == "PAIN_MANAGEMENT"
        assert pain_gap.hours_required == 12.0
        assert pain_gap.hours_completed == 0
        assert pain_gap.hours_remaining == 12.0

    def test_calculate_compliance_with_matching_activities(
        self, db_session, sample_user, california_license,
        california_base_requirement, california_pain_management_requirement,
        sample_cme_activity_pain, sample_cme_activity_general
    ):
        """
        Test: Calculate compliance with CME activities that match requirements.

        Given: User has CA license and CME activities (pain + general)
        When: Calculating compliance status
        Then: Should allocate credits correctly and show remaining hours
        """
        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        compliance = service.calculate_compliance(
            sample_user.id,
            license_expiration_date=california_license.expiration_date
        )

        ca_compliance = compliance[0]

        # Total: 12 (pain) + 20 (general) = 32 completed out of 50
        assert ca_compliance.total_hours_completed == 32
        assert ca_compliance.total_hours_remaining == 18
        assert ca_compliance.is_compliant == False  # Still need 18 more

        # Pain management requirement should be satisfied
        pain_gap = next(
            gap for gap in ca_compliance.topic_gaps
            if gap.topic_category == "PAIN_MANAGEMENT"
        )
        assert pain_gap.hours_completed == 12.0
        assert pain_gap.hours_remaining == 0
        assert pain_gap.is_satisfied == True

    def test_calculate_compliance_fully_compliant(
        self, db_session, sample_user, california_license,
        california_base_requirement, california_pain_management_requirement
    ):
        """
        Test: User with all requirements met should show compliant.

        Given: User has completed all required CME hours
        When: Calculating compliance status
        Then: Should show is_compliant = True
        """
        # Add enough CME activities to meet all requirements
        # Pain management: 12 hours
        pain_activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=sample_user.id,
            title="Pain Management Course",
            provider="AMA",
            activity_type="Course",
            category="Pain Management",
            credits=12.0,
            completion_date=date(2024, 1, 15),
            state="CA"
        )
        db_session.add(pain_activity)

        # General CME: 38 more hours (total will be 50)
        general_activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=sample_user.id,
            title="Internal Medicine Conference",
            provider="ACCME",
            activity_type="Conference",
            category="Clinical",
            credits=38.0,
            completion_date=date(2024, 2, 1),
            state="CA"
        )
        db_session.add(general_activity)
        db_session.commit()

        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        compliance = service.calculate_compliance(
            sample_user.id,
            license_expiration_date=california_license.expiration_date
        )

        ca_compliance = compliance[0]

        assert ca_compliance.total_hours_completed == 50
        assert ca_compliance.total_hours_remaining == 0
        assert ca_compliance.is_compliant == True

        # All topic gaps should be satisfied
        for gap in ca_compliance.topic_gaps:
            assert gap.is_satisfied == True

    def test_calculate_compliance_credits_within_renewal_period(
        self, db_session, sample_user, california_license,
        california_base_requirement
    ):
        """
        Test: Only credits within renewal period should count.

        Given: User has CME activities both inside and outside renewal period
        When: Calculating compliance
        Then: Should only count activities within renewal period
        """
        # Renewal period: 2 years before expiration (2024-01-01 to 2026-01-01)
        # Activity within period
        recent_activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=sample_user.id,
            title="Recent Course",
            provider="AMA",
            activity_type="Course",
            category="Clinical",
            credits=20.0,
            completion_date=date(2024, 6, 15),  # Within period
            state="CA"
        )
        db_session.add(recent_activity)

        # Activity outside period (too old)
        old_activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=sample_user.id,
            title="Old Course",
            provider="AMA",
            activity_type="Course",
            category="Clinical",
            credits=30.0,
            completion_date=date(2022, 1, 1),  # Outside period
            state="CA"
        )
        db_session.add(old_activity)
        db_session.commit()

        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        compliance = service.calculate_compliance(
            sample_user.id,
            license_expiration_date=california_license.expiration_date
        )

        ca_compliance = compliance[0]

        # Should only count the 20 credits from recent activity
        assert ca_compliance.total_hours_completed == 20
        assert ca_compliance.total_hours_remaining == 30


# ===== Test Suite 3: Conditional Requirements =====

class TestConditionalRequirements:
    """Test evaluation of conditional requirements (DEA, specialty, patient demographics)."""

    def test_dea_conditional_requirement_with_dea(
        self, db_session, sample_user, texas_license,
        texas_base_requirement, texas_opioid_requirement
    ):
        """
        Test: User with DEA registration should have opioid requirement.

        Given: User has DEA registration in metadata
        When: Getting requirements
        Then: Should include opioid prescribing requirement
        """
        # Add DEA registration to user metadata
        sample_user.user_metadata = {"dea_registration": "AB1234563"}
        db_session.commit()

        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        requirements = service.get_user_requirements(sample_user.id)

        tx_req = requirements[0]

        # Should include opioid requirement because user has DEA
        opioid_topics = [
            topic for topic in tx_req.topics
            if topic.topic_category == "OPIOID_PRESCRIBING"
        ]
        assert len(opioid_topics) == 1
        assert opioid_topics[0].required_hours == 2.0

    def test_dea_conditional_requirement_without_dea(
        self, db_session, sample_user, texas_license,
        texas_base_requirement, texas_opioid_requirement
    ):
        """
        Test: User without DEA registration should NOT have opioid requirement.

        Given: User does NOT have DEA registration
        When: Getting requirements
        Then: Should NOT include opioid prescribing requirement
        """
        # No DEA registration in metadata
        sample_user.user_metadata = {}
        db_session.commit()

        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        requirements = service.get_user_requirements(sample_user.id)

        tx_req = requirements[0]

        # Should NOT include opioid requirement because user has no DEA
        opioid_topics = [
            topic for topic in tx_req.topics
            if topic.topic_category == "OPIOID_PRESCRIBING"
        ]
        assert len(opioid_topics) == 0


# ===== Test Suite 4: Credit Allocation Algorithm =====

class TestCreditAllocation:
    """Test how CME credits are allocated to specific requirements."""

    def test_allocate_topic_specific_credits_first(
        self, db_session, sample_user, california_license,
        california_base_requirement, california_pain_management_requirement
    ):
        """
        Test: Topic-specific credits should be allocated to matching requirements first.

        Given: User has pain management CME and general CME
        When: Allocating credits
        Then: Pain credits should satisfy pain requirement, remainder goes to general
        """
        # 12 hours of pain management (matches specific requirement)
        pain_activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=sample_user.id,
            title="Pain Management",
            provider="AMA",
            activity_type="Course",
            category="Pain Management",
            credits=12.0,
            completion_date=date(2024, 1, 15),
            state="CA"
        )
        db_session.add(pain_activity)
        db_session.commit()

        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        compliance = service.calculate_compliance(
            sample_user.id,
            license_expiration_date=california_license.expiration_date
        )

        ca_compliance = compliance[0]

        # Pain requirement should be fully satisfied
        pain_gap = next(
            gap for gap in ca_compliance.topic_gaps
            if gap.topic_category == "PAIN_MANAGEMENT"
        )
        assert pain_gap.is_satisfied == True
        assert pain_gap.hours_completed == 12.0

    def test_excess_topic_credits_count_toward_general(
        self, db_session, sample_user, california_license,
        california_base_requirement, california_pain_management_requirement
    ):
        """
        Test: Excess topic-specific credits should count toward general requirement.

        Given: User has 20 hours pain management (12 required)
        When: Allocating credits
        Then: 12 hours satisfy pain requirement, 8 hours count toward general total
        """
        # 20 hours of pain management (12 required, 8 excess)
        pain_activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=sample_user.id,
            title="Pain Management Extended",
            provider="AMA",
            activity_type="Course",
            category="Pain Management",
            credits=20.0,
            completion_date=date(2024, 1, 15),
            state="CA"
        )
        db_session.add(pain_activity)
        db_session.commit()

        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        compliance = service.calculate_compliance(
            sample_user.id,
            license_expiration_date=california_license.expiration_date
        )

        ca_compliance = compliance[0]

        # Total should be 20 hours
        assert ca_compliance.total_hours_completed == 20

        # Pain requirement satisfied with 12
        pain_gap = next(
            gap for gap in ca_compliance.topic_gaps
            if gap.topic_category == "PAIN_MANAGEMENT"
        )
        assert pain_gap.hours_completed == 12.0

        # 8 excess hours should count toward general requirement
        # Remaining: 50 total - 20 completed = 30
        assert ca_compliance.total_hours_remaining == 30


# ===== Test Suite 5: Deadline Calculations =====

class TestDeadlineCalculations:
    """Test calculation of renewal deadlines and time remaining."""

    def test_calculate_days_until_renewal(
        self, db_session, sample_user, california_license,
        california_base_requirement
    ):
        """
        Test: Calculate days remaining until license renewal.

        Given: License expires on specific date
        When: Calculating compliance
        Then: Should include days_until_renewal
        """
        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        compliance = service.calculate_compliance(
            sample_user.id,
            license_expiration_date=california_license.expiration_date
        )

        ca_compliance = compliance[0]

        # Calculate expected days
        today = date.today()
        expected_days = (california_license.expiration_date - today).days

        assert ca_compliance.days_until_renewal == expected_days
        assert ca_compliance.renewal_date == california_license.expiration_date

    def test_compliance_status_with_deadline_urgency(
        self, db_session, sample_user, california_license,
        california_base_requirement
    ):
        """
        Test: Compliance status should indicate urgency based on deadline.

        Given: License expires soon with incomplete requirements
        When: Calculating compliance
        Then: Should flag as urgent if within 90 days
        """
        # Set expiration to 60 days from now
        near_expiration = date.today() + timedelta(days=60)
        california_license.expiration_date = near_expiration
        db_session.commit()

        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)
        compliance = service.calculate_compliance(
            sample_user.id,
            license_expiration_date=near_expiration
        )

        ca_compliance = compliance[0]

        assert ca_compliance.days_until_renewal == 60
        assert ca_compliance.is_urgent == True  # Within 90 days
        assert ca_compliance.is_compliant == False  # Not complete


# ===== Test Suite 6: One-Time vs Recurring Requirements =====

class TestOneTimeVsRecurring:
    """Test handling of one-time vs recurring requirements."""

    def test_one_time_requirement_satisfied_across_cycles(
        self, db_session, sample_user, california_license,
        california_base_requirement, california_pain_management_requirement
    ):
        """
        Test: One-time requirement should remain satisfied across renewal cycles.

        Given: User completed one-time pain management requirement in previous cycle
        When: Calculating compliance for new cycle
        Then: One-time requirement should still show as satisfied
        """
        # Complete pain management in previous cycle (3 years ago)
        old_pain_activity = CMEActivity(
            id=uuid.uuid4(),
            user_id=sample_user.id,
            title="Pain Management Course",
            provider="AMA",
            activity_type="Course",
            category="Pain Management",
            credits=12.0,
            completion_date=date(2021, 1, 15),  # 3 years ago
            state="CA"
        )
        db_session.add(old_pain_activity)
        db_session.commit()

        from app.services.cme_compliance_service import CMEComplianceService

        service = CMEComplianceService(db_session)

        # Check if one-time requirement is satisfied regardless of cycle
        is_satisfied = service.check_one_time_requirement_satisfied(
            user_id=sample_user.id,
            state_code="CA-M",
            requirement_id="CA-PAIN-001"
        )

        assert is_satisfied == True


# This file follows TDD: Tests are written FIRST, implementation comes NEXT.
# Run with: pytest tests/test_cme_compliance_service.py -v
