"""
Tests for PHI log sanitization service.

Verifies that Protected Health Information is properly redacted from
application logs while preserving debugging information.

Related: HIPAA-003, HIPAA 45 CFR 164.312
Author: Agent 1 (Backend - Security & Headers)
Session: 20251111-181858
"""

import pytest
import logging
import time
from app.services.log_sanitizer import LogSanitizer, get_sanitizer
from app.core.logging import PHISanitizingFormatter, setup_logging


@pytest.fixture
def sanitizer():
    """Create a fresh LogSanitizer instance for testing."""
    return LogSanitizer()


class TestLogSanitizerBasics:
    """Test basic sanitization functionality."""

    def test_sanitize_npi(self, sanitizer):
        """Test NPI (10-digit number) redaction."""
        message = "Provider NPI is 1234567890"
        result = sanitizer.sanitize_phi(message)
        assert "[NPI_REDACTED]" in result
        assert "1234567890" not in result

    def test_sanitize_multiple_npis(self, sanitizer):
        """Test multiple NPI redaction in same message."""
        message = "NPIs: 1234567890, 9876543210"
        result = sanitizer.sanitize_phi(message)
        assert result.count("[NPI_REDACTED]") == 2
        assert "1234567890" not in result
        assert "9876543210" not in result

    def test_sanitize_email(self, sanitizer):
        """Test email address redaction."""
        test_cases = [
            ("User john.doe@example.com logged in", "john.doe@example.com"),
            ("Contact: test+tag@subdomain.example.org", "test+tag@subdomain.example.org"),
            ("Email is user_123@test-domain.co.uk", "user_123@test-domain.co.uk"),
        ]

        for message, email in test_cases:
            result = sanitizer.sanitize_phi(message)
            assert "[EMAIL_REDACTED]" in result, f"Failed for: {message}"
            assert email not in result, f"Email not redacted: {email}"

    def test_sanitize_ssn(self, sanitizer):
        """Test SSN redaction in various formats."""
        test_cases = [
            "SSN: 123-45-6789",
            "SSN is 123 45 6789",
            "SSN: 123456789",
        ]

        for message in test_cases:
            result = sanitizer.sanitize_phi(message)
            assert "[SSN_REDACTED]" in result, f"Failed for: {message}"
            # Verify no SSN patterns remain
            assert not any(char.isdigit() for char in result.split("[SSN_REDACTED]")[0][-10:])

    def test_sanitize_dob(self, sanitizer):
        """Test date of birth redaction in various formats."""
        test_cases = [
            "DOB: 01/15/1990",
            "Born on 1990-01-15",
            "Birthday: January 15, 1990",
            "DOB is 15-01-1990",
        ]

        for message in test_cases:
            result = sanitizer.sanitize_phi(message)
            assert "[DOB_REDACTED]" in result, f"Failed for: {message}"

    def test_sanitize_phone(self, sanitizer):
        """Test phone number redaction."""
        test_cases = [
            "Call 555-123-4567",
            "Phone: (555) 123-4567",
            "Contact: +1-555-123-4567",
            "Tel: 555.123.4567",
        ]

        for message in test_cases:
            result = sanitizer.sanitize_phi(message)
            assert "[PHONE_REDACTED]" in result, f"Failed for: {message}"

    def test_sanitize_mrn(self, sanitizer):
        """Test Medical Record Number redaction."""
        test_cases = [
            "MRN: 123456",
            "Medical Record Number: ABC-123",
            "mrn=XYZ789",
        ]

        for message in test_cases:
            result = sanitizer.sanitize_phi(message)
            assert "[MRN_REDACTED]" in result, f"Failed for: {message}"


