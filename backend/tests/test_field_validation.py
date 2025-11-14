"""
Test suite for field validation rules

Following TDD principles:
1. Write tests first
2. Implement validation logic
3. Ensure tests pass
4. Refactor as needed

Session: 20251111-CSV-PARSER
Task: CSV-004
"""

import pytest
from datetime import date, datetime

from app.config.validation_rules import (
    get_required_fields,
    get_recommended_fields,
    validate_field_format,
    validate_date_logic,
    get_field_confidence_threshold,
    check_field_confidence,
    normalize_field_name
)


class TestRequiredFields:
    """Test required field configuration"""

    def test_state_license_required_fields(self):
        """State licenses must have: license_type, license_number, state, expiration_date, issuing_authority"""
        required = get_required_fields("state_license")
        assert "license_type" in required
        assert "license_number" in required
        assert "state" in required
        assert "expiration_date" in required
        assert "issuing_authority" in required

    def test_controlled_substance_required_fields(self):
        """Controlled substance licenses must have same fields as state_license"""
        required = get_required_fields("controlled_substance")
        assert "license_type" in required
        assert "license_number" in required
        assert "state" in required
        assert "expiration_date" in required
        assert "issuing_authority" in required

    def test_dea_required_fields(self):
        """DEA licenses must have: license_number, expiration_date, issuing_authority, provider_name"""
        required = get_required_fields("dea")
        assert "license_number" in required
        assert "expiration_date" in required
        assert "issuing_authority" in required
        assert "provider_name" in required

    def test_cme_required_fields(self):
        """CME certificates must have: cme_hours, completion_date, issuing_authority"""
        required = get_required_fields("cme")
        assert "cme_hours" in required
        assert "completion_date" in required
        assert "issuing_authority" in required


class TestFieldFormatValidation:
    """Test field format validation"""

    def test_valid_state_code(self):
        """Valid two-letter state codes should pass"""
        is_valid, error = validate_field_format("state", "MO")
        assert is_valid is True
        assert error is None

    def test_invalid_state_code_full_name(self):
        """Full state names should fail"""
        is_valid, error = validate_field_format("state", "Missouri")
        assert is_valid is False
        assert "2-letter state code" in error

    def test_invalid_state_code_lowercase(self):
        """Lowercase state codes should fail"""
        is_valid, error = validate_field_format("state", "mo")
        assert is_valid is False

    def test_valid_date_format(self):
        """YYYY-MM-DD date format should pass"""
        is_valid, error = validate_field_format("expiration_date", "2025-12-31")
        assert is_valid is True
        assert error is None

    def test_invalid_date_format(self):
        """MM/DD/YYYY format should fail"""
        is_valid, error = validate_field_format("issue_date", "12/31/2025")
        assert is_valid is False
        assert "YYYY-MM-DD" in error

    def test_invalid_date_value(self):
        """Invalid date values should fail"""
        is_valid, error = validate_field_format("expiration_date", "2025-13-45")
        assert is_valid is False
        assert "Invalid date" in error

    def test_valid_dea_number(self):
        """Valid DEA number format should pass"""
        is_valid, error = validate_field_format("dea_number", "AB1234567")
        assert is_valid is True

    def test_invalid_dea_number(self):
        """Invalid DEA number format should fail"""
        is_valid, error = validate_field_format("dea_number", "123456789")
        assert is_valid is False
        assert "DEA number" in error

    def test_valid_cme_hours(self):
        """Positive numeric CME hours should pass"""
        is_valid, error = validate_field_format("cme_hours", 15.5)
        assert is_valid is True
        assert error is None

    def test_negative_cme_hours(self):
        """Negative CME hours should fail"""
        is_valid, error = validate_field_format("cme_hours", -5.0)
        assert is_valid is False
        assert "cannot be negative" in error

    def test_excessive_cme_hours(self):
        """Unrealistic CME hours should fail"""
        is_valid, error = validate_field_format("cme_hours", 1000.0)
        assert is_valid is False
        assert "suspiciously high" in error

    def test_non_numeric_cme_hours(self):
        """Non-numeric CME hours should fail"""
        is_valid, error = validate_field_format("cme_hours", "fifteen")
        assert is_valid is False
        assert "must be numeric" in error


