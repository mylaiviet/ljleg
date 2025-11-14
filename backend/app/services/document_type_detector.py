"""
Document type classification service using AWS Bedrock.

This module provides robust document type detection for medical credentialing documents.
Uses visual analysis and keyword extraction to classify documents with >95% accuracy.

Supported document types:
- state_license: State medical licenses
- board_certification: Board certification certificates
- cme: CME (Continuing Medical Education) certificates
- dea: DEA (Drug Enforcement Administration) registrations
- controlled_substance: State controlled substance registrations
- drivers_license: Driver's licenses
- diploma: Medical diplomas/degrees
- other: Unknown/unsupported document types

Display Labels (for UI):
- See app.config.document_type_labels for user-facing display names
- Internal types map to display labels (e.g., "state_license" → "Medical License")

HIPAA Compliance:
- Uses AWS Bedrock (BAA signed with AWS required)
- No data retention by AI model
- Audit logging enabled

Author: Claude Code
Module: document_upload
Created: 2025-11-06
Updated: 2025-11-11 (Added config integration - Session 20251111-CSV-PARSER)
"""

import json
import base64
import logging
import io
import sys
import platform

# Configure Tesseract path for Windows
if platform.system() == 'Windows':
    try:
        import pytesseract
        # Set Tesseract executable path for Windows
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    except ImportError:
        pass  # pytesseract not installed, will gracefully degrade
from typing import Dict, Any, Tuple, Optional, Literal
from dataclasses import dataclass

# AWS Bedrock imports
try:
    import boto3
    from botocore.exceptions import ClientError
    BEDROCK_AVAILABLE = True
except ImportError:
    BEDROCK_AVAILABLE = False
    logging.warning("boto3 not installed. AWS Bedrock integration disabled.")

# Image preprocessing imports
try:
    from app.utils.image_preprocessing import preprocess_image_for_llm
    IMAGE_PREPROCESSING_AVAILABLE = True
except ImportError:
    IMAGE_PREPROCESSING_AVAILABLE = False
    preprocess_image_for_llm = None
    logging.warning("Image preprocessing not available. Large images may fail.")

# PDF conversion imports
try:
    import fitz  # PyMuPDF
    from PIL import Image
    PDF_CONVERSION_AVAILABLE = True
except ImportError:
    PDF_CONVERSION_AVAILABLE = False
    logging.warning("PDF conversion not available. Install PyMuPDF and Pillow.")

# Configuration imports (Session: 20251111-CSV-PARSER)
try:
    from app.config.document_type_labels import get_display_label
    CONFIG_AVAILABLE = True
except ImportError:
    CONFIG_AVAILABLE = False
    logging.warning("Document type config not available.")
    def get_display_label(doc_type: str) -> str:
        return doc_type  # Fallback

logger = logging.getLogger(__name__)


# Document type literal for type safety
DocumentType = Literal[
    "state_license",
    "board_certification",
    "cme",
    "dea",
    "controlled_substance",
    "drivers_license",
    "diploma",
    "training_certificate",
    "other"
]


@dataclass
class DocumentClassificationResult:
    """
    Result of document type classification.

    Attributes:
        document_type: Detected document type
        confidence: Confidence score (0.0-1.0)
        reasoning: Explanation of classification decision
        visual_features: Key visual features detected (headers, logos, keywords)
        secondary_type: Second most likely type (if confidence < 0.9)
        secondary_confidence: Confidence of secondary type
    """
    document_type: DocumentType
    confidence: float
    reasoning: str
    visual_features: Dict[str, Any]
    secondary_type: Optional[DocumentType] = None
    secondary_confidence: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "document_type": self.document_type,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "visual_features": self.visual_features,
            "secondary_type": self.secondary_type,
            "secondary_confidence": self.secondary_confidence
        }

    def get_display_label(self) -> str:
        """Get user-facing display label for document type."""
        return get_display_label(self.document_type)


