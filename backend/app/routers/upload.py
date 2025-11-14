"""
Document upload API endpoints.

Provides endpoints for:
- Uploading and parsing medical license documents
- Uploading and parsing CME certificates
- AI-powered data extraction

Author: Claude Code
Module: upload
Created: 2025-11-05
"""

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Literal
from sqlalchemy.orm import Session
from datetime import datetime
import logging
import os

from app.core.security import get_current_user_id
from app.core.database import get_db
from app.core.config import settings
from app.schemas.document_upload import (
    DocumentParseResponse,
    DocumentUploadError
)
from app.schemas.document import DocumentResponse
from app.services.document_parser import DocumentParserService
from app.services.file_storage import get_file_storage_service
from app.services.s3_storage import get_s3_storage_service
from app.services.file_validation import FileValidationService
from app.services.data_validator import validate_and_normalize  # Session: 20251111-CSV-PARSER
from app.models.document import Document as DocumentModel, DocumentType, DocumentStatus
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/upload", tags=["upload"])


# Initialize document parser service
# Use mock mode if AWS credentials not configured (development/testing)
USE_MOCK_PARSER = os.getenv("USE_MOCK_DOCUMENT_PARSER", "false").lower() == "true"
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

document_parser = DocumentParserService(
    aws_region=AWS_REGION,
    use_mock=USE_MOCK_PARSER
)


@router.post(
    "/parse-document",
    response_model=DocumentParseResponse,
    status_code=status.HTTP_200_OK,
    summary="Parse document with AI",
    description="""
Upload a medical license or CME certificate and extract structured data using AI.

**Supported formats**: PDF, JPG, PNG
**Max file size**: 10MB
**AI Model**: AWS Bedrock (Claude 3 Sonnet)

**Document types**:
- `license`: Medical license (state, license number, expiration, etc.)
- `cme_certificate`: CME certificate (title, credits, completion date, etc.)

**Response includes**:
- Extracted structured data
- Confidence scores (overall and per-field)
- Warnings for low-confidence fields
- Processing time

**HIPAA Compliance**:
- Uses AWS Bedrock with BAA (Business Associate Agreement)
- No data retention by AI model
- All requests logged for audit trail
    """
)
async def parse_document(
    file: UploadFile = File(..., description="Document file (PDF, JPG, PNG)"),
    document_type: Literal["license", "cme_certificate"] = Form(
        ...,
        description="Type of document: 'license' or 'cme_certificate'"
    ),
    user_id: str = Depends(get_current_user_id)
) -> DocumentParseResponse:
    """
    Parse uploaded document and extract structured data.

    Args:
        file: Uploaded document file
        document_type: Type of document (license or cme_certificate)
        user_id: Current authenticated user ID

    Returns:
        DocumentParseResponse with extracted data or error

    Raises:
        HTTPException: 400 for unsupported file types, 500 for parsing errors
    """
    # HIPAA-008 AUTH AUDIT: Log upload request with auth context
    logger.info(
        f"[UPLOAD_AUTH] parse-document request | "
        f"user_id={user_id} | type={document_type} | "
        f"filename={file.filename} | content_type={file.content_type}"
    )

    try:
        # Read file content
        file_content = await file.read()

        # Validate file size
        if len(file_content) > document_parser.MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=DocumentUploadError(
                    detail=f"File too large. Maximum size: {document_parser.MAX_FILE_SIZE_MB}MB",
                    error_code="FILE_TOO_LARGE",
                    suggestions=[
                        "Compress your PDF file",
                        "Use a lower resolution image",
                        "Split multi-page documents"
                    ]
                ).model_dump()
            )

        # Validate file type
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=DocumentUploadError(
                    detail="Filename is required",
                    error_code="MISSING_FILENAME",
                    suggestions=["Ensure file has a valid name with extension"]
                ).model_dump()
            )

        file_ext = f".{file.filename.lower().split('.')[-1]}" if '.' in file.filename else ''
        if file_ext not in document_parser.SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=DocumentUploadError(
                    detail=f"Unsupported file type. Supported: {', '.join(document_parser.SUPPORTED_EXTENSIONS)}",
                    error_code="UNSUPPORTED_FILE_TYPE",
                    suggestions=[
                        "Convert document to PDF format",
                        "Take a photo and save as JPG/PNG"
                    ]
                ).model_dump()
            )

        # Parse based on document type
        if document_type == "license":
            response = document_parser.parse_license_document(
                file_content=file_content,
                filename=file.filename
            )
        else:  # cme_certificate
            response = document_parser.parse_cme_certificate(
                file_content=file_content,
                filename=file.filename
            )

        # Log result for audit trail
        if response.success:
            logger.info(
                f"Document parsed successfully: type={document_type}, "
                f"confidence={response.license_data.confidence_score if response.license_data else response.cme_data.confidence_score}, "
                f"user_id={user_id}"
            )
        else:
            logger.warning(
                f"Document parsing failed: type={document_type}, "
                f"error={response.error}, user_id={user_id}"
            )

        return response

    except HTTPException:
        # Re-raise HTTP exceptions
        raise

    except Exception as e:
        logger.error(f"Unexpected error parsing document: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=DocumentUploadError(
                detail="Internal server error while parsing document",
                error_code="INTERNAL_ERROR",
                suggestions=[
                    "Try again in a few moments",
                    "Ensure document is not corrupted",
                    "Contact support if issue persists"
                ]
            ).model_dump()
        )


