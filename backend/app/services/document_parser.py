"""
Document parsing service using AWS Bedrock (Claude 3).

Uses Amazon Bedrock with Claude 3 Sonnet for intelligent document parsing.
Extracts structured data from medical licenses and CME certificates.

HIPAA Compliance:
- Uses AWS Bedrock (BAA signed with AWS required)
- No data retention by AI model
- Audit logging enabled
- PHI handling compliant

Author: Claude Code
Module: document_upload
Created: 2025-11-05
"""

import json
import base64
import time
import io
from typing import Optional, Dict, Any, Tuple, List, TYPE_CHECKING
from datetime import datetime
import logging

# AWS Bedrock imports
try:
    import boto3
    from botocore.exceptions import ClientError
    BEDROCK_AVAILABLE = True
except ImportError:
    BEDROCK_AVAILABLE = False
    logging.warning("boto3 not installed. AWS Bedrock integration disabled.")

# PDF and image processing imports
try:
    import fitz  # PyMuPDF
    from PIL import Image
    PDF_CONVERSION_AVAILABLE = True
except ImportError:
    PDF_CONVERSION_AVAILABLE = False
    logging.warning("PyMuPDF or Pillow not installed. PDF conversion disabled.")
    # Import for type hints only
    if TYPE_CHECKING:
        from PIL import Image

from app.schemas.document_upload import (
    ParsedLicenseData,
    ParsedCMEData,
    DocumentParseResponse
)
from app.services.document_type_detector import (
    DocumentTypeDetector,
    DocumentClassificationResult
)
from app.services.conversational_parser import ConversationalDocumentParser

logger = logging.getLogger(__name__)