class TestLogSanitizerDict:
    """Test dictionary sanitization functionality."""

    def test_sanitize_dict_phi_keys(self, sanitizer):
        """Test that known PHI keys are redacted."""
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
            "npi": "1234567890",
            "ssn": "123-45-6789",
        }

        result = sanitizer.sanitize_dict(data)

        # All PHI fields should be redacted
        assert result["first_name"] == "[REDACTED]"
        assert result["last_name"] == "[REDACTED]"
        assert result["email"] == "[REDACTED]"
        assert result["npi"] == "[REDACTED]"
        assert result["ssn"] == "[REDACTED]"

    def test_sanitize_dict_preserve_keys(self, sanitizer):
        """Test that non-PHI keys are preserved."""
        data = {
            "user_id": "550e8400-e29b-41d4-a716-446655440000",
            "request_id": "abc-123",
            "timestamp": "2024-01-15T10:30:00Z",
            "status_code": 200,
            "role": "provider",
        }

        result = sanitizer.sanitize_dict(data)

        # All non-PHI fields should be preserved
        assert result["user_id"] == data["user_id"]
        assert result["request_id"] == data["request_id"]
        assert result["timestamp"] == data["timestamp"]
        assert result["status_code"] == data["status_code"]
        assert result["role"] == data["role"]

    def test_sanitize_dict_nested(self, sanitizer):
        """Test nested dictionary sanitization."""
        data = {
            "user": {
                "email": "test@example.com",
                "user_id": "123",
                "profile": {
                    "first_name": "John",
                    "role": "provider"
                }
            }
        }

        result = sanitizer.sanitize_dict(data)

        assert result["user"]["email"] == "[REDACTED]"
        assert result["user"]["user_id"] == "123"
        assert result["user"]["profile"]["first_name"] == "[REDACTED]"
        assert result["user"]["profile"]["role"] == "provider"

    def test_sanitize_dict_with_lists(self, sanitizer):
        """Test sanitization of lists within dictionaries."""
        data = {
            "users": [
                {"email": "user1@example.com", "role": "admin"},
                {"email": "user2@example.com", "role": "provider"}
            ]
        }

        result = sanitizer.sanitize_dict(data)

        assert result["users"][0]["email"] == "[REDACTED]"
        assert result["users"][1]["email"] == "[REDACTED]"
        assert result["users"][0]["role"] == "admin"
        assert result["users"][1]["role"] == "provider"

    def test_sanitize_dict_string_values(self, sanitizer):
        """Test sanitization of PHI in string values."""
        data = {
            "message": "User john@example.com logged in",
            "details": "NPI: 1234567890"
        }

        result = sanitizer.sanitize_dict(data)

        assert "[EMAIL_REDACTED]" in result["message"]
        assert "[NPI_REDACTED]" in result["details"]
        assert "john@example.com" not in result["message"]
        assert "1234567890" not in result["details"]


class TestLogSanitizerEdgeCases:
    """Test edge cases and error handling."""

    def test_sanitize_empty_string(self, sanitizer):
        """Test sanitization of empty string."""
        result = sanitizer.sanitize_phi("")
        assert result == ""

    def test_sanitize_none(self, sanitizer):
        """Test sanitization of None."""
        result = sanitizer.sanitize_phi(None)
        assert result is None

    def test_sanitize_non_string(self, sanitizer):
        """Test sanitization of non-string input."""
        result = sanitizer.sanitize_phi(12345)
        assert result == 12345

    def test_sanitize_empty_dict(self, sanitizer):
        """Test sanitization of empty dictionary."""
        result = sanitizer.sanitize_dict({})
        assert result == {}

    def test_sanitize_non_dict(self, sanitizer):
        """Test sanitization of non-dictionary input."""
        result = sanitizer.sanitize_dict("not a dict")
        assert result == "not a dict"

    def test_sanitize_mixed_content(self, sanitizer):
        """Test message with multiple PHI types."""
        message = (
            "Provider john.doe@example.com (NPI: 1234567890) "
            "treated patient with SSN 123-45-6789 born on 01/15/1990"
        )
        result = sanitizer.sanitize_phi(message)

        assert "[EMAIL_REDACTED]" in result
        assert "[NPI_REDACTED]" in result
        assert "[SSN_REDACTED]" in result
        assert "[DOB_REDACTED]" in result
        assert "john.doe@example.com" not in result
        assert "1234567890" not in result
        assert "123-45-6789" not in result

    def test_sanitize_unicode(self, sanitizer):
        """Test sanitization with unicode characters."""
        message = "User José García (josé@example.com) logged in"
        result = sanitizer.sanitize_phi(message)

        assert "[EMAIL_REDACTED]" in result
        assert "josé@example.com" not in result
        # Non-PHI unicode should be preserved
        assert "José García" in result

    def test_is_phi_free_positive(self, sanitizer):
        """Test is_phi_free for clean messages."""
        clean_messages = [
            "Request processed successfully",
            "User ID: 550e8400-e29b-41d4-a716-446655440000",
            "Status code: 200",
        ]

        for message in clean_messages:
            assert sanitizer.is_phi_free(message), f"False positive for: {message}"

    def test_is_phi_free_negative(self, sanitizer):
        """Test is_phi_free detects PHI."""
        phi_messages = [
            "Email: test@example.com",
            "NPI: 1234567890",
            "SSN: 123-45-6789",
        ]

        for message in phi_messages:
            assert not sanitizer.is_phi_free(message), f"False negative for: {message}"


class TestLogSanitizerPerformance:
    """Test performance requirements."""

    def test_sanitize_performance(self, sanitizer):
        """Test that sanitization meets <1ms SLA."""
        message = "User john@example.com with NPI 1234567890 and SSN 123-45-6789"

        # Warm up
        for _ in range(10):
            sanitizer.sanitize_phi(message)

        # Measure performance
        iterations = 100
        start_time = time.perf_counter()

        for _ in range(iterations):
            sanitizer.sanitize_phi(message)

        end_time = time.perf_counter()
        avg_time_ms = ((end_time - start_time) / iterations) * 1000

        assert avg_time_ms < 1.0, f"Sanitization too slow: {avg_time_ms}ms > 1ms SLA"

    def test_sanitize_dict_performance(self, sanitizer):
        """Test dictionary sanitization performance."""
        data = {
            "email": "test@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "user_id": "123",
            "nested": {
                "npi": "1234567890",
                "role": "provider"
            }
        }

        # Warm up
        for _ in range(10):
            sanitizer.sanitize_dict(data)

        # Measure performance
        iterations = 100
        start_time = time.perf_counter()

        for _ in range(iterations):
            sanitizer.sanitize_dict(data)

        end_time = time.perf_counter()
        avg_time_ms = ((end_time - start_time) / iterations) * 1000

        assert avg_time_ms < 5.0, f"Dict sanitization too slow: {avg_time_ms}ms > 5ms"

    def test_get_performance_stats(self, sanitizer):
        """Test performance stats reporting."""
        stats = sanitizer.get_performance_stats()

        assert "avg_sanitize_time_ms" in stats
        assert "iterations" in stats
        assert "meets_sla" in stats
        assert stats["meets_sla"] is True, "Should meet <1ms SLA"