@router.post(
    "/parse-document-auto",
    status_code=status.HTTP_200_OK,
    summary="Parse document with auto-detection (Hybrid AI)",
    description="""
Upload any medical document and automatically detect its type using AI.

**Parsing Method**: Hybrid approach (intelligent routing)
- High confidence (≥90%): Fast rigid schema parsing
- Medium/Low confidence (<90%): Conversational multi-turn parsing with explanations

**Supported formats**: PDF, JPG, PNG
**Max file size**: 10MB
**AI Model**: AWS Bedrock (Claude 3 Sonnet)

**Auto-detected document types**:
- `state_license`: State medical license
- `board_certification`: Board certification
- `cme`: CME certificate
- `dea`: DEA registration
- `controlled_substance`: Controlled substance registration
- `drivers_license`: Driver's license
- `diploma`: Medical degree/diploma
- `other`: Other medical documents

**Response includes**:
- document_type: Detected document type
- extracted_data: Extracted structured data matching the document type
- confidence_score: Overall confidence (0.0-1.0)
- field_confidence: Per-field confidence scores
- warnings: Array of warnings for low-confidence fields
- **parsing_method**: Method used ('rigid_schema', 'conversational', or 'conversational_fallback')
- **parsing_metadata**: Routing decision, uncertainties, recommendations (for conversational parsing)

**HIPAA Compliance**:
- Uses AWS Bedrock with BAA (Business Associate Agreement)
- No data retention by AI model
- All requests logged for audit trail
    """
)
async def parse_document_auto(
    file: UploadFile = File(..., description="Document file (PDF, JPG, PNG)"),
    user_id: str = Depends(get_current_user_id)
):
    """
    Parse uploaded document with automatic type detection.

    Args:
        file: Uploaded document file
        user_id: Current authenticated user ID

    Returns:
        Dict with document_type, extracted_data, confidence_score, field_confidence, warnings

    Raises:
        HTTPException: 400 for unsupported file types, 500 for parsing errors
    """
    # HIPAA-008 AUTH AUDIT: Log auto-detection upload request with auth context
    logger.info(
        f"[UPLOAD_AUTH] parse-document-auto request | "
        f"user_id={user_id} | filename={file.filename} | "
        f"content_type={file.content_type}"
    )

    try:
        # Read file content
        file_content = await file.read()

        # Validate file size
        if len(file_content) > document_parser.MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "detail": f"File too large. Maximum size: {document_parser.MAX_FILE_SIZE_MB}MB",
                    "error_code": "FILE_TOO_LARGE",
                    "suggestions": [
                        "Compress your PDF file",
                        "Use a lower resolution image",
                        "Split multi-page documents"
                    ]
                }
            )

        # Validate file type
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "detail": "Filename is required",
                    "error_code": "MISSING_FILENAME",
                    "suggestions": ["Ensure file has a valid name with extension"]
                }
            )

        file_ext = f".{file.filename.lower().split('.')[-1]}" if '.' in file.filename else ''
        if file_ext not in document_parser.SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "detail": f"Unsupported file type. Supported: {', '.join(document_parser.SUPPORTED_EXTENSIONS)}",
                    "error_code": "UNSUPPORTED_FILE_TYPE",
                    "suggestions": [
                        "Convert document to PDF format",
                        "Take a photo and save as JPG/PNG"
                    ]
                }
            )

        # Auto-detect and parse document using hybrid approach
        result = document_parser.parse_document_hybrid(
            file_content=file_content,
            filename=file.filename
        )

        # Validate and normalize extracted data (Session: 20251111-CSV-PARSER)
        doc_type = result.get('document_type')
        extracted_data = result.get('extracted_data', {})
        field_confidence = result.get('field_confidence', {})

        # Perform validation
        normalized_data, validation_result = validate_and_normalize(
            raw_data=extracted_data,
            doc_type=doc_type,
            field_confidence=field_confidence
        )

        # Add validation results to response
        result['validation'] = validation_result.to_dict()
        result['extracted_data'] = normalized_data  # Use normalized data

        # Add warnings for validation issues
        if not result.get('warnings'):
            result['warnings'] = []

        if validation_result.warnings:
            result['warnings'].extend(validation_result.warnings)

        # Check if document should be rejected due to validation errors
        if not validation_result.is_valid:
            logger.warning(
                f"Document validation failed: {validation_result.error_count} errors, "
                f"user_id={user_id}, doc_type={doc_type}"
            )
            # Include validation errors but don't reject - let user decide
            result['validation_failed'] = True

        # Log result for audit trail (including parsing method used)
        logger.info(
            f"Document auto-parsed: "
            f"detected_type={result.get('document_type')}, "
            f"confidence={result.get('confidence_score', 'N/A')}, "
            f"parsing_method={result.get('parsing_method', 'N/A')}, "
            f"validation_status={'PASS' if validation_result.is_valid else 'FAIL'}, "
            f"user_id={user_id}"
        )

        return result

    except HTTPException:
        # Re-raise HTTP exceptions
        raise

    except ValueError as e:
        # Handle validation errors from document parser
        logger.warning(f"Validation error in auto-parse: {e}, user_id={user_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "detail": str(e),
                "error_code": "VALIDATION_ERROR",
                "suggestions": [
                    "Ensure document is not corrupted",
                    "Try a different file format (PDF, JPG, PNG)"
                ]
            }
        )

    except Exception as e:
        logger.error(f"Unexpected error in auto-parse: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "detail": "Internal server error while parsing document",
                "error_code": "INTERNAL_ERROR",
                "suggestions": [
                    "Try again in a few moments",
                    "Ensure document is not corrupted",
                    "Contact support if issue persists"
                ]
            }
        )