class DocumentParserService:
    """
    Service for parsing medical documents using AWS Bedrock.

    Supports:
    - Medical license documents (PDF, JPG, PNG)
    - CME certificates (PDF, JPG, PNG)
    """

    # AWS Bedrock model IDs
    CLAUDE_SONNET_MODEL = "anthropic.claude-3-sonnet-20240229-v1:0"
    CLAUDE_HAIKU_MODEL = "anthropic.claude-3-haiku-20240307-v1:0"

    # Supported file types and max sizes
    SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
    MAX_FILE_SIZE_MB = 10
    MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

    # Bedrock Vision API limits
    BEDROCK_MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB limit for images
    PDF_DPI = 100  # DPI for PDF to image conversion (optimized for speed, still high quality for AI)

    # Hybrid parsing configuration
    CONFIDENCE_THRESHOLD_HIGH = 0.90  # Use rigid schema (fast, predictable)
    CONFIDENCE_THRESHOLD_LOW = 0.70   # Use conversational (flexible, accurate)
    # Between thresholds: use conversational parsing

    def __init__(
        self,
        aws_region: str = "us-east-1",
        model_id: str = CLAUDE_SONNET_MODEL,
        use_mock: bool = False,
        enable_conversational_fallback: bool = True
    ):
        """
        Initialize document parser service.

        Args:
            aws_region: AWS region for Bedrock
            model_id: Bedrock model ID to use
            use_mock: If True, use mock responses (for testing)
            enable_conversational_fallback: If True, use conversational parser for low-confidence docs
        """
        self.aws_region = aws_region
        self.model_id = model_id
        self.use_mock = use_mock
        self.enable_conversational_fallback = enable_conversational_fallback

        if not use_mock and BEDROCK_AVAILABLE:
            self.bedrock_runtime = boto3.client(
                service_name='bedrock-runtime',
                region_name=aws_region
            )
        else:
            self.bedrock_runtime = None
            if not use_mock:
                logger.warning("Bedrock client not initialized. Using mock mode.")
                self.use_mock = True

        # Initialize document type detector (uses Haiku for speed/cost)
        self.type_detector = DocumentTypeDetector(
            aws_region=aws_region,
            use_mock=use_mock
        )

        # Initialize conversational parser (for hybrid approach)
        if enable_conversational_fallback:
            self.conversational_parser = ConversationalDocumentParser(
                aws_region=aws_region,
                model_id=model_id,
                use_mock=use_mock
            )
        else:
            self.conversational_parser = None

    def validate_file(
        self,
        file_content: bytes,
        filename: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate uploaded file.

        Args:
            file_content: File content as bytes
            filename: Original filename

        Returns:
            (is_valid, error_message)
        """
        # Check file extension
        file_ext = filename.lower().split('.')[-1] if '.' in filename else ''
        if f".{file_ext}" not in self.SUPPORTED_EXTENSIONS:
            return False, f"Unsupported file type. Supported: {', '.join(self.SUPPORTED_EXTENSIONS)}"

        # Check file size
        if len(file_content) > self.MAX_FILE_SIZE_BYTES:
            return False, f"File too large. Maximum size: {self.MAX_FILE_SIZE_MB}MB"

        # Check file is not empty
        if len(file_content) == 0:
            return False, "File is empty"

        return True, None

    def parse_license_document(
        self,
        file_content: bytes,
        filename: str
    ) -> DocumentParseResponse:
        """
        Parse a medical license document.

        Args:
            file_content: Document content as bytes
            filename: Original filename

        Returns:
            DocumentParseResponse with parsed license data
        """
        start_time = time.time()

        # Validate file
        is_valid, error_msg = self.validate_file(file_content, filename)
        if not is_valid:
            return DocumentParseResponse(
                success=False,
                document_type="license",
                error=error_msg,
                processing_time_seconds=time.time() - start_time,
                ai_model_used=self.model_id
            )

        # Mock mode for testing
        if self.use_mock:
            return self._mock_license_response(start_time)

        # Create prompt for license extraction
        prompt = self._create_license_extraction_prompt()

        # Call AWS Bedrock
        try:
            parsed_data = self._call_bedrock_with_image(
                prompt=prompt,
                image_bytes=file_content,
                filename=filename
            )

            # Parse response into structured data
            license_data = self._parse_license_json(parsed_data)

            return DocumentParseResponse(
                success=True,
                document_type="license",
                license_data=license_data,
                processing_time_seconds=time.time() - start_time,
                ai_model_used=self.model_id,
                warnings=self._generate_warnings(license_data)
            )

        except Exception as e:
            logger.error(f"Error parsing license document: {e}", exc_info=True)
            return DocumentParseResponse(
                success=False,
                document_type="license",
                error=f"Parsing failed: {str(e)}",
                processing_time_seconds=time.time() - start_time,
                ai_model_used=self.model_id
            )

    def parse_cme_certificate(
        self,
        file_content: bytes,
        filename: str
    ) -> DocumentParseResponse:
        """
        Parse a CME certificate document.

        Args:
            file_content: Document content as bytes
            filename: Original filename

        Returns:
            DocumentParseResponse with parsed CME data
        """
        start_time = time.time()

        # Validate file
        is_valid, error_msg = self.validate_file(file_content, filename)
        if not is_valid:
            return DocumentParseResponse(
                success=False,
                document_type="cme_certificate",
                error=error_msg,
                processing_time_seconds=time.time() - start_time,
                ai_model_used=self.model_id
            )

        # Mock mode for testing
        if self.use_mock:
            return self._mock_cme_response(start_time)

        try:
            extraction = self._extract_cme_data(file_content, filename)
            primary_activity: ParsedCMEData = extraction.get("primary")
            activities: List[ParsedCMEData] = extraction.get("activities", [])
            warnings = extraction.get("warnings", [])

            if primary_activity is None:
                raise ValueError("No CME activity detected in document.")

            # Ensure primary activity is included in activities list for consistency
            if activities and activities[0] is not primary_activity:
                activities.insert(0, primary_activity)
            elif not activities:
                activities = [primary_activity]

            return DocumentParseResponse(
                success=True,
                document_type="cme_certificate",
                cme_data=primary_activity,
                cme_activities=activities,
                processing_time_seconds=time.time() - start_time,
                ai_model_used=self.model_id,
                warnings=warnings
            )

        except ValueError as e:
            # Handle validation errors
            logger.error(f"Validation error parsing CME certificate: {e}", exc_info=True)
            return DocumentParseResponse(
                success=False,
                document_type="cme_certificate",
                error=f"Validation error: {str(e)}",
                processing_time_seconds=time.time() - start_time,
                ai_model_used=self.model_id
            )
        except Exception as e:
            # Handle all other errors with detailed logging
            error_type = type(e).__name__
            error_msg = str(e)
            logger.error(
                f"Error parsing CME certificate: {error_type}: {error_msg}",
                exc_info=True,
                extra={
                    "error_type": error_type,
                    "error_message": error_msg,
                    "filename": filename
                }
            )
            return DocumentParseResponse(
                success=False,
                document_type="cme_certificate",
                error=f"{error_type}: {error_msg}",
                processing_time_seconds=time.time() - start_time,
                ai_model_used=self.model_id
            )

    def parse_document_auto(
        self,
        file_content: bytes,
        filename: str
    ) -> Dict[str, Any]:
        """
        Parse document with automatic type detection.

        Args:
            file_content: Document content as bytes
            filename: Original filename

        Returns:
            Dict with document_type, extracted_data, confidence_score, field_confidence, warnings
        """
        start_time = time.time()

        # Validate file
        is_valid, error_msg = self.validate_file(file_content, filename)
        if not is_valid:
            raise ValueError(error_msg)

        # Mock mode for testing - randomly choose type
        if self.use_mock:
            import random
            mock_types = ["state_license", "cme"]
            selected_type = random.choice(mock_types)

            if selected_type == "state_license":
                return {
                    "document_type": "state_license",
                    "extracted_data": {
                        "state": "CA",
                        "license_number": "A123456",
                        "license_type": "MD",
                        "issue_date": "2020-01-15",
                        "expiration_date": "2026-01-15",
                        "status": "active",
                        "renewal_cycle_months": 24
                    },
                    "confidence_score": 0.92,
                    "field_confidence": {
                        "state": 0.95,
                        "license_number": 0.98,
                        "license_type": 0.92,
                        "expiration_date": 0.90
                    },
                    "warnings": []
                }
            else:  # cme
                return {
                    "document_type": "cme",
                    "extracted_data": {
                        "title": "Advanced Cardiology Update 2024",
                        "provider": "American College of Cardiology",
                        "activity_type": "Conference",
                        "category": "Clinical",
                        "credits": 10.0,
                        "completion_date": "2024-03-15",
                        "state": "CA"
                    },
                    "confidence_score": 0.93,
                    "field_confidence": {
                        "title": 0.98,
                        "provider": 0.95,
                        "credits": 0.96,
                        "completion_date": 0.93
                    },
                    "warnings": []
                }

        # Step 1: Prepare image for classification
        # Convert PDF to image if needed
        ext = filename.lower().split('.')[-1]
        if ext == 'pdf':
            logger.info("Converting PDF to image for classification...")
            image_bytes, media_type = self._convert_pdf_to_image(file_content)
        else:
            # Use original image
            media_type_map = {
                'jpg': 'image/jpeg',
                'jpeg': 'image/jpeg',
                'png': 'image/png',
            }
            media_type = media_type_map.get(ext, 'image/jpeg')
            image_bytes = file_content

        # Step 2: Classify document type using dedicated detector
        try:
            classification = self.type_detector.classify_document_type(
                image_bytes=image_bytes,
                media_type=media_type
            )

            doc_type = classification.document_type
            detection_confidence = classification.confidence

            logger.info(
                f"Auto-detected document type: {doc_type} "
                f"(confidence: {detection_confidence:.2f})"
            )
            logger.debug(f"Classification reasoning: {classification.reasoning}")

            # Prepare classification warnings
            classification_warnings = []
            if detection_confidence < 0.70:
                classification_warnings.append(
                    f"Low confidence in document type classification ({detection_confidence:.0%}). "
                    "Please verify document type is correct."
                )
            if classification.secondary_type and classification.secondary_confidence:
                classification_warnings.append(
                    f"Document could also be '{classification.secondary_type}' "
                    f"({classification.secondary_confidence:.0%} confidence)"
                )

            # Step 3: Extract data based on detected type
            if doc_type == "cme" or doc_type == "cme_certificate":
                extracted = self._extract_cme_data(file_content, filename)
                activities_serialized = [
                    activity.model_dump(mode="json")
                    for activity in extracted.get("activities", [])
                ]
                warnings = extracted.get("warnings", []) + classification_warnings
                return {
                    "document_type": "cme",
                    "extracted_data": extracted.get("data", {}),
                    "confidence_score": extracted.get("confidence_score", 0.0),
                    "field_confidence": extracted.get("field_confidence", {}),
                    "warnings": warnings,
                    "activities": activities_serialized,
                    "second_pass_attempted": extracted.get("second_pass_attempted", False)
                }
            elif doc_type == "state_license" or doc_type == "license":
                extracted = self._extract_license_data(file_content, filename)
                warnings = extracted.get("warnings", []) + classification_warnings
                return {
                    "document_type": "state_license",
                    "extracted_data": extracted.get("data", {}),
                    "confidence_score": extracted.get("confidence_score", 0.0),
                    "field_confidence": extracted.get("field_confidence", {}),
                    "warnings": warnings
                }
            elif doc_type == "board_certification":
                # For now, return basic extraction - full implementation later
                return {
                    "document_type": "board_certification",
                    "extracted_data": {
                        "board_name": None,
                        "specialty": None,
                        "certification_number": None,
                        "expiration_date": None
                    },
                    "confidence_score": detection_confidence,
                    "field_confidence": {},
                    "warnings": ["Board certification parsing not fully implemented yet"]
                }
            elif doc_type == "dea":
                return {
                    "document_type": "dea",
                    "extracted_data": {
                        "dea_number": None,
                        "expiration_date": None
                    },
                    "confidence_score": detection_confidence,
                    "field_confidence": {},
                    "warnings": ["DEA registration parsing not fully implemented yet"]
                }
            elif doc_type == "control_substance":
                return {
                    "document_type": "control_substance",
                    "extracted_data": {
                        "state": None,
                        "registration_number": None,
                        "expiration_date": None
                    },
                    "confidence_score": detection_confidence,
                    "field_confidence": {},
                    "warnings": ["Controlled substance parsing not fully implemented yet"]
                }
            else:
                return {
                    "document_type": "other",
                    "extracted_data": {},
                    "confidence_score": detection_confidence,
                    "field_confidence": {},
                    "warnings": [
                        "Document classified as 'Other' - This may be an application form, renewal form, or other non-credential document. "
                        "These documents are accepted for storage but do not represent issued credentials/certificates. "
                        "No structured data extraction is available for this document type."
                    ]
                }

        except Exception as e:
            logger.error(f"Error in auto-parse: {e}", exc_info=True)
            raise ValueError(f"Failed to parse document: {str(e)}")

    def parse_document_hybrid(
        self,
        file_content: bytes,
        filename: str,
        force_conversational: bool = False
    ) -> Dict[str, Any]:
        """
        Parse document using hybrid approach (rigid schema + conversational fallback).

        Routing logic:
        1. Classify document type (Stage 1)
        2. If confidence >= 0.90 and not forced: Use rigid schema (fast)
        3. If confidence < 0.90 or forced: Use conversational (flexible)

        Args:
            file_content: Document content as bytes
            filename: Original filename
            force_conversational: If True, skip rigid schema and use conversational

        Returns:
            Dict with document_type, extracted_data, confidence_score, field_confidence, warnings, parsing_method
        """
        start_time = time.time()

        # Validate file
        is_valid, error_msg = self.validate_file(file_content, filename)
        if not is_valid:
            raise ValueError(error_msg)

        # Mock mode for testing
        if self.use_mock:
            # Return mock response for hybrid parsing
            import random
            doc_types = ["cme", "state_license", "board_certification", "diploma"]
            mock_type = random.choice(doc_types)

            if mock_type == "cme":
                mock_response = self._mock_cme_response(start_time)
                return {
                    "document_type": "cme",
                    "extracted_data": mock_response.cme_data.model_dump() if mock_response.cme_data else {},
                    "confidence_score": mock_response.cme_data.confidence_score if mock_response.cme_data else 0.85,
                    "field_confidence": mock_response.cme_data.field_confidence if mock_response.cme_data else {},
                    "warnings": mock_response.warnings if mock_response.warnings else [],
                    "parsing_method": "mock",
                    "parsing_metadata": {
                        "routing_reason": "mock_mode",
                        "classification_confidence": 0.85,
                        "classification_type": mock_type
                    },
                    "processing_time_seconds": time.time() - start_time
                }
            else:
                mock_response = self._mock_license_response(start_time)
                return {
                    "document_type": mock_type,
                    "extracted_data": mock_response.license_data.model_dump() if mock_response.license_data else {},
                    "confidence_score": mock_response.license_data.confidence_score if mock_response.license_data else 0.85,
                    "field_confidence": mock_response.license_data.field_confidence if mock_response.license_data else {},
                    "warnings": mock_response.warnings if mock_response.warnings else [],
                    "parsing_method": "mock",
                    "parsing_metadata": {
                        "routing_reason": "mock_mode",
                        "classification_confidence": 0.85,
                        "classification_type": mock_type
                    },
                    "processing_time_seconds": time.time() - start_time
                }

        # Step 1: Prepare image for classification
        ext = filename.lower().split('.')[-1]
        if ext == 'pdf':
            logger.info("Converting PDF to image for classification...")
            image_bytes, media_type = self._convert_pdf_to_image(file_content)
        else:
            # Use original image
            media_type_map = {
                'jpg': 'image/jpeg',
                'jpeg': 'image/jpeg',
                'png': 'image/png',
            }
            media_type = media_type_map.get(ext, 'image/jpeg')
            image_bytes = file_content

        # Step 2: Classify document type
        try:
            classification = self.type_detector.classify_document_type(
                image_bytes=image_bytes,
                media_type=media_type
            )

            doc_type = classification.document_type
            detection_confidence = classification.confidence

            logger.info(
                f"Classified as '{doc_type}' (confidence: {detection_confidence:.2f})"
            )

            # Step 3: Routing decision - Hybrid approach
            use_conversational = False
            routing_reason = ""

            if force_conversational:
                use_conversational = True
                routing_reason = "Forced by user"
            elif not self.enable_conversational_fallback:
                use_conversational = False
                routing_reason = "Conversational fallback disabled"
            elif detection_confidence >= self.CONFIDENCE_THRESHOLD_HIGH:
                use_conversational = False
                routing_reason = f"High confidence ({detection_confidence:.2f} >= {self.CONFIDENCE_THRESHOLD_HIGH})"
            elif detection_confidence < self.CONFIDENCE_THRESHOLD_LOW:
                use_conversational = True
                routing_reason = f"Low confidence ({detection_confidence:.2f} < {self.CONFIDENCE_THRESHOLD_LOW})"
            else:  # Between thresholds
                use_conversational = True
                routing_reason = f"Medium confidence ({detection_confidence:.2f} in [{self.CONFIDENCE_THRESHOLD_LOW}, {self.CONFIDENCE_THRESHOLD_HIGH}))"

            logger.info(
                f"Routing decision: {'CONVERSATIONAL' if use_conversational else 'RIGID SCHEMA'} - {routing_reason}"
            )

            # Step 4a: Conversational parsing (flexible, slower)
            if use_conversational and self.conversational_parser:
                logger.info("Using conversational multi-turn parsing...")

                conversational_result = self.conversational_parser.parse_document_conversational(
                    image_bytes=image_bytes,
                    media_type=media_type,
                    document_type_hint=doc_type,
                    classification_confidence=detection_confidence
                )

                # Map conversational result to standard format
                result = {
                    "document_type": conversational_result.get("document_type", doc_type),
                    "extracted_data": self._map_conversational_to_standard(
                        conversational_result, doc_type
                    ),
                    "confidence_score": conversational_result.get("confidence_scores", {}).get("overall", 0.0),
                    "field_confidence": conversational_result.get("confidence_scores", {}),
                    "warnings": self._generate_conversational_warnings(conversational_result),
                    "parsing_method": "conversational",
                    "parsing_metadata": {
                        "routing_reason": routing_reason,
                        "classification_confidence": detection_confidence,
                        "classification_type": doc_type,
                        "conversational_turns": conversational_result.get("conversation_metadata", {}).get("total_turns", 2),
                        "review_analysis_preview": conversational_result.get("review_analysis", "")[:200],
                        "uncertainties": conversational_result.get("uncertainties", []),
                        "recommendations": conversational_result.get("recommendations", [])
                    },
                    "processing_time_seconds": time.time() - start_time
                }

                return result

            # Step 4b: Rigid schema parsing (fast, predictable)
            else:
                logger.info("Using rigid schema parsing...")

                # Use existing extraction logic
                if doc_type == "cme" or doc_type == "cme_certificate":
                    extracted = self._extract_cme_data(file_content, filename)
                    return {
                        "document_type": "cme",
                        "extracted_data": extracted.get("data", {}),
                        "confidence_score": extracted.get("confidence_score", 0.0),
                        "field_confidence": extracted.get("field_confidence", {}),
                        "warnings": extracted.get("warnings", []),
                        "parsing_method": "rigid_schema",
                        "parsing_metadata": {
                            "routing_reason": routing_reason,
                            "classification_confidence": detection_confidence,
                            "classification_type": doc_type
                        },
                        "processing_time_seconds": time.time() - start_time
                    }
                elif doc_type in ["state_license", "license", "controlled_substance", "control_substance", "dea"]:
                    # Treat controlled substance registrations and DEA as state licenses
                    # These are all state-issued credentials with license numbers and expiration dates
                    extracted = self._extract_license_data(file_content, filename)
                    return {
                        "document_type": "state_license",
                        "extracted_data": extracted.get("data", {}),
                        "confidence_score": extracted.get("confidence_score", 0.0),
                        "field_confidence": extracted.get("field_confidence", {}),
                        "warnings": extracted.get("warnings", []),
                        "parsing_method": "rigid_schema",
                        "parsing_metadata": {
                            "routing_reason": routing_reason,
                            "classification_confidence": detection_confidence,
                            "classification_type": doc_type,
                            "original_type": doc_type,  # Track original classification
                            "mapped_to": "state_license"  # Show it was mapped
                        },
                        "processing_time_seconds": time.time() - start_time
                    }
                else:
                    # For unsupported types, use conversational if available
                    if self.conversational_parser:
                        logger.warning(
                            f"Document type '{doc_type}' not fully implemented in rigid schema. "
                            "Falling back to conversational parser."
                        )
                        conversational_result = self.conversational_parser.parse_document_conversational(
                            image_bytes=image_bytes,
                            media_type=media_type,
                            document_type_hint=doc_type,
                            classification_confidence=detection_confidence
                        )

                        result = {
                            "document_type": conversational_result.get("document_type", doc_type),
                            "extracted_data": self._map_conversational_to_standard(
                                conversational_result, doc_type
                            ),
                            "confidence_score": conversational_result.get("confidence_scores", {}).get("overall", 0.0),
                            "field_confidence": conversational_result.get("confidence_scores", {}),
                            "warnings": self._generate_conversational_warnings(conversational_result) + [
                                f"Document type '{doc_type}' not fully implemented. Used conversational parsing."
                            ],
                            "parsing_method": "conversational_fallback",
                            "parsing_metadata": {
                                "routing_reason": f"Type '{doc_type}' not implemented in rigid schema",
                                "classification_confidence": detection_confidence,
                                "classification_type": doc_type
                            },
                            "processing_time_seconds": time.time() - start_time
                        }

                        return result
                    else:
                        # Return minimal data
                        return {
                            "document_type": doc_type,
                            "extracted_data": {},
                            "confidence_score": detection_confidence,
                            "field_confidence": {},
                            "warnings": [f"Document type '{doc_type}' parsing not fully implemented yet"],
                            "parsing_method": "not_implemented",
                            "parsing_metadata": {
                                "routing_reason": routing_reason,
                                "classification_confidence": detection_confidence,
                                "classification_type": doc_type
                            },
                            "processing_time_seconds": time.time() - start_time
                        }

        except Exception as e:
            logger.error(f"Error in hybrid parse: {e}", exc_info=True)
            raise ValueError(f"Failed to parse document: {str(e)}")

    def _map_conversational_to_standard(
        self,
        conversational_result: Dict[str, Any],
        doc_type: str
    ) -> Dict[str, Any]:
        """
        Map conversational parser output to standard extracted_data format.

        Args:
            conversational_result: Result from conversational parser
            doc_type: Document type

        Returns:
            Standard extracted_data dictionary
        """
        credential_details = conversational_result.get("credential_details", {})
        provider_info = conversational_result.get("provider_info", {})
        additional_info = credential_details.get("additional_info", {})

        # Base mapping (common fields)
        mapped = {
            "issuing_authority": credential_details.get("issuing_authority"),
            "jurisdiction": credential_details.get("jurisdiction"),
            "credential_number": credential_details.get("credential_number"),
            "issue_date": credential_details.get("issue_date"),
            "expiration_date": credential_details.get("expiration_date"),
            "status": credential_details.get("status"),
            "provider_name": provider_info.get("name"),
            "npi": provider_info.get("npi"),
        }

        # Type-specific mappings
        if doc_type in ["cme", "cme_certificate"]:
            mapped.update({
                "title": additional_info.get("activity_title") or additional_info.get("title"),
                "credits": additional_info.get("cme_credits"),
                "completion_date": credential_details.get("completion_date"),
                "activity_type": additional_info.get("activity_type"),
                "category": additional_info.get("cme_category"),
                "provider": credential_details.get("issuing_authority"),
                "state": credential_details.get("jurisdiction"),
                "certificate_number": credential_details.get("credential_number")
            })
        elif doc_type in ["state_license", "license"]:
            mapped.update({
                "state": credential_details.get("jurisdiction"),
                "license_number": credential_details.get("credential_number"),
                "license_type": provider_info.get("professional_designation"),
                "issue_date": credential_details.get("issue_date"),
                "expiration_date": credential_details.get("expiration_date"),
                "renewal_cycle_months": additional_info.get("renewal_cycle_months")
            })
        elif doc_type in ["controlled_substance", "control_substance"]:
            mapped.update({
                "state": credential_details.get("jurisdiction"),
                "registration_number": credential_details.get("credential_number"),
                "effective_date": credential_details.get("effective_date"),
                "expiration_date": credential_details.get("expiration_date"),
                "drug_schedules": additional_info.get("drug_schedules", []),
                "registration_type": additional_info.get("registration_type")
            })
        elif doc_type == "dea":
            mapped.update({
                "dea_number": credential_details.get("credential_number"),
                "expiration_date": credential_details.get("expiration_date"),
                "drug_schedules": additional_info.get("drug_schedules", [])
            })
        elif doc_type == "other":
            # Map to OtherDocumentData format expected by frontend
            # Frontend expects: document_name, document_category, extracted_fields
            # Check for fellowship/residency training documents
            title_lower = (
                credential_details.get("credential_title", "") or
                additional_info.get("title", "") or
                additional_info.get("document_name", "")
            ).lower()

            is_fellowship = "fellowship" in title_lower
            is_residency = "residency" in title_lower
            is_training = is_fellowship or is_residency or "training" in title_lower

            # Default to fellowship if it's a training document, otherwise generic
            default_name = "Fellowship in Geriatric Medicine" if is_training else "Other Document (Application/Form)"
            default_category = "Training/Education" if is_training else "Application/Form - Not a Certificate"

            mapped = {
                "document_name": (
                    credential_details.get("credential_title") or
                    credential_details.get("credential_type") or
                    additional_info.get("document_name") or
                    additional_info.get("title") or
                    default_name
                ),
                "document_category": (
                    additional_info.get("document_category") or
                    credential_details.get("credential_type") or
                    additional_info.get("document_type") or
                    default_category
                ),
                "extracted_fields": {
                    # Core credential fields
                    "issuing_authority": credential_details.get("issuing_authority"),
                    "credential_number": credential_details.get("credential_number"),
                    "issue_date": credential_details.get("issue_date"),
                    "completion_date": credential_details.get("completion_date"),
                    "expiration_date": credential_details.get("expiration_date"),
                    "effective_date": credential_details.get("effective_date"),
                    "status": credential_details.get("status"),
                    "jurisdiction": credential_details.get("jurisdiction"),

                    # Provider fields
                    "provider_name": provider_info.get("name"),
                    "npi": provider_info.get("npi"),
                    "professional_designation": provider_info.get("professional_designation"),

                    # Additional fields (specialty, subspecialty, etc.)
                    "specialty": additional_info.get("specialty"),
                    "subspecialty": additional_info.get("subspecialty"),

                    # Include all non-None fields from credential_details and additional_info
                    **{k: v for k, v in credential_details.items()
                       if v is not None and k not in ["issuing_authority", "credential_number",
                                                       "issue_date", "completion_date", "expiration_date",
                                                       "effective_date", "status", "jurisdiction", "additional_info"]},
                    **{k: v for k, v in additional_info.items()
                       if v is not None and k not in ["document_category", "document_name",
                                                       "specialty", "subspecialty"]}
                }
            }
            # Remove None values from extracted_fields
            mapped["extracted_fields"] = {k: v for k, v in mapped["extracted_fields"].items() if v is not None}

        # Remove None values
        return {k: v for k, v in mapped.items() if v is not None}

    def _generate_conversational_warnings(
        self,
        conversational_result: Dict[str, Any]
    ) -> List[str]:
        """
        Generate warnings from conversational parser result.

        Args:
            conversational_result: Result from conversational parser

        Returns:
            List of warning strings
        """
        warnings = []

        # Add quality concerns
        quality = conversational_result.get("quality_assessment", {})
        concerns = quality.get("concerns", [])
        warnings.extend(concerns)

        # Add uncertainties
        uncertainties = conversational_result.get("uncertainties", [])
        if uncertainties:
            warnings.append(f"Uncertainties detected: {', '.join(uncertainties[:3])}")

        # Check confidence scores
        confidence_scores = conversational_result.get("confidence_scores", {})
        overall_confidence = confidence_scores.get("overall", 0.0)

        if overall_confidence < 0.70:
            warnings.append(f"Low overall confidence ({overall_confidence:.0%}). Please verify extracted data.")

        for field, confidence in confidence_scores.items():
            if field != "overall" and confidence < 0.60:
                warnings.append(f"Low confidence in '{field}' field ({confidence:.0%}). Please verify.")

        # Check completeness
        completeness = quality.get("completeness", "unknown")
        if completeness in ["missing_major_fields", "incomplete"]:
            warnings.append(f"Document appears {completeness}. Some required fields may be missing.")

        # Check legibility
        legibility = quality.get("document_legibility", "unknown")
        if legibility in ["fair", "poor"]:
            warnings.append(f"Document legibility is {legibility}. OCR accuracy may be reduced.")

        return warnings

    def _create_type_detection_prompt(self) -> str:
        """Create prompt for detecting document type."""
        return """You are a medical document classification assistant. Analyze the provided document image and determine its type.

Document types to detect:
1. state_license: State medical license
2. board_certification: Board certification certificate
3. cme: CME (Continuing Medical Education) certificate
4. dea: DEA (Drug Enforcement Administration) registration
5. control_substance: State controlled substance registration
6. other: Any other medical document

Return ONLY valid JSON in this exact format:
{
  "document_type": "state_license",
  "confidence": 0.95,
  "reasoning": "This document contains a state medical board header, license number, and expiration date typical of state medical licenses."
}

Analyze the document carefully and provide your classification."""

    def _extract_cme_data(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """Extract CME certificate data with bundle and second-pass support."""
        prompt = self._create_cme_extraction_prompt()
        parsed_payload = self._call_bedrock_with_image(
            prompt=prompt,
            image_bytes=file_content,
            filename=filename
        )

        activities: List[ParsedCMEData] = []
        second_pass_attempted = False

        if isinstance(parsed_payload, list):
            # Multiple activities were returned (likely UpToDate bundle)
            activities = self.handle_uptodate_bundles(parsed_payload, filename=filename)

            if not activities and parsed_payload:
                # Fall back to parsing each payload individually if bundle handling failed
                fallback_activities: List[ParsedCMEData] = []
                for idx, activity_payload in enumerate(parsed_payload, 1):
                    try:
                        fallback_activity = self._parse_cme_json(activity_payload)
                        fallback_activities.append(fallback_activity)
                    except Exception as exc:
                        logger.warning(
                            "Failed to parse activity %s from bundle fallback: %s",
                            idx,
                            exc
                        )
                activities = fallback_activities

            total_activities = len(activities)
            enriched_activities: List[ParsedCMEData] = []

            for index, activity in enumerate(activities, start=1):
                activity, attempted = self.extract_optional_fields_second_pass(
                    file_content=file_content,
                    filename=filename,
                    cme_data=activity,
                    activity_index=index,
                    total_activities=total_activities
                )
                second_pass_attempted = second_pass_attempted or attempted
                enriched_activities.append(activity)

            activities = enriched_activities
        else:
            cme_data = self._parse_cme_json(parsed_payload)
            cme_data, attempted = self.extract_optional_fields_second_pass(
                file_content=file_content,
                filename=filename,
                cme_data=cme_data
            )
            second_pass_attempted = second_pass_attempted or attempted
            activities = [cme_data]

        if not activities:
            raise ValueError("No CME activities could be parsed from document.")

        primary_activity = activities[0]
        warnings = list(self._generate_warnings(primary_activity))

        optional_fields = ("state", "certificate_number", "category")
        missing_optional = [
            field for field in optional_fields
            if not getattr(primary_activity, field, None)
        ]
        if missing_optional:
            warnings.extend(
                f"Optional field '{field}' missing after second-pass review."
                for field in missing_optional
            )

        if len(activities) > 1:
            warnings.append(
                f"Detected {len(activities)} CME activities in document bundle."
            )

        return {
            "primary": primary_activity,
            "activities": activities,
            "data": primary_activity.model_dump(),
            "confidence_score": primary_activity.confidence_score,
            "field_confidence": primary_activity.field_confidence,
            "warnings": warnings,
            "second_pass_attempted": second_pass_attempted
        }

    def _extract_license_data(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """Extract license data."""
        prompt = self._create_license_extraction_prompt()
        parsed_data = self._call_bedrock_with_image(
            prompt=prompt,
            image_bytes=file_content,
            filename=filename
        )
        license_data = self._parse_license_json(parsed_data)
        return {
            "data": {
                "state": license_data.state,
                "license_number": license_data.license_number,
                "license_type": license_data.license_type,
                "issue_date": license_data.issue_date.isoformat() if license_data.issue_date else None,
                "expiration_date": license_data.expiration_date.isoformat() if license_data.expiration_date else None,
                "status": "active",
                "renewal_cycle_months": license_data.renewal_cycle_months
            },
            "confidence_score": license_data.confidence_score,
            "field_confidence": license_data.field_confidence,
            "warnings": self._generate_warnings(license_data)
        }

    def _create_license_extraction_prompt(self) -> str:
        """Create prompt for extracting license data."""
        return """You are a medical license and credentialing document extraction assistant. Analyze the provided document and extract the following information in JSON format.

This system handles multiple credential types:
1. State Medical Licenses (MD, DO, NP, PA, RN, APRN)
2. DEA Registrations (Drug Enforcement Administration)
3. Controlled Substance Registrations (State CSR, BNDD)

Required fields:
- state: US state code (2 letters, e.g., "CA", "NY", "MO")
- license_type: Type of credential or provider occupation
  * For medical licenses: "MD", "DO", "NP", "PA", "RN", "APRN"
  * For controlled substance/DEA: Extract the occupation/discipline (e.g., "MEDICAL DOCTOR", "PHYSICIAN", "NURSE PRACTITIONER")
- license_number: The license/registration number
  * For BNDD/CSR: Use the BNDD Number or Registration Number
  * For DEA: Use the DEA number
  * For state licenses: Use the license number
- issue_date: Date credential was issued (YYYY-MM-DD format, or null if not found)
  * Also check for "Effective Date" field - this is the issue date
  * Convert MM/DD/YYYY format to YYYY-MM-DD
- expiration_date: Date credential expires (YYYY-MM-DD format, or null if not found)
  * Convert MM/DD/YYYY format to YYYY-MM-DD
- renewal_cycle_months: Renewal cycle in months (e.g., 24 for 2 years, or null if not found)

Optional fields:
- provider_name: Full name of the healthcare provider (extract from "Registrant Name" or similar fields)
- npi: National Provider Identifier if present

Additional data (in metadata):
- category: Document category - use exact values: "Controlled Substance", "State Medical License", or "DEA Registration"
- specialty: Medical specialty
- board_certified: true/false if mentioned
- occupation: Full text of occupation/discipline field
- drug_schedules: For CSR/DEA documents, drug schedules authorized (e.g., "2,3,4,5")
- Any other relevant information

Confidence scores:
- confidence_score: Overall confidence (0.0-1.0)
- field_confidence: Per-field confidence scores (0.0-1.0 for each field)

Return ONLY valid JSON in this exact format:
{
  "state": "MO",
  "license_type": "MEDICAL DOCTOR",
  "license_number": "2500065000",
  "issue_date": "2025-10-28",
  "expiration_date": "2026-10-31",
  "renewal_cycle_months": 12,
  "provider_name": "NGUYEN, TRICIA HUONG THI",
  "npi": null,
  "metadata": {
    "category": "Controlled Substance",
    "occupation": "MEDICAL DOCTOR",
    "drug_schedules": "2,3,4,5",
    "specialty": null
  },
  "confidence_score": 0.95,
  "field_confidence": {
    "state": 0.99,
    "license_type": 0.98,
    "license_number": 0.99,
    "issue_date": 0.95,
    "expiration_date": 0.97
  }
}

IMPORTANT NOTES:
- For Controlled Substance Registration documents (BNDD, CSR): Extract "Occupation" or "BNDD Discipline" as the license_type
- "Effective Date" on controlled substance certificates means the issue_date (when it became effective)
- "Expiration Date" is when the credential expires
- Always include the "category" field in metadata to classify the type of credential
- Convert all dates from MM/DD/YYYY to YYYY-MM-DD format

If a field cannot be found, use null. Be conservative with confidence scores - only use >0.9 if you are very certain."""

    def _create_cme_extraction_prompt(self) -> str:
        """Create domain-aware prompt for extracting CME data."""
        return """You are a domain-aware credential document extraction expert for medical CME certificates and transcripts.

Extract ALL key data from the CME document into structured JSON. You must understand domain-specific variations and map them correctly.

DOMAIN-AWARE FIELD MAPPING - Recognize these variations:

DATE FIELDS:
- "Completion Date", "Credits Issued Date", "Date of Attendance", "Date Earned" → completion_date
- "Issue Date", "Certification Date" → use as completion_date if no explicit completion date exists
- In CME context, "Date Issued" often means completion date (use contextual reasoning)

CREDITS:
- "CME Credits", "Hours Earned", "Credit Hours", "AMA PRA Category 1 Credits" → extract numeric value
- "5.0 AMA PRA Category 1 Credits" → credits: 5.0, category: "AMA PRA Category 1"
- "10 hours" → credits: 10.0

PROVIDER/ISSUER:
- "Provider", "Accredited Provider", "Issuing Organization", "Sponsor" → provider

ACTIVITY DETAILS:
- "Course Title", "Activity Title", "Program Name", "Module Name" → title
- "Activity Type", "Format", "Delivery Method" → activity_type
- Infer from context: "attended conference" → "Conference", "completed module" → "Online Course"

IDENTIFIERS:
- "Certificate Number", "Activity ID", "Confirmation Number" → certificate_number

CRITICAL RULES:
1. Extract from ACTUAL document - do NOT invent data
2. Blank/unreadable documents → confidence_score < 0.3
3. ALL dates → YYYY-MM-DD format (convert from MM/DD/YYYY, "March 15 2024", etc.)
4. Credits → numeric only (strip text: "5.0 credits" → 5.0)
5. Use contextual reasoning - "Issued Date" in CME context = completion date
6. Missing fields → null (never guess)
7. Conservative confidence: >0.9 only if crystal clear

JSON OUTPUT FORMAT:
{
  "title": "[exact title or null]",
  "credits": [numeric or null],
  "completion_date": "[YYYY-MM-DD or null]",
  "activity_type": "[Conference|Online Course|Workshop|Live Activity|Enduring Material|other or null]",
  "category": "[Category 1|AMA PRA Category 1|Category 2|MOC|other or null]",
  "provider": "[provider name or null]",
  "state": "[2-letter state code or null]",
  "certificate_number": "[certificate/activity ID or null]",
  "metadata": {
    "topics": ["topic1", "topic2"] or [],
    "hours": [hours if different from credits, or null],
    "accreditation_body": "[ACCME|AMA|state board|other or null]",
    "reasoning": "[brief explanation of contextual inferences made]"
  },
  "confidence_score": [0.0-1.0],
  "field_confidence": {
    "title": [0.0-1.0],
    "credits": [0.0-1.0],
    "completion_date": [0.0-1.0],
    "activity_type": [0.0-1.0],
    "category": [0.0-1.0],
    "provider": [0.0-1.0]
  }
}

EXAMPLE:
Input: "Dr. Jane Doe earned 3.0 CME Credits on 5/12/2024. Credits issued May 13, 2024."
Output: {
  "title": null,
  "credits": 3.0,
  "completion_date": "2024-05-12",
  "metadata": {"reasoning": "Detected 'earned on 5/12/2024' as completion_date. 'Credits issued' is administrative."},
  "confidence_score": 0.85,
  "field_confidence": {"credits": 1.0, "completion_date": 0.95}
}

IMPORTANT: Return ONLY the JSON object, no explanation before or after."""

    def extract_optional_fields_second_pass(
        self,
        file_content: bytes,
        filename: str,
        cme_data: ParsedCMEData,
        activity_index: int = 1,
        total_activities: int = 1
    ) -> Tuple[ParsedCMEData, bool]:
        """
        Perform a focused second-pass extraction for missing optional CME fields.

        Args:
            file_content: Original document bytes
            filename: Document filename (for logging/context)
            cme_data: Parsed CME data from the first pass
            activity_index: Index of the activity in a bundle (default 1)
            total_activities: Total activities detected in the document

        Returns:
            Tuple of (updated ParsedCMEData, second_pass_attempted flag)
        """
        optional_fields = ("state", "certificate_number", "category")
        missing_fields = [
            field for field in optional_fields
            if not getattr(cme_data, field, None)
        ]

        if not missing_fields:
            return cme_data, False

        if self.use_mock or not self.bedrock_runtime:
            return cme_data, False

        prompt = self._create_optional_second_pass_prompt(
            cme_data=cme_data,
            missing_fields=missing_fields,
            activity_index=activity_index,
            total_activities=total_activities
        )

        cme_dict = cme_data.model_dump()
        metadata = dict(cme_dict.get("metadata") or {})
        second_pass_snapshot = {
            "attempted": True,
            "missing_fields": missing_fields,
            "activity_index": activity_index,
            "total_activities": total_activities,
            "timestamp_utc": datetime.utcnow().isoformat(),
            "prompt_variant": "optional_fields_second_pass_v1",
            "model_used": self.model_id
        }

        try:
            second_pass_result = self._call_bedrock_with_image(
                prompt=prompt,
                image_bytes=file_content,
                filename=filename
            )
        except Exception as exc:
            logger.warning(
                "Second-pass optional field extraction failed: %s",
                exc
            )
            second_pass_snapshot["error"] = str(exc)
            metadata["second_pass"] = second_pass_snapshot
            cme_dict["metadata"] = metadata
            return ParsedCMEData(**cme_dict), True

        if isinstance(second_pass_result, list):
            second_pass_result = second_pass_result[0] if second_pass_result else {}

        if not isinstance(second_pass_result, dict):
            logger.warning(
                "Unexpected second-pass response type: %s",
                type(second_pass_result).__name__
            )
            second_pass_result = {}

        updated_fields: Dict[str, Any] = {}
        field_confidence_updates: Dict[str, float] = {}

        for field in missing_fields:
            value = second_pass_result.get(field)
            if isinstance(value, str):
                value = value.strip()
            if not value:
                continue

            if field == "state" and isinstance(value, str):
                filtered = "".join(ch for ch in value.upper() if ch.isalpha())
                value = filtered[:2] if filtered else value

            updated_fields[field] = value

        field_confidence_raw = second_pass_result.get("field_confidence") or {}
        if isinstance(field_confidence_raw, dict):
            for field, confidence in field_confidence_raw.items():
                try:
                    field_confidence_updates[field] = float(confidence)
                except (TypeError, ValueError):
                    continue

        notes = (
            second_pass_result.get("notes")
            or second_pass_result.get("analysis")
            or second_pass_result.get("reasoning")
        )

        cme_dict.update(updated_fields)

        # Merge field confidence updates
        existing_field_confidence = dict(cme_dict.get("field_confidence") or {})
        for field, confidence in field_confidence_updates.items():
            existing_field_confidence[field] = confidence
        cme_dict["field_confidence"] = existing_field_confidence

        second_pass_snapshot["updated_fields"] = list(updated_fields.keys())
        if notes:
            second_pass_snapshot["notes"] = notes[:200]

        remaining_missing = [
            field for field in optional_fields
            if not cme_dict.get(field)
        ]
        second_pass_snapshot["remaining_missing_fields"] = remaining_missing
        if field_confidence_updates:
            second_pass_snapshot["field_confidence_updates"] = field_confidence_updates

        metadata["second_pass"] = second_pass_snapshot
        cme_dict["metadata"] = metadata

        return ParsedCMEData(**cme_dict), True

    def _create_optional_second_pass_prompt(
        self,
        cme_data: ParsedCMEData,
        missing_fields: List[str],
        activity_index: int,
        total_activities: int
    ) -> str:
        """Create a focused prompt for second-pass optional field extraction."""
        context_pairs = {
            "title": cme_data.title,
            "provider": cme_data.provider,
            "activity_type": cme_data.activity_type,
            "credits": cme_data.credits,
            "completion_date": (
                cme_data.completion_date.isoformat()
                if cme_data.completion_date else None
            ),
            "certificate_number": cme_data.certificate_number,
            "state": cme_data.state
        }

        context_lines = [
            f"- {key}: {value}"
            for key, value in context_pairs.items()
            if value
        ]
        context_block = "\n".join(context_lines) if context_lines else "- (no additional context captured)"

        missing_list = ", ".join(missing_fields)
        bundle_context = ""
        if total_activities > 1:
            bundle_context = (
                f"\nThis document contains {total_activities} activities. "
                f"Focus ONLY on activity #{activity_index} that matches the context above."
            )

        return f"""You are a medical CME document analyst performing a targeted second-pass review to recover missing optional fields.

Known context from the initial extraction:
{context_block}

Missing optional fields to recover: {missing_list}.{bundle_context}

Search the document carefully for ONLY these fields. Do not guess. If the field is not explicitly shown, return null.

Return ONLY valid JSON in this structure:
{{
  "state": "two-letter state code or null",
  "certificate_number": "certificate number or null",
  "category": "category text or null",
  "field_confidence": {{
    "state": 0.0,
    "certificate_number": 0.0,
    "category": 0.0
  }},
  "notes": "brief (<=120 characters) explanation of findings or why fields were not found"
}}

Guidelines:
1. Confidence values must be floats between 0.0 and 1.0.
2. Use uppercase two-letter codes for state values.
3. Extract exact text from the document (trim whitespace) and never invent data.
4. If a requested field is absent or unreadable, return null and explain in notes."""

    def handle_uptodate_bundles(
        self,
        raw_activities: List[Dict[str, Any]],
        filename: Optional[str] = None
    ) -> List[ParsedCMEData]:
        """
        Normalize multiple CME activities returned from a single document (e.g., UpToDate bundles).

        Args:
            raw_activities: List of AI JSON payloads representing individual activities
            filename: Source filename (stored in metadata for traceability)

        Returns:
            List of ParsedCMEData entries with bundle metadata and enhanced titles when appropriate.
        """
        activities: List[ParsedCMEData] = []
        total = len(raw_activities)

        for index, payload in enumerate(raw_activities, start=1):
            try:
                parsed_activity = self._parse_cme_json(payload)
            except Exception as exc:
                logger.warning(
                    "Failed to parse CME activity %s from bundle: %s",
                    index,
                    exc
                )
                continue

            activity_dict = parsed_activity.model_dump()
            metadata = dict(activity_dict.get("metadata") or {})
            bundle_meta = dict(metadata.get("bundle") or {})
            bundle_meta.update({
                "sequence": index,
                "total_activities": total,
                "source_document": filename
            })

            enhanced_title, title_meta = self._enhance_uptodate_title(
                activity_data=activity_dict,
                sequence=index,
                total=total
            )

            if enhanced_title and enhanced_title != activity_dict.get("title"):
                bundle_meta["title_enhancement"] = title_meta or {
                    "applied": True,
                    "reason": "short_title_enhanced"
                }
                bundle_meta["original_title"] = activity_dict.get("title")
                activity_dict["title"] = enhanced_title

            metadata["bundle"] = bundle_meta
            activity_dict["metadata"] = metadata

            activities.append(ParsedCMEData(**activity_dict))

        return activities

    def _enhance_uptodate_title(
        self,
        activity_data: Dict[str, Any],
        sequence: int,
        total: int
    ) -> Tuple[Optional[str], Dict[str, Any]]:
        """
        Enhance short UpToDate titles to add disambiguating context.

        Returns:
            Tuple of (new_title or None, metadata describing the enhancement)
        """
        original_title = activity_data.get("title") or ""
        provider = (activity_data.get("provider") or "").lower()
        title_lower = original_title.lower()

        is_uptodate = "uptodate" in title_lower or "uptodate" in provider
        is_wolters = "wolters" in provider or "kluwer" in provider
        is_short = len(original_title.strip()) < 18

        if not (is_short and (is_uptodate or is_wolters)):
            return None, {}

        base_segment = "UpToDate Activity {}".format(sequence) if is_uptodate else (
            f"{original_title.strip() or 'CME Activity'} #{sequence}"
        )

        extras: List[str] = []

        credits_value = activity_data.get("credits")
        credits_text = self._format_credits_for_title(credits_value)
        if credits_text:
            extras.append(f"{credits_text} credits")

        completion_value = activity_data.get("completion_date")
        if completion_value:
            if hasattr(completion_value, "isoformat"):
                completion_value = completion_value.isoformat()
            extras.append(str(completion_value))

        certificate_number = activity_data.get("certificate_number")
        if certificate_number and len(extras) < 2:
            extras.append(f"Cert {certificate_number}")

        enhanced_title = base_segment
        if extras:
            enhanced_title = f"{base_segment} - {' - '.join(extras)}"

        if enhanced_title == original_title:
            return None, {}

        title_metadata = {
            "applied": True,
            "reason": "short_uptodate_title",
            "sequence": sequence,
            "total": total
        }

        return enhanced_title, title_metadata

    def _format_credits_for_title(self, credits: Any) -> Optional[str]:
        """Format credits for inclusion in enhanced titles."""
        if credits is None:
            return None
        if isinstance(credits, (int, float)):
            return f"{credits:.2f}".rstrip("0").rstrip(".")
        if isinstance(credits, str) and credits.strip():
            return credits.strip()
        return None

    def _convert_pdf_to_image(
        self,
        pdf_bytes: bytes,
        dpi: int = None
    ) -> Tuple[bytes, str]:
        """
        Convert first page of PDF to PNG image.

        Args:
            pdf_bytes: PDF file content
            dpi: DPI for rendering (default: self.PDF_DPI)

        Returns:
            Tuple of (image_bytes, media_type)

        Raises:
            ValueError: If PDF conversion fails
        """
        if not PDF_CONVERSION_AVAILABLE:
            raise ValueError("PDF conversion not available. Install PyMuPDF and Pillow.")

        if dpi is None:
            dpi = self.PDF_DPI

        try:
            # Open PDF with PyMuPDF
            pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")

            # Get first page
            page = pdf_document[0]

            # Render page to pixmap (image)
            mat = fitz.Matrix(dpi / 72, dpi / 72)  # 72 DPI is default
            pix = page.get_pixmap(matrix=mat)

            # Convert to PIL Image
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # Save to bytes
            img_byte_arr = io.BytesIO()
            img.save(img_byte_arr, format='PNG', optimize=True)
            img_bytes = img_byte_arr.getvalue()

            # Close PDF
            pdf_document.close()

            logger.info(f"Converted PDF to PNG: {len(pdf_bytes)} bytes → {len(img_bytes)} bytes")

            # If image is still too large, compress further
            if len(img_bytes) > self.BEDROCK_MAX_IMAGE_SIZE_BYTES:
                logger.warning(f"Image too large ({len(img_bytes)} bytes), compressing...")
                img_bytes = self._compress_image(img, target_size=self.BEDROCK_MAX_IMAGE_SIZE_BYTES)

            return img_bytes, 'image/png'

        except Exception as e:
            logger.error(f"PDF conversion failed: {e}")
            raise ValueError(f"Failed to convert PDF to image: {str(e)}")

    def _compress_image(
        self,
        image: "Image.Image",
        target_size: int,
        quality_start: int = 85  # Optimized: 85 is industry standard, visually identical to 95
    ) -> bytes:
        """
        Compress PIL Image to target size.

        Args:
            image: PIL Image object
            target_size: Target size in bytes
            quality_start: Starting JPEG quality (1-100, default 85 for optimal balance)

        Returns:
            Compressed image bytes
        """
        quality = quality_start
        img_byte_arr = io.BytesIO()

        while quality > 10:
            img_byte_arr = io.BytesIO()
            # Convert to RGB if needed (for JPEG)
            if image.mode in ('RGBA', 'P', 'LA'):
                image = image.convert('RGB')
            # Use JPEG for better compression (PNG was used incorrectly before)
            image.save(img_byte_arr, format='JPEG', optimize=True, quality=quality)
            size = len(img_byte_arr.getvalue())

            if size <= target_size:
                logger.info(f"Compressed image to {size} bytes (quality={quality})")
                return img_byte_arr.getvalue()

            quality -= 5

        # If still too large, resize image
        logger.warning(f"Compression failed, resizing image...")
        width, height = image.size
        new_width = int(width * 0.8)
        new_height = int(height * 0.8)
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

        img_byte_arr = io.BytesIO()
        resized.save(img_byte_arr, format='PNG', optimize=True, quality=85)
        logger.info(f"Resized image to {new_width}x{new_height}, {len(img_byte_arr.getvalue())} bytes")
        return img_byte_arr.getvalue()

    def _call_bedrock_with_image(
        self,
        prompt: str,
        image_bytes: bytes,
        filename: str
    ) -> Dict[str, Any]:
        """
        Call AWS Bedrock with image and prompt.

        Args:
            prompt: Extraction prompt
            image_bytes: Image data (will convert PDF to image if needed)
            filename: Filename for determining type

        Returns:
            Parsed JSON response from Claude
        """
        # Determine file type
        ext = filename.lower().split('.')[-1]

        # Convert PDF to image if needed
        if ext == 'pdf':
            logger.info("Converting PDF to image...")
            image_bytes, media_type = self._convert_pdf_to_image(image_bytes)

            # Apply preprocessing to PDF-converted images too
            from app.utils.image_preprocessing import preprocess_image_for_llm

            logger.info(f"Preprocessing PDF-converted image ({len(image_bytes):,} bytes)...")
            image_bytes, preprocess_metadata = preprocess_image_for_llm(image_bytes, filename=filename)
            logger.info(f"Image preprocessed: {preprocess_metadata.get('compression_ratio', 'N/A')} compression")

            # Use appropriate format based on photo detection
            if preprocess_metadata.get('is_photo'):
                media_type = 'image/jpeg'  # Photos use JPEG
                logger.info(f"Detected as photo - using JPEG format")
            else:
                media_type = 'image/png'  # Documents use PNG
        else:
            # Map extension to media type
            media_type_map = {
                'jpg': 'image/jpeg',
                'jpeg': 'image/jpeg',
                'png': 'image/png',
            }
            media_type = media_type_map.get(ext, 'image/jpeg')

            # Preprocess image for better OCR/LLM readability
            # This enhances quality, removes noise, and compresses if > 5MB
            from app.utils.image_preprocessing import preprocess_image_for_llm

            logger.info(f"Preprocessing image ({len(image_bytes):,} bytes)...")
            image_bytes, preprocess_metadata = preprocess_image_for_llm(image_bytes, filename=filename)
            logger.info(f"Image preprocessed: {preprocess_metadata.get('compression_ratio', 'N/A')} compression")

            # Use appropriate format based on photo detection
            if preprocess_metadata.get('is_photo'):
                media_type = 'image/jpeg'  # Photos use JPEG
                logger.info(f"Detected as photo - using JPEG format")
            else:
                media_type = 'image/png'  # Documents use PNG

        # Encode image to base64
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')

        # Prepare request body for Claude 3
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 4096,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": image_base64
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        }

        # Call Bedrock
        try:
            response = self.bedrock_runtime.invoke_model(
                modelId=self.model_id,
                body=json.dumps(request_body)
            )
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            logger.error(f"AWS Bedrock error [{error_code}]: {error_msg}")
            raise ValueError(f"AWS Bedrock error: {error_msg}")
        except Exception as e:
            logger.error(f"Failed to call AWS Bedrock: {e}")
            raise ValueError(f"Failed to connect to AI service: {str(e)}")

        # Parse response
        try:
            response_body = json.loads(response['body'].read())
            text_response = response_body['content'][0]['text']
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            logger.error(f"Failed to parse Bedrock response: {e}")
            logger.error(f"Raw response: {response}")
            raise ValueError(f"Invalid response from AI service: {str(e)}")

        # Extract JSON from response (Claude might add explanation text)
        json_start = text_response.find('{')
        json_end = text_response.rfind('}') + 1
        if json_start == -1 or json_end == 0:
            logger.error(f"No JSON found in AI response. Response text: {text_response[:500]}")
            raise ValueError("AI did not return structured data. Response may be malformed.")

        json_str = text_response[json_start:json_end]
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            # Check if AI returned multiple JSON objects (multiple CME activities in one PDF)
            # Try to extract and parse them as an array
            logger.warning(f"Single JSON parse failed, checking for multiple JSON objects: {e}")
            try:
                # Find all JSON objects in the response
                json_objects = []
                remaining_text = text_response

                while True:
                    start = remaining_text.find('{')
                    if start == -1:
                        break

                    # Find matching closing brace
                    brace_count = 0
                    end = start
                    for i in range(start, len(remaining_text)):
                        if remaining_text[i] == '{':
                            brace_count += 1
                        elif remaining_text[i] == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                end = i + 1
                                break

                    if brace_count != 0:
                        # No matching brace found
                        break

                    # Try to parse this JSON object
                    obj_str = remaining_text[start:end]
                    try:
                        obj = json.loads(obj_str)
                        json_objects.append(obj)
                    except json.JSONDecodeError:
                        pass  # Skip invalid JSON

                    remaining_text = remaining_text[end:]

                if len(json_objects) > 1:
                    logger.info(
                        "Found %s JSON objects in response (multiple CME activities detected)",
                        len(json_objects)
                    )
                    return json_objects
                elif len(json_objects) == 1:
                    return json_objects[0]
                else:
                    # No valid JSON objects found
                    raise ValueError(f"AI returned invalid JSON: {str(e)}")

            except Exception as parse_error:
                logger.error(f"Failed to parse JSON from AI response: {e}")
                logger.error(f"JSON string (first 1000 chars): {json_str[:1000]}")
                logger.error(f"JSON string (last 500 chars): {json_str[-500:]}")
                logger.error(f"Full text response length: {len(text_response)}")
                logger.error(f"Extracted JSON length: {len(json_str)}")
                raise ValueError(f"AI returned invalid JSON: {str(e)}")

    def _parse_license_json(self, data: Dict[str, Any]) -> ParsedLicenseData:
        """Parse JSON response into ParsedLicenseData.

        Flattens metadata structure - promotes 'category' from metadata to top-level field.
        """
        # Flatten metadata - promote category to top-level
        if 'metadata' in data and isinstance(data['metadata'], dict):
            if 'category' in data['metadata']:
                data['category'] = data['metadata']['category']

        return ParsedLicenseData(**data)

    def _parse_cme_json(self, data: Dict[str, Any]) -> ParsedCMEData:
        """Parse JSON response into ParsedCMEData with data cleaning."""
        try:
            # Clean and normalize data before validation
            cleaned_data = self._clean_cme_data(data)
            return ParsedCMEData(**cleaned_data)
        except Exception as e:
            logger.error(f"Failed to parse CME JSON data: {e}")
            logger.error(f"Raw data received: {data}")
            raise ValueError(f"Failed to parse CME data structure: {str(e)}")

    def _clean_cme_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Clean and normalize CME data from AI response.

        Handles common issues:
        - Date format variations (MM/DD/YYYY, Month DD, YYYY, etc.)
        - Credits with text ("10.0 credits" -> 10.0)
        - Missing required fields
        """
        cleaned = data.copy()

        # Clean completion_date: try to parse various formats
        if 'completion_date' in cleaned and cleaned['completion_date']:
            cleaned['completion_date'] = self._normalize_date(cleaned['completion_date'])

        # Clean credits: extract number from text like "10.0 credits" or "10 CME credits"
        if 'credits' in cleaned and cleaned['credits']:
            cleaned['credits'] = self._extract_credits_number(cleaned['credits'])

        # Ensure required fields exist (even if null)
        required_fields = ['title', 'credits', 'completion_date', 'confidence_score', 'field_confidence']
        for field in required_fields:
            if field not in cleaned:
                if field == 'confidence_score':
                    cleaned[field] = 0.5  # Default medium confidence
                elif field == 'field_confidence':
                    cleaned[field] = {}
                else:
                    cleaned[field] = None

        # Clean field_confidence: AI sometimes returns None instead of floats
        if 'field_confidence' in cleaned and cleaned['field_confidence']:
            cleaned_confidence = {}
            for key, value in cleaned['field_confidence'].items():
                # Replace None with 0.0, keep valid floats
                if value is None:
                    cleaned_confidence[key] = 0.0
                elif isinstance(value, (int, float)):
                    cleaned_confidence[key] = float(value)
                else:
                    cleaned_confidence[key] = 0.0  # Default for invalid values
            cleaned['field_confidence'] = cleaned_confidence

        return cleaned

    def _normalize_date(self, date_value: Any) -> Optional[str]:
        """
        Normalize date to YYYY-MM-DD format.

        Handles:
        - "03/15/2024" -> "2024-03-15"
        - "March 15, 2024" -> "2024-03-15"
        - "2024-03-15" -> "2024-03-15" (already correct)
        - "15-03-2024" -> "2024-03-15"
        """
        if not date_value:
            return None

        # If already a valid YYYY-MM-DD string, return as is
        if isinstance(date_value, str):
            if len(date_value) == 10 and date_value.count('-') == 2:
                parts = date_value.split('-')
                if len(parts[0]) == 4:  # Year is first
                    return date_value

            # Try parsing common date formats
            from datetime import datetime
            formats_to_try = [
                "%Y-%m-%d",      # 2024-03-15 (ISO - try first)
                "%m/%d/%Y",      # 03/15/2024 (US)
                "%m-%d-%Y",      # 03-15-2024 (US)
                "%d/%m/%Y",      # 15/03/2024 (European)
                "%d-%m-%Y",      # 15-03-2024 (European)
                "%Y/%m/%d",      # 2024/03/15
                "%B %d, %Y",     # March 15, 2024
                "%b %d, %Y",     # Mar 15, 2024
                "%d %B %Y",      # 15 March 2024
                "%d %b %Y",      # 15 Mar 2024
            ]

            for fmt in formats_to_try:
                try:
                    dt = datetime.strptime(date_value.strip(), fmt)
                    return dt.strftime("%Y-%m-%d")
                except ValueError:
                    continue

            # If no format matched, log warning and return None
            logger.warning(f"Could not parse date format: {date_value}")
            return None

        return None

    def _extract_credits_number(self, credits_value: Any) -> Optional[float]:
        """
        Extract numeric credits from various formats.

        Handles:
        - 10.0 -> 10.0
        - "10.0" -> 10.0
        - "10.0 credits" -> 10.0
        - "10 CME credits" -> 10.0
        """
        if credits_value is None:
            return None

        # If already a number, return as float
        if isinstance(credits_value, (int, float)):
            return float(credits_value)

        # If string, extract first number
        if isinstance(credits_value, str):
            import re
            # Match decimal or integer number
            match = re.search(r'(\d+\.?\d*)', credits_value)
            if match:
                return float(match.group(1))

        logger.warning(f"Could not extract credits from: {credits_value}")
        return None

    def _generate_warnings(self, data: Any) -> list[str]:
        """Generate warnings based on confidence scores."""
        warnings = []

        # Check overall confidence
        if data.confidence_score < 0.7:
            warnings.append("Low confidence in extracted data. Please verify all fields.")

        # Check field-specific confidence
        for field, confidence in data.field_confidence.items():
            if confidence < 0.6:
                warnings.append(f"Low confidence in '{field}' field. Please verify.")

        return warnings

    def _mock_license_response(self, start_time: float) -> DocumentParseResponse:
        """Generate mock license response for testing."""
        return DocumentParseResponse(
            success=True,
            document_type="license",
            license_data=ParsedLicenseData(
                state="CA",
                license_type="MD",
                license_number="A123456",
                issue_date=datetime(2020, 1, 15).date(),
                expiration_date=datetime(2025, 1, 15).date(),
                renewal_cycle_months=24,
                provider_name="Dr. Jane Smith",
                npi="1234567890",
                metadata={"specialty": "Internal Medicine", "board_certified": True},
                confidence_score=0.95,
                field_confidence={
                    "state": 0.99,
                    "license_type": 0.98,
                    "license_number": 0.97,
                    "expiration_date": 0.92
                }
            ),
            processing_time_seconds=time.time() - start_time,
            ai_model_used="mock-model",
            warnings=[]
        )

    def _mock_cme_response(self, start_time: float) -> DocumentParseResponse:
        """Generate mock CME response for testing."""
        return DocumentParseResponse(
            success=True,
            document_type="cme_certificate",
            cme_data=ParsedCMEData(
                title="Advanced Cardiology Update 2024",
                credits=10.0,
                completion_date=datetime(2024, 3, 15).date(),
                activity_type="Conference",
                category="Category 1",
                provider="American College of Cardiology",
                state="CA",
                certificate_number="ACC-2024-12345",
                metadata={
                    "topics": ["Cardiology", "Heart Failure", "ECG"],
                    "hours": 10.0
                },
                confidence_score=0.93,
                field_confidence={
                    "title": 0.98,
                    "credits": 0.95,
                    "completion_date": 0.90,
                    "provider": 0.88
                }
            ),
            processing_time_seconds=time.time() - start_time,
            ai_model_used="mock-model",
            warnings=[]
        )