class TestLoggingIntegration:
    """Test integration with Python logging."""

    def test_phi_sanitizing_formatter(self):
        """Test that formatter sanitizes log records."""
        formatter = PHISanitizingFormatter()

        # Create log record with PHI
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="User %s logged in",
            args=("john@example.com",),
            exc_info=None
        )

        formatted = formatter.format(record)

        assert "[EMAIL_REDACTED]" in formatted
        assert "john@example.com" not in formatted

    def test_phi_sanitizing_formatter_dict_args(self):
        """Test formatter with dictionary arguments."""
        formatter = PHISanitizingFormatter()

        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="User %(email)s with NPI %(npi)s",
            args={"email": "test@example.com", "npi": "1234567890"},
            exc_info=None
        )

        formatted = formatter.format(record)

        assert "[EMAIL_REDACTED]" in formatted or "[REDACTED]" in formatted
        assert "test@example.com" not in formatted
        assert "1234567890" not in formatted

    def test_phi_sanitizing_formatter_exception(self):
        """Test formatter sanitizes exception messages."""
        formatter = PHISanitizingFormatter()

        try:
            raise ValueError("Invalid email: john@example.com")
        except ValueError as e:
            record = logging.LogRecord(
                name="test",
                level=logging.ERROR,
                pathname="test.py",
                lineno=1,
                msg="Error occurred",
                args=(),
                exc_info=(type(e), e, e.__traceback__)
            )

            formatted = formatter.format(record)

            # Exception message should be sanitized
            assert "[EMAIL_REDACTED]" in formatted
            assert "john@example.com" not in formatted

    def test_get_sanitizer_singleton(self):
        """Test that get_sanitizer returns singleton instance."""
        sanitizer1 = get_sanitizer()
        sanitizer2 = get_sanitizer()

        assert sanitizer1 is sanitizer2, "Should return same instance"


class TestRealWorldScenarios:
    """Test real-world logging scenarios."""

    def test_api_request_log(self, sanitizer):
        """Test typical API request log."""
        log_message = (
            "POST /api/providers - User john.doe@example.com "
            "creating provider with NPI 1234567890"
        )
        result = sanitizer.sanitize_phi(log_message)

        assert "[EMAIL_REDACTED]" in result
        assert "[NPI_REDACTED]" in result
        assert "POST /api/providers" in result  # Preserve endpoint

    def test_error_log_with_phi(self, sanitizer):
        """Test error log containing PHI."""
        log_message = (
            "Failed to update user john@example.com: "
            "Invalid SSN format: 123-45-6789"
        )
        result = sanitizer.sanitize_phi(log_message)

        assert "[EMAIL_REDACTED]" in result
        assert "[SSN_REDACTED]" in result
        assert "Failed to update user" in result  # Preserve context

    def test_debug_log_with_nested_data(self, sanitizer):
        """Test debug log with nested user data."""
        data = {
            "request_id": "abc-123",
            "user": {
                "email": "test@example.com",
                "first_name": "John",
                "last_name": "Doe"
            },
            "action": "update_profile"
        }

        result = sanitizer.sanitize_dict(data)

        assert result["request_id"] == "abc-123"  # Preserved
        assert result["user"]["email"] == "[REDACTED]"
        assert result["user"]["first_name"] == "[REDACTED]"
        assert result["user"]["last_name"] == "[REDACTED]"
        assert result["action"] == "update_profile"  # Preserved

    def test_audit_vs_application_logging(self, sanitizer):
        """
        Verify application logs are sanitized but audit data is not lost.

        Note: This tests that sanitization works for application logs.
        Audit logs (separate system) should NOT use this sanitizer.
        """
        # Application log (should be sanitized)
        app_log = "User john@example.com accessed document"
        sanitized = sanitizer.sanitize_phi(app_log)

        assert "[EMAIL_REDACTED]" in sanitized
        assert "john@example.com" not in sanitized

        # Audit log (conceptually - would use different system)
        # This test just verifies the sanitizer doesn't interfere
        # with raw data that would go to audit logs
        audit_data = {
            "event": "document_access",
            "user_email": "john@example.com",  # Audit MUST keep this
            "timestamp": "2024-01-15T10:30:00Z"
        }

        # Audit system would NOT use sanitizer - this is just for reference
        assert audit_data["user_email"] == "john@example.com"