@router.get(
    "/supported-formats",
    summary="Get supported file formats",
    description="Returns list of supported file formats and maximum file size."
)
async def get_supported_formats():
    """Get supported file formats and limits."""
    return {
        "supported_extensions": list(document_parser.SUPPORTED_EXTENSIONS),
        "max_file_size_mb": document_parser.MAX_FILE_SIZE_MB,
        "max_file_size_bytes": document_parser.MAX_FILE_SIZE_BYTES,
        "document_types": ["license", "cme_certificate", "auto"],
        "ai_model": document_parser.model_id,
        "mock_mode": document_parser.use_mock
    }


@router.post(
    "/save-document",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save parsed document",
    description="""
Save a parsed document after user review.

This endpoint:
1. Saves the uploaded file to storage
2. Creates a database record with extracted data
3. Returns the saved document with ID

Use this after parsing a document and user has reviewed the extracted data.
    """
)
async def save_document(
    file: UploadFile = File(..., description="Document file (PDF, JPG, PNG)"),
    document_type: str = Form(..., description="Detected document type"),
    extracted_data: str = Form(..., description="Extracted data (JSON string)"),
    confidence_score: float = Form(..., description="Overall confidence score"),
    parsing_method: str = Form(None, description="Parsing method used"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
) -> DocumentResponse:
    """
    Save parsed document after user review.

    Args:
        file: Uploaded document file
        document_type: Detected document type
        extracted_data: Extracted data as JSON string
        confidence_score: Overall confidence score
        parsing_method: Parsing method used
        db: Database session
        user_id: Current user ID

    Returns:
        DocumentResponse with saved document details

    Raises:
        HTTPException: 400 for validation errors, 500 for save errors
    """
    import json

    logger.info(
        f"Save document request: type={document_type}, "
        f"filename={file.filename}, user_id={user_id}"
    )

    try:
        # Read file content
        file_content = await file.read()

        # Get user for audit trail
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # 1. Validate file (size, type, content)
        validator = FileValidationService()
        validation_result = validator.validate_file(
            file_content=file_content,
            filename=file.filename,
            user_id=user_id
        )

        if not validation_result.is_valid:
            logger.warning(
                f"File validation failed: {validation_result.error}, "
                f"filename={file.filename}, user_id={user_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "detail": validation_result.error,
                    "error_code": "FILE_VALIDATION_FAILED",
                    "suggestions": [
                        "Ensure file is a valid PDF, JPG, or PNG",
                        "Check file size is under 10MB",
                        "Verify file is not corrupted"
                    ]
                }
            )

        # Log warnings (if any)
        if validation_result.warnings:
            logger.warning(
                f"File validation warnings: {validation_result.warnings}, "
                f"filename={file.filename}, user_id={user_id}"
            )

        # 2. Save file to storage (S3 or local based on configuration)
        if settings.FILE_STORAGE_TYPE == "s3":
            # Use S3 storage
            s3_storage = get_s3_storage_service()
            stored_filename, file_path = s3_storage.upload_file(
                file_content=file_content,
                original_filename=file.filename,
                user_id=user_id,
                metadata={
                    "document_type": document_type,
                    "data_classification": "phi",  # HIPAA: Protected Health Information
                    "confidence_score": str(confidence_score),
                    "parsing_method": parsing_method or "unknown",
                    "uploaded_by": user.full_name
                }
            )
            logger.info(
                f"File uploaded to S3: s3_key={file_path}, "
                f"filename={stored_filename}, user_id={user_id}"
            )
        else:
            # Use local storage (backward compatibility)
            file_storage = get_file_storage_service()
            stored_filename, file_path = file_storage.save_file(
                file_content=file_content,
                original_filename=file.filename,
                user_id=user_id
            )
            logger.info(
                f"File uploaded to local storage: path={file_path}, "
                f"filename={stored_filename}, user_id={user_id}"
            )

        # Parse extracted data JSON
        try:
            extracted_data_dict = json.loads(extracted_data)
        except json.JSONDecodeError:
            extracted_data_dict = {}

        # Determine MIME type
        file_ext = file.filename.lower().split('.')[-1] if '.' in file.filename else ''
        mime_type = {
            'pdf': 'application/pdf',
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'png': 'image/png'
        }.get(file_ext, 'application/octet-stream')

        # Create document record
        document = DocumentModel(
            user_id=user_id,
            document_type=DocumentType(document_type),
            document_status=DocumentStatus.APPROVED,  # User has reviewed
            original_filename=file.filename,
            stored_filename=stored_filename,
            file_path=file_path,
            file_size_bytes=len(file_content),
            mime_type=mime_type,
            extracted_data=extracted_data_dict,
            confidence_score=confidence_score,
            parsing_method=parsing_method,
            uploaded_by_name=user.full_name,
            uploaded_at=datetime.utcnow(),
            parsed_at=datetime.utcnow(),
            reviewed_at=datetime.utcnow()
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        logger.info(f"Document saved successfully: {document.id} by user {user_id}")

        return DocumentResponse(
            id=str(document.id),
            user_id=str(document.user_id),
            document_type=document.document_type,
            document_status=document.document_status,
            original_filename=document.original_filename,
            stored_filename=document.stored_filename,
            file_path=document.file_path,
            file_size_bytes=document.file_size_bytes,
            mime_type=document.mime_type,
            extracted_data=document.extracted_data,
            confidence_score=document.confidence_score,
            parsing_method=document.parsing_method,
            uploaded_by_name=document.uploaded_by_name,
            uploaded_at=document.uploaded_at,
            parsed_at=document.parsed_at,
            reviewed_at=document.reviewed_at,
            created_at=document.created_at,
            updated_at=document.updated_at,
            document_metadata=document.document_metadata
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to save document: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save document: {str(e)}"
        )


@router.get(
    "/health",
    summary="Health check",
    description="Check if upload service is operational."
)
async def health_check():
    """Health check for upload service."""
    return {
        "status": "healthy",
        "service": "document_upload",
        "bedrock_available": document_parser.bedrock_runtime is not None,
        "mock_mode": document_parser.use_mock
    }

