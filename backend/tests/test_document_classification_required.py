"""
Document Classification Tests with Real PDFs

Following TDD principles for ISS-037-A document classification fix.
Uses real PDF files to verify document type detection accuracy.

Session: 20251111-232626
Task: ISS-037-A Phase 5 - Document Classification Integration Tests

Tests cover:
1. DEA registration classification (not misclassified as CME)
2. CME certificate classification (not misclassified as state license)
3. State license classification (not misclassified as application)
4. BNDD classification (historical DEA documents)
5. Field validation integration with classification
6. Confidence threshold enforcement

Real test files used:
- .test_files/20251029_DEA-Reg-Receipt_W25158913C_20251029-171419164.pdf (DEA)
- .test_files/BNDD.pdf (Historical BNDD/DEA)
- .test_files/Nguyen certificate UTHSC.pdf (CME)
- .test_files/training_data/Dalawari_MD/zCME/2020/Certificate_47173.pdf (CME)
"""

import pytest
import os
from pathlib import Path
from unittest.mock import Mock, patch

from app.services.document_type_detector import DocumentTypeDetector, DocumentClassificationResult
from app.services.data_validator import validate_and_normalize
from app.config.document_type_labels import get_display_label


# Test file paths
TEST_FILES_DIR = Path(__file__).parent.parent.parent / ".test_files"
DEA_REGISTRATION_PDF = TEST_FILES_DIR / "20251029_DEA-Reg-Receipt_W25158913C_20251029-171419164.pdf"
BNDD_PDF = TEST_FILES_DIR / "BNDD.pdf"
CME_HILLIARD_PDF = TEST_FILES_DIR / "training_data/Hilliard_MD/CME info/certificate-1157731502 (1).pdf"
CME_DALAWARI_PDF = TEST_FILES_DIR / "training_data/Dalawari_MD/zCME/2020/Certificate_47173.pdf"


@pytest.fixture
def detector():
    """Create DocumentTypeDetector instance"""
    # Use mock mode if AWS credentials not available
    use_mock = os.getenv("USE_MOCK_DOCUMENT_PARSER", "false").lower() == "true"
    return DocumentTypeDetector(
        aws_region="us-east-1",
        use_mock=use_mock
    )


class TestDEAClassification:
    """Test DEA registration document classification"""

    def test_dea_registration_not_classified_as_cme(self, detector):
        """
        State controlled substance registration should be classified as 'controlled_substance', NOT 'cme'.

        This file is actually a Missouri state controlled substance registration, not a federal DEA.
        File: 20251029_DEA-Reg-Receipt_W25158913C_20251029-171419164.pdf
        """
        if not DEA_REGISTRATION_PDF.exists():
            pytest.skip(f"Test file not found: {DEA_REGISTRATION_PDF}")

        # Read PDF file
        with open(DEA_REGISTRATION_PDF, 'rb') as f:
            pdf_bytes = f.read()

        # Classify document
        result = detector.classify_document_type(pdf_bytes)

        # Verify classification
        assert isinstance(result, DocumentClassificationResult)
        assert result.document_type == "controlled_substance", \
            f"Controlled substance registration misclassified as '{result.document_type}'. Expected 'controlled_substance'."
        assert result.confidence >= 0.80, \
            f"Low confidence ({result.confidence}) for controlled substance classification"
        assert "controlled" in str(result.visual_features).lower() or "controlled substances" in result.reasoning.lower(), \
            "Controlled substance keywords not detected"

    def test_dea_classification_display_label(self):
        """Verify DEA has correct display label"""
        label = get_display_label("dea")
        assert label == "DEA License", \
            f"Incorrect display label for DEA: {label}"

    def test_bndd_historical_dea_classification(self, detector):
        """
        BNDD (predecessor to DEA) documents should be classified as 'dea'.

        File: BNDD.pdf (Bureau of Narcotics and Dangerous Drugs)
        """
        if not BNDD_PDF.exists():
            pytest.skip(f"Test file not found: {BNDD_PDF}")

        # Read PDF file
        with open(BNDD_PDF, 'rb') as f:
            pdf_bytes = f.read()

        # Classify document
        result = detector.classify_document_type(pdf_bytes)

        # Verify classification
        assert isinstance(result, DocumentClassificationResult)
        # BNDD should be classified as either 'dea' or handled specially
        assert result.document_type in ["dea", "controlled_substance"], \
            f"BNDD document misclassified as '{result.document_type}'"
        assert result.confidence >= 0.70, \
            f"Low confidence ({result.confidence}) for BNDD classification"


