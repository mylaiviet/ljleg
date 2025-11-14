"""
Unit tests for DocumentTypeDetector service.

Tests document type classification functionality with >95% accuracy target.

Author: Claude Code
Module: document_upload
Created: 2025-11-06
"""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock

from app.services.document_type_detector import (
    DocumentTypeDetector,
    DocumentClassificationResult,
    DocumentType
)


class TestDocumentTypeDetector:
    """Test suite for document type classification."""

    @pytest.fixture
    def detector(self):
        """Create detector instance in mock mode."""
        return DocumentTypeDetector(use_mock=True)

    @pytest.fixture
    def detector_real(self):
        """Create detector instance for real AWS Bedrock calls (requires AWS creds)."""
        return DocumentTypeDetector(use_mock=False)

    def test_mock_classification_returns_valid_result(self, detector):
        """Test that mock classification returns a valid result."""
        # Arrange
        dummy_image = b"fake_image_data"

        # Act
        result = detector.classify_document_type(
            image_bytes=dummy_image,
            media_type='image/png'
        )

        # Assert
        assert isinstance(result, DocumentClassificationResult)
        assert result.document_type in [
            "state_license", "cme", "dea", "board_certification"
        ]
        assert 0.0 <= result.confidence <= 1.0
        assert isinstance(result.reasoning, str)
        assert isinstance(result.visual_features, dict)

    def test_classification_prompt_includes_all_document_types(self, detector):
        """Test that classification prompt includes all supported document types."""
        # Arrange & Act
        prompt = detector._create_classification_prompt()

        # Assert - Check all document types are mentioned
        required_types = [
            "state_license",
            "board_certification",
            "cme",
            "dea",
            "control_substance",
            "drivers_license",
            "diploma",
            "other"
        ]
        for doc_type in required_types:
            assert doc_type in prompt, f"Document type '{doc_type}' not in prompt"

        # Check prompt includes key instructions
        assert "visual" in prompt.lower()
        assert "keywords" in prompt.lower()
        assert "confidence" in prompt.lower()
        assert "JSON" in prompt

    def test_classification_prompt_emphasizes_visual_features(self, detector):
        """Test that prompt emphasizes visual feature detection."""
        # Arrange & Act
        prompt = detector._create_classification_prompt()

        # Assert
        assert "logo" in prompt.lower() or "seal" in prompt.lower()
        assert "header" in prompt.lower()
        # Updated: Check for application vs. credential distinction (new feature)
        assert "application" in prompt.lower() or "issued" in prompt.lower()

    def test_parse_classification_response_valid_data(self, detector):
        """Test parsing of valid classification response."""
        # Arrange
        response_data = {
            "document_type": "state_license",
            "confidence": 0.95,
            "reasoning": "Document shows state medical board logo",
            "visual_features": {
                "header_text": ["Medical Board of California"],
                "detected_logos": ["State Seal"],
                "key_fields": ["License Number", "Expiration Date"],
                "detected_keywords": ["Physician", "Active"]
            },
            "secondary_type": None,
            "secondary_confidence": None
        }

        # Act
        result = detector._parse_classification_response(response_data)

        # Assert
        assert result.document_type == "state_license"
        assert result.confidence == 0.95
        assert "medical board" in result.reasoning.lower()
        assert "header_text" in result.visual_features
        assert result.secondary_type is None

    def test_parse_classification_response_with_secondary_type(self, detector):
        """Test parsing response with secondary type (ambiguous classification)."""
        # Arrange
        response_data = {
            "document_type": "cme",
            "confidence": 0.75,
            "reasoning": "Document shows CME credits but layout unclear",
            "visual_features": {
                "header_text": ["Continuing Education"],
                "key_fields": ["Credits"]
            },
            "secondary_type": "board_certification",
            "secondary_confidence": 0.68
        }

        # Act
        result = detector._parse_classification_response(response_data)

        # Assert
        assert result.document_type == "cme"
        assert result.confidence == 0.75
        assert result.secondary_type == "board_certification"
        assert result.secondary_confidence == 0.68

    def test_parse_classification_response_invalid_document_type(self, detector):
        """Test that invalid document types default to 'other'."""
        # Arrange
        response_data = {
            "document_type": "invalid_type_xyz",
            "confidence": 0.80,
            "reasoning": "Unknown document",
            "visual_features": {}
        }

        # Act
        result = detector._parse_classification_response(response_data)

        # Assert
        assert result.document_type == "other"
        assert result.confidence == 0.80

    def test_parse_classification_response_confidence_out_of_range(self, detector):
        """Test that out-of-range confidence scores are clamped."""
        # Arrange - confidence > 1.0
        response_data = {
            "document_type": "state_license",
            "confidence": 1.5,  # Invalid - should be clamped to 1.0
            "reasoning": "Test",
            "visual_features": {}
        }

        # Act
        result = detector._parse_classification_response(response_data)

        # Assert
        assert result.confidence == 1.0

        # Arrange - confidence < 0.0
        response_data["confidence"] = -0.2
        result = detector._parse_classification_response(response_data)

        # Assert
        assert result.confidence == 0.0

    def test_parse_classification_response_missing_required_field(self, detector):
        """Test that missing required fields raise ValueError."""
        # Arrange
        response_data = {
            "document_type": "cme",
            "confidence": 0.90,
            # Missing "reasoning" and "visual_features"
        }

        # Act & Assert
        with pytest.raises(ValueError, match="Missing required field"):
            detector._parse_classification_response(response_data)

    @patch('app.services.document_type_detector.boto3')
    def test_bedrock_call_structure(self, mock_boto3, detector_real):
        """Test that Bedrock API call has correct structure."""
        # Arrange
        mock_client = MagicMock()
        mock_boto3.client.return_value = mock_client

        # Mock Bedrock response
        mock_response = {
            'body': Mock(
                read=lambda: json.dumps({
                    'content': [{
                        'text': json.dumps({
                            "document_type": "state_license",
                            "confidence": 0.95,
                            "reasoning": "Test",
                            "visual_features": {}
                        })
                    }]
                }).encode()
            )
        }
        mock_client.invoke_model.return_value = mock_response

        # Reinitialize detector to use mock client
        detector_real.bedrock_runtime = mock_client

        # Act
        dummy_image = b"test_image"
        result = detector_real.classify_document_type(
            image_bytes=dummy_image,
            media_type='image/png'
        )

        # Assert - Verify invoke_model was called
        mock_client.invoke_model.assert_called_once()
        call_args = mock_client.invoke_model.call_args

        # Check model ID
        assert call_args.kwargs['modelId'] == detector_real.model_id

        # Check request body structure
        body = json.loads(call_args.kwargs['body'])
        assert 'messages' in body
        assert len(body['messages']) == 1
        assert body['messages'][0]['role'] == 'user'
        assert len(body['messages'][0]['content']) == 2  # Image + text

        # Check image is base64 encoded
        image_content = body['messages'][0]['content'][0]
        assert image_content['type'] == 'image'
        assert image_content['source']['type'] == 'base64'
        assert image_content['source']['media_type'] == 'image/png'

        # Check text prompt is included
        text_content = body['messages'][0]['content'][1]
        assert text_content['type'] == 'text'
        assert 'classifier' in text_content['text'].lower() or 'classification' in text_content['text'].lower()

    def test_classification_result_to_dict(self):
        """Test conversion of classification result to dictionary."""
        # Arrange
        result = DocumentClassificationResult(
            document_type="cme",
            confidence=0.92,
            reasoning="CME certificate detected",
            visual_features={"header": "CME"},
            secondary_type="board_certification",
            secondary_confidence=0.45
        )

        # Act
        result_dict = result.to_dict()

        # Assert
        assert result_dict["document_type"] == "cme"
        assert result_dict["confidence"] == 0.92
        assert result_dict["reasoning"] == "CME certificate detected"
        assert result_dict["visual_features"] == {"header": "CME"}
        assert result_dict["secondary_type"] == "board_certification"
        assert result_dict["secondary_confidence"] == 0.45


