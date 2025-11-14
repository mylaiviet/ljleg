"""
PHI Sanitization Service for Application Logs.

Redacts Protected Health Information (PHI) from application logs to comply
with HIPAA 45 CFR 164.312 requirements. This ensures PHI does not appear in
debug/info/warning/error logs.

IMPORTANT: This is for APPLICATION logs only, NOT audit logs.
Audit logs MUST contain full PHI for HIPAA compliance tracking.

PHI Patterns Redacted:
- NPI (National Provider Identifier): 10-digit numbers
- Email addresses
- SSN (Social Security Numbers): XXX-XX-XXXX format
- Names: first_name, last_name dictionary keys
- DOB (Date of Birth): Various date patterns

Preserved Information (for debugging):
- Request IDs (UUIDs)
- User IDs (UUIDs)
- Timestamps
- Error codes
- Status codes

Performance Target: <1ms overhead per log entry

Related: HIPAA-003, HIPAA 45 CFR 164.312
Author: Agent 1 (Backend - Security & Headers)
Session: 20251111-181858
"""

import re
from typing import Dict, Any, Optional, Union
import time


class LogSanitizer:
    """
    Service to sanitize PHI from log messages and structured data.

    This class provides methods to redact sensitive health information
    from both string messages and dictionary objects while preserving
    useful debugging information.

    Performance: Optimized with compiled regex patterns for <1ms overhead.

    Usage:
        sanitizer = LogSanitizer()
        clean_message = sanitizer.sanitize_phi("User john@example.com has NPI 1234567890")
        # Returns: "User [EMAIL_REDACTED] has NPI [NPI_REDACTED]"
    """

    # Compiled regex patterns for performance
    # NPI: Exactly 10 digits (National Provider Identifier)
    NPI_PATTERN = re.compile(r'\b\d{10}\b')

    # Email: Standard email pattern (supports unicode characters)
    # Matches emails like: john@example.com, josé@example.com, user+tag@domain.co.uk
    EMAIL_PATTERN = re.compile(
        r'\b[\w._%+-]+@[\w.-]+\.[A-Za-z]{2,}\b',
        re.UNICODE
    )

    # SSN: Various formats (XXX-XX-XXXX, XXXXXXXXX, XXX XX XXXX)
    SSN_PATTERN = re.compile(
        r'\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b'
    )

    # Date of Birth patterns (common formats)
    # MM/DD/YYYY, MM-DD-YYYY, YYYY-MM-DD, Month DD, YYYY
    # Note: Avoid matching timestamps (HH:MM:SS) by excluding patterns with colons
    DOB_PATTERN = re.compile(
        r'(?<![:\d])\b(?:'  # Negative lookbehind to exclude timestamps
        r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|'  # MM/DD/YYYY or MM-DD-YYYY
        r'\d{4}[/-]\d{1,2}[/-]\d{1,2}|'    # YYYY-MM-DD
        r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}'  # Month DD, YYYY
        r')\b(?!:)',  # Negative lookahead to exclude timestamps
        re.IGNORECASE
    )

    # Phone numbers (various formats)
    # Note: Don't use \b for patterns starting with ( or +
    PHONE_PATTERN = re.compile(
        r'(?:'
        r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b|'  # XXX-XXX-XXXX
        r'\(\d{3}\)\s*\d{3}[-.\s]?\d{4}|'  # (XXX) XXX-XXXX
        r'\+1[-.\s]?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}'  # +1-XXX-XXX-XXXX
        r')'
    )

    # Medical Record Numbers (MRN) - common patterns
    # Match MRN followed by numbers
    MRN_PATTERN = re.compile(
        r'\b(?:MRN|mrn|medical[_\s]?record[_\s]?number?)[:=\s]+[A-Za-z0-9-]+\b',
        re.IGNORECASE
    )

    # Dictionary keys that contain PHI
    PHI_KEYS = {
        'first_name', 'firstname', 'fname',
        'last_name', 'lastname', 'lname',
        'email', 'email_address',
        'npi', 'national_provider_identifier',
        'ssn', 'social_security_number',
        'dob', 'date_of_birth', 'birth_date', 'birthdate',
        'phone', 'phone_number', 'telephone',
        'address', 'street_address', 'street',
        'mrn', 'medical_record_number',
        'diagnosis', 'condition',
        'medication', 'prescription'
    }

    # Keys to preserve (UUIDs, timestamps, codes)
    PRESERVE_KEYS = {
        'user_id', 'id', 'uuid',
        'request_id', 'trace_id', 'correlation_id',
        'timestamp', 'created_at', 'updated_at',
        'status_code', 'error_code', 'code',
        'role', 'permission', 'scope'
    }

    def __init__(self):
        """Initialize the log sanitizer with compiled patterns."""
        # Pre-compile patterns for performance
        self._patterns_compiled = True

    def sanitize_phi(self, message: str) -> str:
        """
        Sanitize PHI from a log message string.

        Applies all redaction patterns to the input string, replacing
        sensitive information with redaction markers.

        Args:
            message: Log message that may contain PHI

        Returns:
            Sanitized message with PHI redacted

        Performance: <0.5ms for typical log messages

        Example:
            >>> sanitizer = LogSanitizer()
            >>> sanitizer.sanitize_phi("User john@example.com has NPI 1234567890")
            'User [EMAIL_REDACTED] has NPI [NPI_REDACTED]'
        """
        if not message or not isinstance(message, str):
            return message

        # Apply redaction patterns in order
        # Order matters - specific patterns before general patterns to avoid false positives
        sanitized = message

        # Redact email addresses (most specific pattern)
        sanitized = self.EMAIL_PATTERN.sub('[EMAIL_REDACTED]', sanitized)

        # Redact SSNs (before phone to avoid conflicts)
        sanitized = self.SSN_PATTERN.sub('[SSN_REDACTED]', sanitized)

        # Redact MRNs (before NPI/phone)
        sanitized = self.MRN_PATTERN.sub('[MRN_REDACTED]', sanitized)

        # Redact NPIs BEFORE phone numbers (10 digits can match phone pattern)
        # Note: This may redact other 10-digit numbers, but better safe than sorry
        sanitized = self.NPI_PATTERN.sub('[NPI_REDACTED]', sanitized)

        # Redact phone numbers (after NPI to avoid conflicts)
        sanitized = self.PHONE_PATTERN.sub('[PHONE_REDACTED]', sanitized)

        # Redact dates of birth
        sanitized = self.DOB_PATTERN.sub('[DOB_REDACTED]', sanitized)

        return sanitized

    def sanitize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize PHI from a dictionary (e.g., structured log data).

        Recursively processes dictionary keys and values, redacting
        PHI fields while preserving debugging information.

        Args:
            data: Dictionary that may contain PHI

        Returns:
            New dictionary with PHI redacted

        Example:
            >>> sanitizer = LogSanitizer()
            >>> sanitizer.sanitize_dict({"email": "test@example.com", "user_id": "123"})
            {'email': '[REDACTED]', 'user_id': '123'}
        """
        if not isinstance(data, dict):
            return data

        sanitized = {}

        for key, value in data.items():
            key_lower = key.lower()

            # Check if key is a known PHI field
            if key_lower in self.PHI_KEYS:
                sanitized[key] = '[REDACTED]'
            # Preserve non-PHI keys
            elif key_lower in self.PRESERVE_KEYS:
                sanitized[key] = value
            # Recursively sanitize nested dictionaries
            elif isinstance(value, dict):
                sanitized[key] = self.sanitize_dict(value)
            # Recursively sanitize lists
            elif isinstance(value, list):
                sanitized[key] = [
                    self.sanitize_dict(item) if isinstance(item, dict)
                    else self.sanitize_phi(str(item)) if isinstance(item, str)
                    else item
                    for item in value
                ]
            # Sanitize string values
            elif isinstance(value, str):
                sanitized[key] = self.sanitize_phi(value)
            # Keep non-string primitives as-is
            else:
                sanitized[key] = value

        return sanitized

    def sanitize_exception(self, exc: Exception) -> str:
        """
        Sanitize exception messages to prevent PHI leakage.

        Args:
            exc: Exception object

        Returns:
            Sanitized exception message
        """
        exc_message = str(exc)
        return self.sanitize_phi(exc_message)

    def is_phi_free(self, message: str) -> bool:
        """
        Check if a message is free of PHI patterns.

        Useful for validation and testing.

        Args:
            message: Message to check

        Returns:
            True if no PHI patterns detected, False otherwise
        """
        if not message:
            return True

        # Check all patterns
        patterns = [
            self.NPI_PATTERN,
            self.EMAIL_PATTERN,
            self.SSN_PATTERN,
            self.DOB_PATTERN,
            self.PHONE_PATTERN,
            self.MRN_PATTERN
        ]

        for pattern in patterns:
            if pattern.search(message):
                return False

        return True

    def get_performance_stats(self) -> Dict[str, float]:
        """
        Get performance statistics for sanitization operations.

        Used for monitoring and optimization.

        Returns:
            Dictionary with performance metrics
        """
        # Test sanitization performance
        test_message = "User john.doe@example.com with NPI 1234567890 and SSN 123-45-6789"

        iterations = 1000
        start_time = time.perf_counter()

        for _ in range(iterations):
            self.sanitize_phi(test_message)

        end_time = time.perf_counter()
        avg_time_ms = ((end_time - start_time) / iterations) * 1000

        return {
            'avg_sanitize_time_ms': round(avg_time_ms, 4),
            'iterations': iterations,
            'meets_sla': avg_time_ms < 1.0  # SLA: <1ms per operation
        }


# Global singleton instance for performance
_sanitizer_instance: Optional[LogSanitizer] = None


def get_sanitizer() -> LogSanitizer:
    """
    Get global LogSanitizer instance.

    Uses singleton pattern to avoid re-compiling regex patterns.

    Returns:
        Global LogSanitizer instance
    """
    global _sanitizer_instance
    if _sanitizer_instance is None:
        _sanitizer_instance = LogSanitizer()
    return _sanitizer_instance
