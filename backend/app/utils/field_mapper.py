"""
Field Mapper Utility

Normalizes extracted document fields to a standardized schema format.
Maps provider-specific field names to canonical field names and ensures
consistent data structure across document types.

Usage:
    from app.utils.field_mapper import FieldMapper

    mapper = FieldMapper()
    normalized = mapper.normalize_extracted_data(raw_data, "state_license")
"""

from typing import Dict, Any, Optional
from datetime import datetime, date
import logging

from app.config.validation_rules import (
    normalize_field_name,
    FIELD_ALIASES,
    get_required_fields,
    get_recommended_fields
)

logger = logging.getLogger(__name__)


class FieldMapper:
    """
    Field normalization and mapping utility.

    Handles:
    - Field name normalization (provider → issuing_authority)
    - Data type conversion (string dates → date objects)
    - Missing field detection
    - Schema compliance checking
    """

    def __init__(self):
        """Initialize FieldMapper with configuration-based rules."""
        self.field_aliases = FIELD_ALIASES

    def normalize_extracted_data(
        self,
        raw_data: Dict[str, Any],
        doc_type: str
    ) -> Dict[str, Any]:
        """
        Normalize extracted data to standardized schema.

        Args:
            raw_data: Raw extracted data from document parser
            doc_type: Document type identifier

        Returns:
            Normalized data dictionary with canonical field names

        Example:
            >>> mapper = FieldMapper()
            >>> raw = {"provider": "ACCME", "credits": 5.0}
            >>> mapper.normalize_extracted_data(raw, "cme")
            {'issuing_authority': 'ACCME', 'cme_hours': 5.0}
        """
        normalized = {}

        # Normalize field names using aliases
        for field_name, value in raw_data.items():
            canonical_name = normalize_field_name(field_name)
            normalized[canonical_name] = value

        # Apply document-type specific transformations
        if doc_type == "cme":
            normalized = self._normalize_cme_fields(normalized)
        elif doc_type in ("state_license", "controlled_substance", "dea"):
            normalized = self._normalize_license_fields(normalized)

        # Add metadata about normalization
        normalized["_normalization_applied"] = True
        normalized["_original_field_count"] = len(raw_data)
        normalized["_normalized_field_count"] = len(normalized)

        return normalized

    def _normalize_cme_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply CME-specific field normalization.

        Transforms:
        - provider → issuing_authority
        - credits → cme_hours
        - completion → completion_date
        """
        normalized = data.copy()

        # Ensure CME-specific fields are properly named
        if "provider" in normalized and "issuing_authority" not in normalized:
            normalized["issuing_authority"] = normalized.pop("provider")

        if "credits" in normalized and "cme_hours" not in normalized:
            normalized["cme_hours"] = normalized.pop("credits")

        # Ensure completion_date is set
        if "completion" in normalized and "completion_date" not in normalized:
            normalized["completion_date"] = normalized.pop("completion")

        # Convert numeric string credits to float
        if "cme_hours" in normalized:
            try:
                normalized["cme_hours"] = float(normalized["cme_hours"])
            except (ValueError, TypeError):
                logger.warning(f"Could not convert cme_hours to float: {normalized['cme_hours']}")

        return normalized

    def _normalize_license_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply license-specific field normalization.

        Transforms:
        - registration_number → license_number
        - effective_date → issue_date
        - board → issuing_authority
        """
        normalized = data.copy()

        # License number aliases
        for alias in ["registration_number", "cert_number", "certificate_number"]:
            if alias in normalized and "license_number" not in normalized:
                normalized["license_number"] = normalized.pop(alias)

        # Issue date aliases
        for alias in ["effective_date", "issued_date"]:
            if alias in normalized and "issue_date" not in normalized:
                normalized["issue_date"] = normalized.pop(alias)

        # Issuing authority aliases
        for alias in ["board", "issued_by"]:
            if alias in normalized and "issuing_authority" not in normalized:
                normalized["issuing_authority"] = normalized.pop(alias)

        # Normalize state codes to uppercase
        if "state" in normalized and normalized["state"]:
            normalized["state"] = str(normalized["state"]).upper()[:2]

        return normalized

    def add_missing_field_markers(
        self,
        data: Dict[str, Any],
        doc_type: str
    ) -> Dict[str, Any]:
        """
        Add markers for missing required/recommended fields.

        Args:
            data: Normalized data dictionary
            doc_type: Document type identifier

        Returns:
            Data with _missing_required and _missing_recommended keys

        Example:
            >>> data = {"license_number": "12345"}
            >>> mapper.add_missing_field_markers(data, "state_license")
            {
                'license_number': '12345',
                '_missing_required': ['license_type', 'state', 'expiration_date', ...],
                '_missing_recommended': ['issue_date', 'provider_name']
            }
        """
        result = data.copy()

        required_fields = get_required_fields(doc_type)
        recommended_fields = get_recommended_fields(doc_type)

        # Check for missing required fields
        missing_required = [
            field for field in required_fields
            if field not in data or data[field] is None or data[field] == ""
        ]

        # Check for missing recommended fields
        missing_recommended = [
            field for field in recommended_fields
            if field not in data or data[field] is None or data[field] == ""
        ]

        result["_missing_required"] = missing_required
        result["_missing_recommended"] = missing_recommended

        return result

    def convert_date_strings(
        self,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Convert date strings to date objects.

        Args:
            data: Data dictionary with potential date strings

        Returns:
            Data with dates converted to date objects

        Note: Skips conversion on error and logs warning
        """
        result = data.copy()
        date_fields = [
            "issue_date",
            "expiration_date",
            "completion_date",
            "uploaded_at",
            "parsed_at"
        ]

        for field in date_fields:
            if field in result and isinstance(result[field], str):
                try:
                    # Try parsing YYYY-MM-DD format
                    result[field] = datetime.strptime(result[field], "%Y-%m-%d").date()
                except ValueError:
                    logger.warning(f"Could not parse date for {field}: {result[field]}")

        return result

    def extract_metadata(
        self,
        data: Dict[str, Any],
        doc_type: str
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Separate core fields from metadata fields.

        Args:
            data: Complete data dictionary
            doc_type: Document type identifier

        Returns:
            Tuple of (core_fields, metadata_fields)

        Example:
            >>> data = {"license_number": "12345", "custom_field": "value", "state": "MO"}
            >>> core, meta = mapper.extract_metadata(data, "state_license")
            >>> core
            {'license_number': '12345', 'state': 'MO'}
            >>> meta
            {'custom_field': 'value'}
        """
        # Define core fields for each document type
        core_field_sets = {
            "state_license": {
                "license_type", "license_number", "state", "issue_date",
                "expiration_date", "renewal_cycle_months", "issuing_authority",
                "provider_name", "npi"
            },
            "controlled_substance": {
                "license_type", "license_number", "state", "issue_date",
                "expiration_date", "renewal_cycle_months", "issuing_authority",
                "provider_name"
            },
            "dea": {
                "license_number", "issue_date", "expiration_date",
                "issuing_authority", "provider_name", "state"
            },
            "cme": {
                "title", "cme_hours", "completion_date", "activity_type",
                "category", "issuing_authority", "provider", "state",
                "certificate_number"
            }
        }

        core_fields_set = core_field_sets.get(doc_type, set())

        core_fields = {}
        metadata_fields = {}

        for key, value in data.items():
            # Skip internal markers
            if key.startswith("_"):
                continue

            if key in core_fields_set:
                core_fields[key] = value
            else:
                metadata_fields[key] = value

        return core_fields, metadata_fields

    def build_standardized_response(
        self,
        raw_data: Dict[str, Any],
        doc_type: str,
        confidence_score: float,
        field_confidence: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Build fully standardized response structure.

        Args:
            raw_data: Raw extracted data
            doc_type: Document type identifier
            confidence_score: Overall confidence score
            field_confidence: Per-field confidence scores

        Returns:
            Standardized response with normalized fields, metadata, and quality metrics

        Example:
            >>> response = mapper.build_standardized_response(
            ...     {"provider": "ACCME", "credits": 5.0},
            ...     "cme",
            ...     0.95,
            ...     {"provider": 0.98, "credits": 0.92}
            ... )
        """
        # Step 1: Normalize field names
        normalized = self.normalize_extracted_data(raw_data, doc_type)

        # Step 2: Add missing field markers
        normalized = self.add_missing_field_markers(normalized, doc_type)

        # Step 3: Separate core fields from metadata
        core_fields, metadata = self.extract_metadata(normalized, doc_type)

        # Step 4: Build response structure
        response = {
            **core_fields,
            "document_type": doc_type,
            "confidence_score": confidence_score,
            "field_confidence": field_confidence or {},
            "metadata": metadata,
            "validation_status": {
                "missing_required_fields": normalized.get("_missing_required", []),
                "missing_recommended_fields": normalized.get("_missing_recommended", []),
                "is_valid": len(normalized.get("_missing_required", [])) == 0
            }
        }

        return response


# Singleton instance for convenient import
field_mapper = FieldMapper()


# Convenience functions
def normalize_extracted_data(raw_data: Dict[str, Any], doc_type: str) -> Dict[str, Any]:
    """Convenience function for normalizing extracted data."""
    return field_mapper.normalize_extracted_data(raw_data, doc_type)


def build_standardized_response(
    raw_data: Dict[str, Any],
    doc_type: str,
    confidence_score: float,
    field_confidence: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    """Convenience function for building standardized response."""
    return field_mapper.build_standardized_response(
        raw_data, doc_type, confidence_score, field_confidence
    )