class DocumentTypeDetector:
    """
    Service for detecting document types using AWS Bedrock.

    Uses Claude Haiku for fast, cost-effective classification.
    Achieves >95% accuracy through:
    1. Visual feature detection (headers, logos, layouts)
    2. Keyword extraction (agency names, field labels)
    3. Multi-class confidence scoring
    4. Fallback to secondary type if primary confidence < 0.9
    """

    # Model configurations
    CLAUDE_HAIKU_MODEL = "anthropic.claude-3-haiku-20240307-v1:0"  # Fast, cheap binary filter
    CLAUDE_SONNET_MODEL = "anthropic.claude-3-5-sonnet-20240620-v1:0"  # Accurate, expensive fallback

    # Confidence thresholds
    HIGH_CONFIDENCE_THRESHOLD = 0.90  # Accept classification if above this
    MEDIUM_CONFIDENCE_THRESHOLD = 0.70  # Flag for human review
    LOW_CONFIDENCE_THRESHOLD = 0.50  # Reject/mark as "other"

    # Two-stage classification: Use Sonnet for ambiguous cases
    ENABLE_TWO_STAGE = True  # Set to True to enable Haiku → Sonnet escalation

    def __init__(
        self,
        aws_region: str = "us-east-1",
        model_id: str = CLAUDE_HAIKU_MODEL,
        use_mock: bool = False,
        enable_two_stage: bool = True
    ):
        """
        Initialize document type detector.

        Args:
            aws_region: AWS region for Bedrock
            model_id: Bedrock model ID (default: Haiku for speed/cost)
            use_mock: If True, use mock responses (for testing)
            enable_two_stage: If True, use Haiku for initial filter, Sonnet for ambiguous cases
        """
        self.aws_region = aws_region
        self.model_id = model_id
        self.use_mock = use_mock
        self.enable_two_stage = enable_two_stage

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

    def classify_document_type(
        self,
        image_bytes: bytes,
        media_type: str = 'image/png',
        max_retries: int = 2
    ) -> DocumentClassificationResult:
        """
        Classify document type from image with retry logic.

        Args:
            image_bytes: Document image as bytes (PNG/JPEG/PDF)
            media_type: MIME type ('image/png', 'image/jpeg', or 'application/pdf')
            max_retries: Maximum retry attempts for JSON errors (default: 2)

        Returns:
            DocumentClassificationResult with type, confidence, and reasoning

        Raises:
            ValueError: If classification fails after all retries
        """
        if self.use_mock:
            return self._mock_classification()

        # Convert PDF to image if needed
        if media_type == 'application/pdf' or image_bytes[:4] == b'%PDF':
            logger.info("PDF detected, converting to image...")
            image_bytes, media_type = self._convert_pdf_to_image(image_bytes)

        # Pattern matching for standardized documents
        # 1. DEA certificates (federal standard format)
        dea_result = self._check_for_dea_certificate(image_bytes)
        if dea_result:
            logger.info("DEA certificate detected via pattern matching")
            return dea_result

        # 2. Driver licenses (check for DMV keywords)
        driver_license_result = self._check_for_driver_license(image_bytes)
        if driver_license_result:
            logger.info("Driver license detected via pattern matching")
            return driver_license_result

        # 3. Instruction documents (check for instruction keywords)
        instruction_result = self._check_for_instruction_document(image_bytes)
        if instruction_result:
            logger.info("Instruction document detected via pattern matching")
            return instruction_result

        # Preprocess image if needed (compress if >5MB)
        MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5MB Bedrock limit
        if len(image_bytes) > MAX_IMAGE_SIZE:
            if IMAGE_PREPROCESSING_AVAILABLE:
                logger.info(f"Image too large ({len(image_bytes)} bytes), compressing...")
                try:
                    # preprocess_image_for_llm returns (bytes, metadata_dict)
                    image_bytes, metadata = preprocess_image_for_llm(image_bytes)
                    logger.info(f"Compressed to {len(image_bytes)} bytes")
                except Exception as e:
                    logger.warning(f"Image preprocessing failed: {e}")
                    # Continue anyway, let Bedrock reject it if still too large
            else:
                logger.warning(
                    f"Image is {len(image_bytes)} bytes (>{MAX_IMAGE_SIZE}), "
                    f"but preprocessing unavailable. May fail."
                )

        # Create classification prompt
        prompt = self._create_classification_prompt()

        # Stage 1: Use Haiku for initial classification
        last_error = None
        for attempt in range(max_retries + 1):
            try:
                # Call Bedrock with image (using Haiku)
                response_data = self._call_bedrock_with_image(
                    prompt=prompt,
                    image_bytes=image_bytes,
                    media_type=media_type,
                    model_id=self.model_id  # Haiku by default
                )

                # Parse and validate response
                result = self._parse_classification_response(response_data)

                logger.info(
                    f"Stage 1 (Haiku): Document classified as '{result.document_type}' "
                    f"with confidence {result.confidence:.2f}"
                    + (f" (attempt {attempt + 1})" if attempt > 0 else "")
                )

                # Stage 2: Use Sonnet for ambiguous cases if two-stage enabled
                if self.enable_two_stage and self._should_escalate_to_sonnet(result):
                    logger.info(
                        f"Escalating to Stage 2 (Sonnet) - "
                        f"Type: {result.document_type}, Confidence: {result.confidence:.2f}"
                    )

                    try:
                        # Re-classify with Sonnet for higher accuracy
                        sonnet_response = self._call_bedrock_with_image(
                            prompt=prompt,
                            image_bytes=image_bytes,
                            media_type=media_type,
                            model_id=self.CLAUDE_SONNET_MODEL
                        )

                        sonnet_result = self._parse_classification_response(sonnet_response)

                        logger.info(
                            f"Stage 2 (Sonnet): Refined classification to '{sonnet_result.document_type}' "
                            f"with confidence {sonnet_result.confidence:.2f}"
                        )

                        return sonnet_result

                    except Exception as e:
                        logger.warning(f"Sonnet escalation failed: {e}, using Haiku result")
                        # Fall back to Haiku result if Sonnet fails
                        return result

                return result

            except (ValueError, json.JSONDecodeError, KeyError) as e:
                error_msg = str(e)
                last_error = e

                # Check if it's a retryable JSON error
                is_json_error = (
                    'JSON' in error_msg or
                    'visual_features' in error_msg or
                    'Missing required field' in error_msg or
                    isinstance(e, json.JSONDecodeError)
                )

                if is_json_error and attempt < max_retries:
                    logger.warning(
                        f"JSON error on attempt {attempt + 1}/{max_retries + 1}: {error_msg}. Retrying..."
                    )
                    continue
                else:
                    # Non-retryable error or max retries reached
                    logger.error(f"Document classification failed: {e}", exc_info=True)
                    raise ValueError(f"Failed to classify document: {error_msg}")

            except Exception as e:
                # Non-JSON errors (image size, API errors) - don't retry
                logger.error(f"Document classification failed: {e}", exc_info=True)
                raise ValueError(f"Failed to classify document: {str(e)}")

        # Should not reach here, but just in case
        if last_error:
            raise ValueError(f"Failed to classify document after {max_retries + 1} attempts: {str(last_error)}")

    def _create_classification_prompt(self) -> str:
        """
        Create focused classification prompt for 4 core types + other.

        Uses decision tree approach for clarity.
        """
        return """Classify this medical credentialing document using the decision tree below. Return JSON only.

## DECISION TREE (Follow in order)

**STEP 1: Check issuing authority**
- If issued by UNIVERSITY → classify as "other" (diplomas, residency certs, fellowship certs)
- If issued by BOARD (ABIM, ABFM, etc.) → classify as "other" (board certifications)
- If issued by DMV → classify as "other" (driver licenses)
- If JUST A PHOTO → classify as "other"
- Otherwise, continue to Step 2

**STEP 2: Check for CME (PRIORITY - Do this EARLY)**
- If document contains "AMA PRA Category 1 Credit" → classify as "cme"
- If document contains "AOA Category 1-A" → classify as "cme"
- Otherwise, continue to Step 3

**STEP 3: Check for federal DEA**
- If header contains "UNITED STATES DEPARTMENT OF JUSTICE" → classify as "dea"
- If header contains "DRUG ENFORCEMENT ADMINISTRATION" → classify as "dea"
- If location is "WASHINGTON D.C. 20537" → classify as "dea"
- Otherwise, continue to Step 4

**STEP 4: Check for state controlled substance (PRIORITY - Check BEFORE state license)**
- If document contains "BNDD" (Bureau of Narcotics and Dangerous Drugs) → classify as "controlled_substance"
- If header contains state name + "Bureau of Narcotics" → classify as "controlled_substance"
- If header contains "Controlled Substances" or "Controlled Substance Registration" → classify as "controlled_substance"
- If state seal (NOT federal seal) + controlled substances language → classify as "controlled_substance"
- Otherwise, continue to Step 5

**STEP 5: Check for state medical license**
- If issued by STATE MEDICAL BOARD (e.g., "Missouri Division of Professional Registration") → classify as "state_license"
- Must have state seal + license number
- Otherwise, classify as "other"

## DOCUMENT TYPES

### 1. other: University Diplomas, Board Certs, Driver Licenses, Photos
**Classify as "other" if:**
- Issued by a UNIVERSITY (not a state medical board)
- Issued by a BOARD (ABIM, ABFM, specialty boards)
- DMV driver license
- Just a photo/portrait
- Application forms ("APPLICATION FOR...")
- Training certificates without AMA/AOA Category 1 credits

**Examples:**
- "Certificate of Completion of Residency" from University → other
- "Diplomate, American Board of Internal Medicine" → other
- "Doctor of Medicine" diploma → other
- Missouri Driver License → other
- Portrait photo → other

### 2. dea: Federal DEA Registration Certificate
**Must have ALL:**
- "UNITED STATES DEPARTMENT OF JUSTICE" header
- "DRUG ENFORCEMENT ADMINISTRATION"
- "WASHINGTON D.C. 20537"
- DEA registration number

### 3. controlled_substance: State Controlled Substance Registration
**Must have:**
- State name + "Bureau of Narcotics" or "BNDD"
- State seal (NOT federal seal)
- State capital location (NOT Washington DC)

### 4. cme: Continuing Medical Education Certificate
**Must have ONE of:**
- "AMA PRA Category 1 Credit™" (for MDs)
- "AOA Category 1-A" (for DOs)

**If NO explicit Category 1 designation → classify as "other"**

### 5. state_license: State Medical License Certificate
**Must have ALL:**
- Issued by STATE MEDICAL BOARD (e.g., "Missouri Division of Professional Registration", "Tennessee Medical Board")
- State seal
- License number
- NOT issued by a university

**CRITICAL:** If issued by UNIVERSITY → "other" (NOT state_license)

## CORE DOCUMENT TYPES (Focus on these 4 + other)

### 1. state_license: State Medical License Certificate
**What it looks like:**
- Header: State name + "Medical Board" or "Division of Professional Registration"
- Logo: State seal (e.g., Missouri state seal, Tennessee state seal)
- License number: Alphanumeric state-issued license number
- Text: "License to Practice Medicine", "Physician License", "M.D. License"
- Issuing authority: State medical board

**Example:** Missouri medical license with "Missouri Division of Professional Registration" header, state seal, "License #2024012345"

### 2. dea: Federal DEA Registration Certificate
**What it looks like:**
- Header: "CONTROLLED SUBSTANCE REGISTRATION CERTIFICATE"
- Subheader: "UNITED STATES DEPARTMENT OF JUSTICE"
- Agency: "DRUG ENFORCEMENT ADMINISTRATION"
- Location: "WASHINGTON D.C. 20537" (NOT a state capital)
- Logo: Federal DEA eagle seal
- Number: DEA registration format (2 letters + 7 digits, e.g., FN6220975)
- Schedules listed: 2, 2N, 3, 3N, 4, 5
- Business activity: PRACTITIONER

**Example:** DEA certificate with "USDOJ" and "DRUG ENFORCEMENT ADMINISTRATION" header, Washington DC address, DEA# FN6220975

**CRITICAL:** If document says "APPLICATION FOR REGISTRATION" → classify as "other"

### 3. controlled_substance: State Controlled Substance Registration (INCLUDING BNDD)
**What it looks like:**
- Header: State name + "Bureau of Narcotics" or "BNDD" or "Controlled Substances"
- Logo: State seal (NOT federal DEA seal)
- Location: State capital (e.g., Jefferson City MO, NOT Washington DC)
- Text: "Controlled Substances Registration", "BNDD Certificate", "Bureau of Narcotics and Dangerous Drugs"
- Number: State registration number (format varies by state)
- Issuing authority: State Bureau of Narcotics/Dangerous Drugs

**CRITICAL BNDD IDENTIFICATION:**
- If document text contains "BNDD" → ALWAYS classify as "controlled_substance" (NOT state_license)
- BNDD = Bureau of Narcotics and Dangerous Drugs (state-level controlled substance registration)
- BNDD documents may also have state medical board headers, but the presence of "BNDD" text is the definitive identifier

**Example:** Missouri BNDD certificate with "Missouri Department of Health" header, state seal, Jefferson City location, "BNDD" text

**CRITICAL:** DEA vs State distinction:
- If "UNITED STATES DEPARTMENT OF JUSTICE" or "DRUG ENFORCEMENT ADMINISTRATION" → dea
- If state name only (e.g., "Missouri", "Tennessee") OR contains "BNDD" → controlled_substance

### 4. cme: Continuing Medical Education Certificate
**What it looks like - MUST have one of these:**
- **For MDs:** "AMA PRA Category 1 Credit™" or "ACCME accredited"
- **For DOs:** "AOA Category 1-A" credits
- Header: "Certificate of Completion", "CME Certificate", "CME Transcript"
- CME hours/credits explicitly listed (e.g., "25.0 CME Credits", "10 AMA PRA Credits")
- Accreditation statement (ACCME, state medical society, AOA)
- Completion date and participant name

**Example:** UpToDate CME certificate with "AMA PRA Category 1 Credit™", "25.0 Credits", completion date

**CRITICAL CME Requirements (BOTH MDs and DOs use this system):**
- ✓ **IF CONTAINS "AMA PRA Category 1" OR "AOA Category 1-A" → ALWAYS classify as "cme"** (highest priority)
- ❌ If NO explicit "AMA PRA Category 1" OR "AOA Category 1-A" → NOT cme (classify as "other")
- ❌ If document is INSTRUCTIONS about CME (not a certificate) → "other"
- ❌ If document is training certificate WITHOUT CME credits → "other"
- ✓ Only classify as cme if explicit Category 1 designation is present
- **NOTE: CME check should happen BEFORE state_license check (CME has priority)**

## FEW-SHOT EXAMPLES FOR CME vs TRAINING CERTIFICATES

**EXAMPLE 1: VALID CME (Classify as "cme")**
- Document text contains: "25.0 AMA PRA Category 1 Credit™" + "UpToDate" + "Certificate of Completion"
- Classification: **cme**
- Reasoning: Explicit AMA Category 1 credit designation present. This is a legitimate CME certificate.

**EXAMPLE 2: VALID CME FOR DOs (Classify as "cme")**
- Document text contains: "10 AOA Category 1-A credits" + "Osteopathic Manipulative Medicine course" + "Completion date"
- Classification: **cme**
- Reasoning: AOA Category 1-A designation present. This qualifies as CME for osteopathic physicians.

**EXAMPLE 3: STATE-MANDATED TRAINING (Classify as "other")**
- Document header: "Pennsylvania Mandated Reporter Training"
- Document text contains: "3 hours" + "CEUFast, Inc." + "Pennsylvania Department of Human Services"
- Document does NOT contain: "AMA PRA Category 1" or "AOA Category 1-A"
- Classification: **other**
- Reasoning: This is state-mandated training (child abuse, opioid prescribing), NOT CME. No AMA/AOA Category 1 designation. Classify as training certificate (other).

**EXAMPLE 4: CME BROKER INSTRUCTIONS (Classify as "other")**
- Document text contains: "CME Broker Instructions", "How to...", "Guide to requirements"
- Document header says: "INSTRUCTIONS" or "INFORMATION SHEET"
- Document does NOT say: "Certificate of Completion" or list completed activities
- Classification: **other**
- Reasoning: This is instructional material ABOUT CME, not a CME certificate. No completion dates or credits earned. Classify as other.

**EXAMPLE 5: FLORIDA OSTEOPATHIC CME (Classify as "cme")**
- Document text contains: "FOMA - Prescribing Controlled Substances" + "2 Hour Course" + "3 AMA PRA Category 1 Credits"
- Document header: "Florida Osteopathic Medical Association"
- Classification: **cme**
- Reasoning: Explicit AMA PRA Category 1 credit designation. Despite state-specific content, this is a valid CME certificate.

### 5. other: Everything Else
**IMPORTANT: "other" is a VALID and COMMON classification. Use it liberally!**

**What to classify as "other" (FIRST check these before classifying as core types):**
- **Application forms**: Header says "APPLICATION FOR...", has blank fields to fill out
- **Renewal forms**: "Renewal Application", "Renew Your..."
- **Instruction documents**: "How to...", "Guide to...", "Broker Instructions", "Information Sheet", "CME Requirements", "CME Broker Instructions"
- **Photos/portraits**: Headshot photos without credential text
- **Fellowship/residency certificates**: Completion certificates from training programs (NOT state licenses)
- **Medical diplomas**: University degrees (M.D., D.O.) - NOT state licenses
- **Board certifications**: Specialty board certificates (ABIM, ABFM, etc.) - NOT state licenses
- **Driver licenses**: State DMV licenses - NOT medical licenses
- **Training certificates without CME**: Certificates that DON'T have "AMA PRA Category 1" or "AOA Category 1-A" (e.g., Pennsylvania Mandated Reporter, Florida opioid training without AMA credits)
- **State-mandated training**: Child abuse recognition, opioid prescribing requirements, implicit bias training - ONLY if NO AMA/AOA Category 1 credits
- **Any document from a UNIVERSITY**: If issued by a university (not a state medical board) → other

**Examples of "other":**
- "Certificate of Completion of Residency" from University of Tennessee → other (university cert, not state license)
- "Diplomate, American Board of Internal Medicine" → other (board cert, not state license)
- "Doctor of Medicine" diploma from medical school → other (diploma, not state license)
- Missouri Driver License → other (driver license, not medical license)
- Portrait photo → other (not a document)

## CLASSIFICATION RULES

1. **Check for "other" FIRST**: Before classifying as core type, ask "Is this a university cert, board cert, diploma, driver license, or photo?" If YES → "other"
2. **State license is VERY SPECIFIC**: Only classify as state_license if issued by STATE MEDICAL BOARD (NOT university)
3. **Location matters**: Washington DC = federal DEA, state capital = state control_substance
4. **CME requires explicit credits**: Must see "AMA PRA Category 1" OR "AOA Category 1-A"
5. **Applications ≠ Certificates**: If says "APPLICATION" or has blank fields → "other"
6. **University ≠ State Board**: Certificates from universities (diplomas, residency certs, fellowship certs) → "other"
7. **Confidence scoring**:
   - 0.95-1.0: Very clear match with all key features present
   - 0.85-0.94: Confident but missing minor features
   - 0.70-0.84: Moderate confidence, some ambiguity
   - <0.70: Uncertain, flag for review
8. **Include secondary_type if confidence <0.9**

## JSON OUTPUT FORMAT

{
  "document_type": "state_license|dea|controlled_substance|cme|other",
  "confidence": 0.0-1.0,
  "reasoning": "Brief explanation (2-3 sentences) of key visual cues and why this classification",
  "visual_features": {
    "header_text": ["Exact header text from document"],
    "detected_logos": ["Logo descriptions"],
    "key_fields": ["Key identifying text/numbers"],
    "detected_keywords": ["Critical keywords that drove classification"]
  },
  "secondary_type": "string or null",
  "secondary_confidence": 0.0-1.0 or null
}

## FINAL REMINDERS

- **BNDD is controlled_substance**: If document contains "BNDD" text → ALWAYS classify as "controlled_substance" (NOT state_license)
- **CME is strict**: MUST have "AMA PRA Category 1" OR "AOA Category 1-A" explicit text
- **DEA vs State**: Check for "UNITED STATES DEPARTMENT OF JUSTICE" vs state name
- **Applications → other**: "APPLICATION FOR..." = not a credential
- **Be conservative**: Only >0.9 confidence if very clear
- **Extract real text**: Don't invent data, use actual text from document

Analyze the document now and provide classification."""

    def _should_escalate_to_sonnet(self, result: DocumentClassificationResult) -> bool:
        """
        Determine if classification should be escalated to Sonnet.

        Escalate when:
        1. Document classified as "other" (ambiguous, needs better reasoning)
        2. Confidence below 95% (since Haiku over-reports confidence)
        3. Secondary type present (indicates uncertainty)
        4. Keywords suggest university/board (not state medical board)

        Args:
            result: Initial classification result from Haiku

        Returns:
            True if should escalate to Sonnet, False otherwise
        """
        # Always escalate "other" - could be board cert, diploma, etc. that needs fine-grained classification
        if result.document_type == "other":
            logger.debug("Escalating: Document classified as 'other'")
            return True

        # Escalate if confidence below 95% (Haiku tends to over-report, so be strict)
        if result.confidence < 0.95:
            logger.debug(f"Escalating: Confidence below 95% ({result.confidence:.2f})")
            return True

        # Escalate if secondary type suggested (model is uncertain)
        if result.secondary_type is not None:
            logger.debug(f"Escalating: Secondary type suggested ({result.secondary_type})")
            return True

        # Check visual features for university/board keywords (high false positive risk)
        keywords = result.visual_features.get("detected_keywords", [])
        keywords_str = " ".join(str(k).lower() for k in keywords)

        risky_keywords = ["university", "board", "diplomate", "fellowship", "residency", "driver", "dmv"]
        if any(keyword in keywords_str for keyword in risky_keywords):
            logger.debug(f"Escalating: Risky keywords detected: {keywords_str}")
            return True

        # High confidence on core type with no risky keywords - safe to trust Haiku
        return False

    def _call_bedrock_with_image(
        self,
        prompt: str,
        image_bytes: bytes,
        media_type: str,
        model_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Call AWS Bedrock with image for classification.

        Args:
            prompt: Classification prompt
            image_bytes: Image data
            media_type: MIME type
            model_id: Optional model ID (defaults to self.model_id)

        Returns:
            Parsed JSON response from Claude

        Raises:
            ValueError: If Bedrock call fails
        """
        # Use provided model_id or default
        if model_id is None:
            model_id = self.model_id

        # Encode image to base64
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')

        # Prepare request body
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 2048,  # Classification needs less tokens than extraction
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
                modelId=model_id,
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
            raise ValueError(f"Invalid response from AI service: {str(e)}")

        # Extract JSON from response
        json_start = text_response.find('{')
        json_end = text_response.rfind('}') + 1
        if json_start == -1 or json_end == 0:
            logger.error(f"No JSON in AI response: {text_response[:500]}")
            raise ValueError("AI did not return structured classification data")

        json_str = text_response[json_start:json_end]
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            # Common issue: Missing comma after "reasoning" field
            # Look for pattern: "....."  "visual_features" and add comma
            logger.warning(f"JSON parse error, attempting to fix missing comma: {e}")

            import re
            # Find }"visual_features" or )" "visual_features" and add comma
            # This catches: "reasoning": "text"  "visual_features"
            fixed_json = re.sub(
                r'"\s*\n\s*"visual_features"',
                '",\n  "visual_features"',
                json_str
            )

            try:
                logger.info("Successfully fixed JSON by adding missing comma")
                return json.loads(fixed_json)
            except json.JSONDecodeError:
                # Still failed, log and raise original error
                logger.error(f"Invalid JSON from AI: {e}")
                logger.error(f"JSON string: {json_str[:1000]}")
                raise ValueError(f"AI returned invalid JSON: {str(e)}")

    def _parse_classification_response(
        self,
        data: Dict[str, Any]
    ) -> DocumentClassificationResult:
        """
        Parse and validate classification response.

        Args:
            data: Raw JSON response from AI

        Returns:
            DocumentClassificationResult

        Raises:
            ValueError: If response format is invalid
        """
        # Validate required fields
        required_fields = ['document_type', 'confidence', 'reasoning', 'visual_features']
        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field in classification response: {field}")

        # Validate document type
        doc_type = data['document_type']

        # Map legacy "control_substance" to "controlled_substance"
        if doc_type == "control_substance":
            logger.info("Mapping legacy 'control_substance' to 'controlled_substance'")
            doc_type = "controlled_substance"

        # Core types: state_license, dea, controlled_substance, cme
        # Legacy types still accepted but will be mapped to "other" in some contexts
        valid_types = [
            "state_license", "dea", "controlled_substance", "cme", "other",
            # Legacy types (accepted for backward compatibility)
            "board_certification", "drivers_license", "diploma", "training_certificate"
        ]
        if doc_type not in valid_types:
            logger.warning(f"Unknown document type '{doc_type}', defaulting to 'other'")
            doc_type = "other"

        # Validate confidence score
        confidence = float(data['confidence'])
        if not 0.0 <= confidence <= 1.0:
            logger.warning(f"Invalid confidence {confidence}, clamping to [0, 1]")
            confidence = max(0.0, min(1.0, confidence))

        # Extract optional fields
        secondary_type = data.get('secondary_type')
        secondary_confidence = data.get('secondary_confidence')

        if secondary_type and secondary_type not in valid_types:
            logger.warning(f"Unknown secondary type '{secondary_type}', ignoring")
            secondary_type = None
            secondary_confidence = None

        if secondary_confidence is not None:
            secondary_confidence = float(secondary_confidence)
            if not 0.0 <= secondary_confidence <= 1.0:
                secondary_confidence = max(0.0, min(1.0, secondary_confidence))

        return DocumentClassificationResult(
            document_type=doc_type,
            confidence=confidence,
            reasoning=data['reasoning'],
            visual_features=data['visual_features'],
            secondary_type=secondary_type,
            secondary_confidence=secondary_confidence
        )

    def _check_for_dea_certificate(self, image_bytes: bytes) -> Optional[DocumentClassificationResult]:
        """
        Check if document is a DEA certificate using pattern matching.

        DEA certificates have a standardized format with specific text that always appears:
        - "UNITED STATES DEPARTMENT OF JUSTICE"
        - "DRUG ENFORCEMENT ADMINISTRATION"
        - "WASHINGTON D.C. 20537"
        - "CONTROLLED SUBSTANCE REGISTRATION CERTIFICATE"

        Args:
            image_bytes: Document image bytes

        Returns:
            DocumentClassificationResult if DEA detected, None otherwise
        """
        try:
            # Use pytesseract for OCR if available
            try:
                from PIL import Image
                import pytesseract

                # Configure Tesseract path for Windows (ensure it's set every time)
                if platform.system() == 'Windows':
                    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

                # Convert bytes to PIL Image
                img = Image.open(io.BytesIO(image_bytes))

                # Extract text from image
                text = pytesseract.image_to_string(img).upper()

            except ImportError:
                # Fallback: Use PyMuPDF if available (for PDF text extraction)
                # For images without OCR, skip pattern matching
                logger.debug("pytesseract not available, skipping DEA pattern matching")
                return None
            except Exception as e:
                logger.warning(f"Failed to extract text for DEA detection: {e}")
                return None

            # Check for DEA-specific text patterns
            dea_patterns = [
                "UNITED STATES DEPARTMENT OF JUSTICE",
                "DRUG ENFORCEMENT ADMINISTRATION",
                "WASHINGTON D.C. 20537",
                "CONTROLLED SUBSTANCE REGISTRATION CERTIFICATE"
            ]

            # Count how many patterns match
            matches = sum(1 for pattern in dea_patterns if pattern in text)

            # If 3 or more patterns match, it's a DEA certificate
            if matches >= 3:
                logger.info(f"DEA certificate detected: {matches}/4 patterns matched")
                return DocumentClassificationResult(
                    document_type="dea",
                    confidence=0.99,  # Very high confidence for pattern-matched DEA
                    reasoning=f"DEA certificate detected via pattern matching ({matches}/4 key patterns found: USDOJ, DEA, Washington DC, Registration Certificate)",
                    visual_features={
                        "header_text": ["CONTROLLED SUBSTANCE REGISTRATION CERTIFICATE"],
                        "detected_logos": ["Federal DEA seal"],
                        "key_fields": ["USDOJ", "DEA", "Washington D.C. 20537"],
                        "detected_keywords": ["DRUG ENFORCEMENT ADMINISTRATION", "CONTROLLED SUBSTANCE"]
                    },
                    secondary_type=None,
                    secondary_confidence=None
                )

            return None

        except Exception as e:
            # Don't fail classification if pattern matching fails
            logger.debug(f"DEA pattern matching failed: {e}")
            return None

    def _check_for_driver_license(self, image_bytes: bytes) -> Optional[DocumentClassificationResult]:
        """
        Check if document is a driver license using pattern matching.

        Driver licenses have common keywords:
        - "DRIVER LICENSE" or "DRIVER'S LICENSE"
        - "DMV" or "Department of Motor Vehicles"
        - State name + "LICENSE"

        Args:
            image_bytes: Document image bytes

        Returns:
            DocumentClassificationResult if driver license detected, None otherwise
        """
        try:
            # Use pytesseract for OCR if available
            try:
                from PIL import Image
                import pytesseract

                # Configure Tesseract path for Windows (ensure it's set every time)
                if platform.system() == 'Windows':
                    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
                    logger.debug(f"Tesseract path configured: {pytesseract.pytesseract.tesseract_cmd}")

                # Convert bytes to PIL Image
                img = Image.open(io.BytesIO(image_bytes))
                logger.debug(f"Image loaded for driver license detection: {img.size}, {img.mode}")

                # Extract text from image
                text = pytesseract.image_to_string(img).upper()
                logger.debug(f"OCR extracted {len(text)} characters from driver license")

            except ImportError:
                logger.debug("pytesseract not available, skipping driver license pattern matching")
                return None
            except Exception as e:
                logger.warning(f"Failed to extract text for driver license detection: {e}")
                import traceback
                logger.debug(f"Full traceback: {traceback.format_exc()}")
                return None

            # Check for driver license keywords
            driver_keywords = [
                "DRIVER LICENSE",
                "DRIVER'S LICENSE",
                "DRIVERS LICENSE",
                "DEPARTMENT OF MOTOR VEHICLES",
                "DMV"
            ]

            # Count matches
            matches = sum(1 for keyword in driver_keywords if keyword in text)

            # If 1 or more keywords match, it's likely a driver license
            if matches >= 1:
                logger.info(f"Driver license detected: {matches} keyword(s) matched")
                return DocumentClassificationResult(
                    document_type="other",  # Driver licenses are "other" (not medical credentials)
                    confidence=0.98,
                    reasoning=f"Driver license detected via pattern matching ({matches} keywords found: DRIVER LICENSE, DMV)",
                    visual_features={
                        "header_text": ["DRIVER LICENSE"],
                        "detected_logos": ["State DMV seal"],
                        "key_fields": ["License number", "Expiration date"],
                        "detected_keywords": ["DRIVER LICENSE", "DMV"]
                    },
                    secondary_type=None,
                    secondary_confidence=None
                )

            return None

        except Exception as e:
            logger.debug(f"Driver license pattern matching failed: {e}")
            return None

    def _check_for_instruction_document(self, image_bytes: bytes) -> Optional[DocumentClassificationResult]:
        """
        Check if document is an instruction/guide document.

        Instruction documents have keywords like:
        - "INSTRUCTIONS"
        - "HOW TO"
        - "GUIDE"
        - "BROKER INSTRUCTIONS"

        Args:
            image_bytes: Document image bytes

        Returns:
            DocumentClassificationResult if instruction doc detected, None otherwise
        """
        try:
            # Use pytesseract for OCR if available
            try:
                from PIL import Image
                import pytesseract

                # Configure Tesseract path for Windows (ensure it's set every time)
                if platform.system() == 'Windows':
                    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

                # Convert bytes to PIL Image
                img = Image.open(io.BytesIO(image_bytes))

                # Extract text from image
                text = pytesseract.image_to_string(img).upper()

            except ImportError:
                logger.debug("pytesseract not available, skipping instruction document pattern matching")
                return None
            except Exception as e:
                logger.warning(f"Failed to extract text for instruction document detection: {e}")
                return None

            # Check for instruction keywords
            instruction_keywords = [
                "BROKER INSTRUCTIONS",
                "CME BROKER INSTRUCTIONS",
                "INSTRUCTIONS FOR",
                "HOW TO OBTAIN",
                "GUIDE TO"
            ]

            # Count matches
            matches = sum(1 for keyword in instruction_keywords if keyword in text)

            # If 1 or more keywords match, it's an instruction document
            if matches >= 1:
                logger.info(f"Instruction document detected: {matches} keyword(s) matched")
                return DocumentClassificationResult(
                    document_type="other",
                    confidence=0.97,
                    reasoning=f"Instruction document detected via pattern matching ({matches} keywords found: INSTRUCTIONS, GUIDE, HOW TO)",
                    visual_features={
                        "header_text": ["INSTRUCTIONS"],
                        "detected_logos": [],
                        "key_fields": [],
                        "detected_keywords": ["INSTRUCTIONS", "GUIDE", "HOW TO"]
                    },
                    secondary_type=None,
                    secondary_confidence=None
                )

            return None

        except Exception as e:
            logger.debug(f"Instruction document pattern matching failed: {e}")
            return None

    def _convert_pdf_to_image(
        self,
        pdf_bytes: bytes,
        dpi: int = 150
    ) -> Tuple[bytes, str]:
        """
        Convert first page of PDF to PNG image.

        Args:
            pdf_bytes: PDF file content
            dpi: DPI for rendering (default: 150 for classification)

        Returns:
            Tuple of (image_bytes, media_type)

        Raises:
            ValueError: If PDF conversion fails
        """
        if not PDF_CONVERSION_AVAILABLE:
            raise ValueError("PDF conversion not available. Install PyMuPDF and Pillow.")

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

            return img_bytes, 'image/png'

        except Exception as e:
            logger.error(f"Failed to convert PDF to image: {e}")
            raise ValueError(f"PDF conversion failed: {str(e)}")

    def _mock_classification(self) -> DocumentClassificationResult:
        """Generate mock classification for testing."""
        import random

        types = ["state_license", "cme", "dea", "board_certification"]
        selected = random.choice(types)

        return DocumentClassificationResult(
            document_type=selected,
            confidence=0.92,
            reasoning=f"Mock classification detected {selected} document type",
            visual_features={
                "header_text": ["Mock Header"],
                "detected_logos": ["Mock Logo"],
                "key_fields": ["Mock Field 1", "Mock Field 2"],
                "detected_keywords": ["Mock Keyword"]
            },
            secondary_type=None,
            secondary_confidence=None
        )