class TestCMEClassification:
    """Test CME certificate classification"""

    def test_cme_certificate_not_classified_as_license(self, detector):
        """
        CME certificates should be classified as 'cme', NOT 'state_license'.

        File: Hilliard MD CME certificate from actual training data.
        """
        if not CME_HILLIARD_PDF.exists():
            pytest.skip(f"Test file not found: {CME_HILLIARD_PDF}")

        # Read PDF file
        with open(CME_HILLIARD_PDF, 'rb') as f:
            pdf_bytes = f.read()

        # Classify document
        result = detector.classify_document_type(pdf_bytes)

        # Verify classification
        assert isinstance(result, DocumentClassificationResult)
        assert result.document_type == "cme", \
            f"CME certificate misclassified as '{result.document_type}'. Expected 'cme'."
        assert result.confidence >= 0.75, \
            f"Low confidence ({result.confidence}) for CME classification"
        # Check for CME-related content
        reasoning_and_features = (result.reasoning + str(result.visual_features)).lower()
        assert any(keyword in reasoning_and_features for keyword in ["cme", "continuing", "education", "credit"]), \
            "CME-related keywords not detected"

    def test_cme_training_data_classification(self, detector):
        """
        CME certificates from training data should be correctly classified.

        File: Certificate_47173.pdf (Dalawari MD CME collection)
        """
        if not CME_DALAWARI_PDF.exists():
            pytest.skip(f"Test file not found: {CME_DALAWARI_PDF}")

        # Read PDF file
        with open(CME_DALAWARI_PDF, 'rb') as f:
            pdf_bytes = f.read()

        # Classify document
        result = detector.classify_document_type(pdf_bytes)

        # Verify classification
        assert isinstance(result, DocumentClassificationResult)
        assert result.document_type == "cme", \
            f"Training CME certificate misclassified as '{result.document_type}'"
        assert result.confidence >= 0.75, \
            f"Low confidence ({result.confidence}) for training CME"

    def test_cme_classification_display_label(self):
        """Verify CME has correct display label"""
        label = get_display_label("cme")
        assert label == "CME Certificate", \
            f"Incorrect display label for CME: {label}"


class TestFieldValidationIntegration:
    """Test integration of field validation with classification"""

    def test_validate_dea_fields_after_classification(self):
        """
        Validate that DEA-specific required fields are checked after classification.
        """
        # Simulate parsed DEA document data with all required fields
        parsed_data = {
            "document_type": "dea",
            "license_number": "AB1234567",  # DEA uses license_number field
            "expiration_date": "2026-12-31",
            "provider_name": "John Doe, MD",
            "issuing_authority": "Drug Enforcement Administration"
        }

        # Validate and normalize
        normalized_data, validation_result = validate_and_normalize(parsed_data, "dea")

        # Verify
        assert validation_result.is_valid is True, \
            f"Valid DEA data failed validation: {validation_result.errors}"
        assert "license_number" in normalized_data
        assert "expiration_date" in normalized_data

    def test_validate_cme_fields_after_classification(self):
        """
        Validate that CME-specific required fields are checked after classification.
        """
        # Simulate parsed CME document data
        parsed_data = {
            "document_type": "cme",
            "cme_hours": 15.5,
            "completion_date": "2024-06-15",
            "issuing_authority": "American College of Physicians"
        }

        # Validate and normalize
        normalized_data, validation_result = validate_and_normalize(parsed_data, "cme")

        # Verify
        assert validation_result.is_valid is True, \
            f"Valid CME data failed validation: {validation_result.errors}"
        assert "cme_hours" in normalized_data
        assert normalized_data["cme_hours"] == 15.5

    def test_missing_required_field_validation(self):
        """
        Test that missing required fields are caught by validation.
        """
        # Simulate parsed state license WITHOUT required fields
        parsed_data = {
            "document_type": "state_license",
            "provider_name": "Jane Smith, MD"
            # Missing: license_number, state, expiration_date
        }

        # Validate and normalize
        normalized_data, validation_result = validate_and_normalize(parsed_data, "state_license")

        # Verify
        assert validation_result.is_valid is False, \
            "Missing required fields should fail validation"
        assert len(validation_result.errors) > 0, \
            "Validation errors should be reported"
        # Check that missing field errors are present
        error_text = " ".join(validation_result.errors).lower()
        assert any(field in error_text for field in ["license_number", "state", "expiration"]), \
            "Missing required field errors not reported"