class TestDateLogicValidation:
    """Test date logic validation"""

    def test_valid_date_sequence(self):
        """Expiration after issue date should pass"""
        is_valid, error = validate_date_logic("2024-01-01", "2026-01-01")
        assert is_valid is True
        assert error is None

    def test_expiration_before_issue(self):
        """Expiration before issue date should fail"""
        is_valid, error = validate_date_logic("2026-01-01", "2024-01-01")
        assert is_valid is False
        assert "must be after issue date" in error

    def test_same_issue_and_expiration(self):
        """Same issue and expiration date should fail"""
        is_valid, error = validate_date_logic("2024-01-01", "2024-01-01")
        assert is_valid is False

    def test_excessive_validity_period(self):
        """Validity period >10 years should fail"""
        is_valid, error = validate_date_logic("2024-01-01", "2035-01-01")
        assert is_valid is False
        assert "too long" in error

    def test_missing_dates_skips_validation(self):
        """Missing dates should skip validation"""
        is_valid, error = validate_date_logic(None, "2026-01-01")
        assert is_valid is True
        assert error is None


class TestFieldConfidenceThresholds:
    """Test confidence threshold checking"""

    def test_license_number_high_threshold(self):
        """License numbers require high confidence (≥0.85)"""
        threshold = get_field_confidence_threshold("license_number")
        assert threshold == 0.85

    def test_dea_number_very_high_threshold(self):
        """DEA numbers require very high confidence (≥0.90)"""
        threshold = get_field_confidence_threshold("dea_number")
        assert threshold == 0.90

    def test_default_threshold(self):
        """Unknown fields use default threshold (0.70)"""
        threshold = get_field_confidence_threshold("unknown_field")
        assert threshold == 0.70

    def test_confidence_meets_threshold(self):
        """Confidence above threshold should pass"""
        meets, warning = check_field_confidence("license_number", 0.90)
        assert meets is True
        assert warning is None

    def test_confidence_below_threshold(self):
        """Confidence below threshold should fail with warning"""
        meets, warning = check_field_confidence("license_number", 0.70)
        assert meets is False
        assert "too low" in warning
        assert "0.70" in warning
        assert "0.85" in warning


class TestFieldNormalization:
    """Test field name normalization"""

    def test_normalize_credits_to_cme_hours(self):
        """'credits' should normalize to 'cme_hours'"""
        normalized = normalize_field_name("credits")
        assert normalized == "cme_hours"

    def test_normalize_provider_to_issuing_authority(self):
        """'provider' should normalize to 'issuing_authority'"""
        normalized = normalize_field_name("provider")
        assert normalized == "issuing_authority"

    def test_normalize_effective_date_to_issue_date(self):
        """'effective_date' should normalize to 'issue_date'"""
        normalized = normalize_field_name("effective_date")
        assert normalized == "issue_date"

    def test_normalize_registration_number_to_license_number(self):
        """'registration_number' should normalize to 'license_number'"""
        normalized = normalize_field_name("registration_number")
        assert normalized == "license_number"

    def test_no_normalization_for_standard_fields(self):
        """Standard fields should remain unchanged"""
        normalized = normalize_field_name("state")
        assert normalized == "state"


class TestRecommendedFields:
    """Test recommended field configuration"""

    def test_state_license_recommended_fields(self):
        """State licenses should recommend: issue_date, provider_name, renewal_cycle_months"""
        recommended = get_recommended_fields("state_license")
        assert "issue_date" in recommended
        assert "provider_name" in recommended
        assert "renewal_cycle_months" in recommended

    def test_cme_recommended_fields(self):
        """CME certificates should recommend: title, provider, category, activity_type"""
        recommended = get_recommended_fields("cme")
        assert "title" in recommended
        assert "provider" in recommended
        assert "category" in recommended
        assert "activity_type" in recommended