class TestDocumentClassificationIntegration:
    """Integration tests for document classification with document parser."""

    def test_classification_confidence_thresholds(self):
        """Test that confidence thresholds are correctly defined."""
        # Arrange
        detector = DocumentTypeDetector(use_mock=True)

        # Assert - Verify threshold constants
        assert detector.HIGH_CONFIDENCE_THRESHOLD == 0.90
        assert detector.MEDIUM_CONFIDENCE_THRESHOLD == 0.70
        assert detector.LOW_CONFIDENCE_THRESHOLD == 0.50

        # Verify ordering
        assert detector.HIGH_CONFIDENCE_THRESHOLD > detector.MEDIUM_CONFIDENCE_THRESHOLD
        assert detector.MEDIUM_CONFIDENCE_THRESHOLD > detector.LOW_CONFIDENCE_THRESHOLD

    def test_uses_haiku_model_for_cost_efficiency(self):
        """Test that detector uses Haiku model (faster/cheaper) for classification."""
        # Arrange & Act
        detector = DocumentTypeDetector(use_mock=False)

        # Assert
        assert "haiku" in detector.model_id.lower()
        assert detector.CLAUDE_HAIKU_MODEL == "anthropic.claude-3-haiku-20240307-v1:0"

    def test_mock_mode_flag(self):
        """Test that mock mode can be enabled/disabled."""
        # Arrange & Act
        detector_mock = DocumentTypeDetector(use_mock=True)
        detector_real = DocumentTypeDetector(use_mock=False)

        # Assert
        assert detector_mock.use_mock is True
        assert detector_mock.bedrock_runtime is None

        # Real detector behavior depends on boto3 availability
        # If boto3 not installed, it auto-switches to mock mode


class TestDocumentTypeValidation:
    """Tests for document type validation and handling edge cases."""

    def test_all_supported_document_types_are_valid(self):
        """Test that all supported document types are recognized."""
        # Arrange
        detector = DocumentTypeDetector(use_mock=True)
        valid_types = [
            "state_license",
            "board_certification",
            "cme",
            "dea",
            "control_substance",
            "drivers_license",
            "diploma",
            "other"
        ]

        # Act & Assert
        for doc_type in valid_types:
            response = {
                "document_type": doc_type,
                "confidence": 0.90,
                "reasoning": f"Test for {doc_type}",
                "visual_features": {}
            }
            result = detector._parse_classification_response(response)
            assert result.document_type == doc_type

    def test_case_sensitivity_in_document_types(self):
        """Test that document types are case-sensitive."""
        # Arrange
        detector = DocumentTypeDetector(use_mock=True)
        response = {
            "document_type": "STATE_LICENSE",  # Wrong case
            "confidence": 0.90,
            "reasoning": "Test",
            "visual_features": {}
        }

        # Act
        result = detector._parse_classification_response(response)

        # Assert - Should default to "other" for unrecognized type
        assert result.document_type == "other"


# Run tests with: pytest backend/tests/test_document_type_detector.py -v