class TestConfidenceThresholds:
    """Test confidence threshold enforcement"""

    def test_low_confidence_warning_for_critical_fields(self):
        """
        Low confidence on critical fields (license_number, dea_number) should trigger warnings.
        """
        # Simulate parsed data with low confidence on license_number and all required fields
        parsed_data = {
            "document_type": "state_license",
            "license_type": "MD",
            "license_number": "MD12345",
            "state": "MO",
            "expiration_date": "2026-12-31",
            "issuing_authority": "Missouri Board of Healing Arts",
            "issue_date": "2022-01-01",  # Include recommended fields to avoid those warnings
            "provider_name": "John Doe, MD",
            "renewal_cycle_months": 24,
            "confidence_scores": {
                "license_number": 0.65  # Below 0.85 threshold
            }
        }

        # Validate and normalize
        normalized_data, validation_result = validate_and_normalize(parsed_data, "state_license",
                                                                      field_confidence=parsed_data.get("confidence_scores"))

        # Verify
        assert validation_result.is_valid is True, \
            "Low confidence should not block validation"
        # Check if there are confidence issues detected
        assert len(validation_result.confidence_issues) > 0 or "confidence" in " ".join(validation_result.warnings).lower(), \
            "Low confidence should be flagged in warnings or confidence_issues"

    def test_acceptable_confidence_no_warning(self):
        """
        Acceptable confidence levels should not trigger confidence warnings.
        Note: Missing recommended fields may still generate warnings.
        """
        # Simulate parsed data with high confidence and all recommended fields
        parsed_data = {
            "document_type": "dea",
            "license_number": "AB1234567",
            "expiration_date": "2026-12-31",
            "provider_name": "John Doe, MD",
            "issuing_authority": "Drug Enforcement Administration",
            "issue_date": "2024-01-01",  # Include recommended fields
            "state": "MO",
            "confidence_scores": {
                "license_number": 0.95,  # Above 0.90 threshold
                "expiration_date": 0.92
            }
        }

        # Validate and normalize
        normalized_data, validation_result = validate_and_normalize(parsed_data, "dea",
                                                                      field_confidence=parsed_data.get("confidence_scores"))

        # Verify
        assert validation_result.is_valid is True
        # Should have no confidence-related warnings
        assert len(validation_result.confidence_issues) == 0, \
            f"High confidence should not generate confidence issues: {validation_result.confidence_issues}"


class TestClassificationEdgeCases:
    """Test edge cases and error handling"""

    def test_empty_pdf_handling(self, detector):
        """
        Empty or corrupted PDF should raise an error or return 'other' classification.
        """
        # Create minimal invalid PDF bytes
        invalid_pdf = b"%PDF-1.4\n%%EOF"

        # Classify document - should either raise error or return 'other'
        try:
            result = detector.classify_document_type(invalid_pdf)
            # If it doesn't raise an error, should return 'other' with low confidence
            assert isinstance(result, DocumentClassificationResult)
            assert result.document_type in ["other", "unknown"], \
                f"Invalid PDF should return 'other', got '{result.document_type}'"
            assert result.confidence < 0.70, \
                f"Invalid PDF should have low confidence, got {result.confidence}"
        except (ValueError, Exception) as e:
            # It's acceptable to raise an error for invalid PDFs
            assert "PDF conversion failed" in str(e) or "cannot open" in str(e), \
                f"Should raise a PDF-related error, got: {e}"

    def test_non_medical_document_classification(self, detector):
        """
        Non-medical documents should be classified as 'other'.
        """
        # This test would use a non-medical PDF if available
        # For now, we skip if no suitable test file exists
        pytest.skip("Non-medical test file not available")

    def test_classification_with_missing_detector(self):
        """
        Test graceful degradation when AWS Bedrock is unavailable.
        """
        # Create detector in mock mode
        mock_detector = DocumentTypeDetector(use_mock=True)

        # Create minimal test PDF
        test_pdf = b"%PDF-1.4\n%%EOF"

        # Classify should still work (return mock result or 'other')
        result = mock_detector.classify_document_type(test_pdf)

        # Verify
        assert isinstance(result, DocumentClassificationResult)
        assert result.document_type is not None, \
            "Mock detector should return a classification"


# Performance benchmarks (optional, can be skipped in CI)
@pytest.mark.slow
class TestClassificationPerformance:
    """Test classification performance benchmarks"""

    def test_classification_performance_single_page(self, detector):
        """
        Classification should complete within 20 seconds for single-page documents.
        AWS Bedrock API calls can take 5-20 seconds including network latency and image processing.
        """
        if not DEA_REGISTRATION_PDF.exists():
            pytest.skip(f"Test file not found: {DEA_REGISTRATION_PDF}")

        import time

        # Read PDF file
        with open(DEA_REGISTRATION_PDF, 'rb') as f:
            pdf_bytes = f.read()

        # Time classification
        start_time = time.time()
        result = detector.classify_document_type(pdf_bytes)
        elapsed_time = time.time() - start_time

        # Verify performance (allow up to 20s for AWS API calls + PDF processing)
        assert elapsed_time < 20.0, \
            f"Classification took {elapsed_time:.2f}s, expected <20.0s"
        assert result.document_type is not None, \
            "Classification should complete successfully"

        # Log performance for monitoring
        print(f"\nClassification completed in {elapsed_time:.2f}s")
