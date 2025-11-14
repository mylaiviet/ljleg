"""
Data Validator Service

Validates extracted document data against configuration-based rules.
Integrates with validation_rules config and field_mapper utility.

Session: 20251111-CSV-PARSER
Task: CSV-004

Usage:
    from app.services.data_validator import DocumentDataValidator

    validator = DocumentDataValidator()
    result = validator.validate_document_data(extracted_data, "state_license")

    if not result.is_valid:
        print(f"Validation errors: {result.errors}")
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import logging

from app.config.validation_rules import (
    get_required_fields,
    get_recommended_fields,
    validate_field_format,
    validate_date_logic,
    check_field_confidence,
    MIN_DOCUMENT_CONFIDENCE
)
from app.utils.field_mapper import FieldMapper

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """
    Result of document data validation.

    Attributes:
        is_valid: Whether document passed all required validation
        errors: List of validation errors (blocking issues)
        warnings: List of validation warnings (non-blocking issues)
        missing_required: List of missing required fields
        missing_recommended: List of missing recommended fields
        confidence_issues: List of fields with low confidence
        format_issues: List of fields with format problems
    """
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    missing_required: List[str]
    missing_recommended: List[str]
    confidence_issues: List[str]
    format_issues: List[str]

    @property
    def has_warnings(self) -> bool:
        """Check if validation has any warnings"""
        return len(self.warnings) > 0

    @property
    def error_count(self) -> int:
        """Get total error count"""
        return len(self.errors)

    @property
    def warning_count(self) -> int:
        """Get total warning count"""
        return len(self.warnings)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "missing_required": self.missing_required,
            "missing_recommended": self.missing_recommended,
            "confidence_issues": self.confidence_issues,
            "format_issues": self.format_issues,
            "error_count": self.error_count,
            "warning_count": self.warning_count
        }


class DocumentDataValidator:
    """
    Validates extracted document data against configuration rules.

    Performs:
    - Required field validation
    - Field format validation
    - Date logic validation
    - Confidence threshold checking
    - Recommended field checking
    """

    def __init__(self):
        """Initialize validator with field mapper"""
        self.field_mapper = FieldMapper()

    def validate_document_data(
        self,
        data: Dict[str, Any],
        doc_type: str,
        field_confidence: Optional[Dict[str, float]] = None
    ) -> ValidationResult:
        """
        Validate extracted document data.

        Args:
            data: Extracted document data
            doc_type: Document type identifier
            field_confidence: Optional per-field confidence scores

        Returns:
            ValidationResult with errors, warnings, and metadata

        Example:
            >>> validator = DocumentDataValidator()
            >>> data = {"license_number": "12345", "state": "MO"}
            >>> result = validator.validate_document_data(data, "state_license")
            >>> result.is_valid
            False  # Missing required fields
        """
        errors = []
        warnings = []
        missing_required = []
        missing_recommended = []
        confidence_issues = []
        format_issues = []

        # Step 1: Check required fields
        required_fields = get_required_fields(doc_type)
        for field in required_fields:
            if field not in data or data[field] is None or data[field] == "":
                missing_required.append(field)
                errors.append(f"Missing required field: {field}")

        # Step 2: Check recommended fields
        recommended_fields = get_recommended_fields(doc_type)
        for field in recommended_fields:
            if field not in data or data[field] is None or data[field] == "":
                missing_recommended.append(field)
                warnings.append(f"Missing recommended field: {field}")

        # Step 3: Validate field formats
        for field_name, value in data.items():
            if value is None or value == "":
                continue

            is_valid, error_msg = validate_field_format(field_name, value)
            if not is_valid:
                format_issues.append(field_name)
                errors.append(f"Format error in {field_name}: {error_msg}")

        # Step 4: Validate date logic
        issue_date = data.get("issue_date")
        expiration_date = data.get("expiration_date")
        if issue_date and expiration_date:
            is_valid, error_msg = validate_date_logic(issue_date, expiration_date)
            if not is_valid:
                errors.append(f"Date logic error: {error_msg}")

        # Step 5: Check field confidence scores
        if field_confidence:
            for field_name, confidence in field_confidence.items():
                meets_threshold, warning_msg = check_field_confidence(field_name, confidence)
                if not meets_threshold:
                    confidence_issues.append(field_name)
                    warnings.append(warning_msg)

        # Step 6: Check overall document confidence
        overall_confidence = data.get("confidence_score", 1.0)
        if overall_confidence < MIN_DOCUMENT_CONFIDENCE:
            warnings.append(
                f"Overall document confidence ({overall_confidence:.2%}) "
                f"below threshold ({MIN_DOCUMENT_CONFIDENCE:.2%})"
            )

        # Determine if validation passed
        is_valid = len(errors) == 0

        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            missing_required=missing_required,
            missing_recommended=missing_recommended,
            confidence_issues=confidence_issues,
            format_issues=format_issues
        )

    def validate_and_normalize(
        self,
        raw_data: Dict[str, Any],
        doc_type: str,
        field_confidence: Optional[Dict[str, float]] = None
    ) -> tuple[Dict[str, Any], ValidationResult]:
        """
        Normalize data and validate in one step.

        Args:
            raw_data: Raw extracted data
            doc_type: Document type identifier
            field_confidence: Optional per-field confidence scores

        Returns:
            Tuple of (normalized_data, validation_result)

        Example:
            >>> validator = DocumentDataValidator()
            >>> raw = {"provider": "ACCME", "credits": 5.0}
            >>> normalized, result = validator.validate_and_normalize(raw, "cme")
            >>> normalized["issuing_authority"]
            'ACCME'
            >>> normalized["cme_hours"]
            5.0
        """
        # Normalize field names
        normalized_data = self.field_mapper.normalize_extracted_data(raw_data, doc_type)

        # Validate normalized data
        validation_result = self.validate_document_data(
            normalized_data,
            doc_type,
            field_confidence
        )

        return normalized_data, validation_result

    def create_validation_summary(
        self,
        result: ValidationResult,
        doc_id: str = "unknown"
    ) -> str:
        """
        Create human-readable validation summary.

        Args:
            result: ValidationResult object
            doc_id: Document identifier for logging

        Returns:
            Formatted validation summary string

        Example:
            >>> summary = validator.create_validation_summary(result, "DOC-123")
            >>> print(summary)
            Document DOC-123 Validation: FAILED
            - 3 errors found
            - 2 warnings found
        """
        status = "PASSED" if result.is_valid else "FAILED"
        lines = [f"Document {doc_id} Validation: {status}"]

        if result.errors:
            lines.append(f"- {len(result.errors)} error(s) found")
            for error in result.errors:
                lines.append(f"  • {error}")

        if result.warnings:
            lines.append(f"- {len(result.warnings)} warning(s) found")
            for warning in result.warnings:
                lines.append(f"  • {warning}")

        if result.is_valid and not result.warnings:
            lines.append("- No issues found")

        return "\n".join(lines)


# Singleton instance for convenience
document_validator = DocumentDataValidator()


# Convenience functions
def validate_document_data(
    data: Dict[str, Any],
    doc_type: str,
    field_confidence: Optional[Dict[str, float]] = None
) -> ValidationResult:
    """Convenience function for validating document data"""
    return document_validator.validate_document_data(data, doc_type, field_confidence)


def validate_and_normalize(
    raw_data: Dict[str, Any],
    doc_type: str,
    field_confidence: Optional[Dict[str, float]] = None
) -> tuple[Dict[str, Any], ValidationResult]:
    """Convenience function for normalizing and validating document data"""
    return document_validator.validate_and_normalize(raw_data, doc_type, field_confidence)
