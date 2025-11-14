"""
Document upload schemas.

Pydantic schemas for document upload and AI parsing responses.

Author: Claude Code
Module: document_upload
Created: 2025-11-05
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any, Literal, List
from datetime import date


class DocumentUploadRequest(BaseModel):
    """Request schema for document upload (multipart/form-data)."""

    document_type: Literal["license", "cme_certificate"] = Field(
        ...,
        description="Type of document being uploaded"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "document_type": "license"
            }
        }


class ParsedLicenseData(BaseModel):
    """Parsed data from a medical license document."""

    state: str = Field(..., description="US state code (e.g., 'CA', 'NY')")
    license_type: str = Field(..., description="Type of license (e.g., 'MD', 'DO', 'NP')")
    license_number: str = Field(..., description="License number")
    issue_date: Optional[date] = Field(None, description="License issue date")
    expiration_date: Optional[date] = Field(None, description="License expiration date")
    renewal_cycle_months: Optional[int] = Field(None, description="Renewal cycle in months")

    # Optional fields
    category: Optional[str] = Field(None, description="Document category (e.g., 'Controlled Substance', 'State Medical License')")
    provider_name: Optional[str] = Field(None, description="Provider name from document")
    npi: Optional[str] = Field(None, description="NPI number if present")

    # Metadata for additional details
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional extracted data (specialty, board certifications, etc.)"
    )

    # AI confidence scores
    confidence_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Overall confidence in extraction (0.0-1.0)"
    )
    field_confidence: Dict[str, float] = Field(
        default_factory=dict,
        description="Per-field confidence scores"
    )

    @field_validator('state')
    @classmethod
    def validate_state(cls, v: str) -> str:
        """Validate state code is 2 uppercase letters."""
        if len(v) != 2 or not v.isalpha():
            raise ValueError("State must be 2-letter code")
        return v.upper()

    class Config:
        json_schema_extra = {
            "example": {
                "state": "CA",
                "license_type": "MD",
                "license_number": "A123456",
                "issue_date": "2020-01-15",
                "expiration_date": "2025-01-15",
                "renewal_cycle_months": 24,
                "provider_name": "Dr. Jane Smith",
                "npi": "1234567890",
                "metadata": {
                    "specialty": "Internal Medicine",
                    "board_certified": True
                },
                "confidence_score": 0.95,
                "field_confidence": {
                    "state": 0.99,
                    "license_type": 0.98,
                    "license_number": 0.97,
                    "expiration_date": 0.92
                }
            }
        }


class ParsedCMEData(BaseModel):
    """Parsed data from a CME certificate document."""

    title: Optional[str] = Field(None, description="CME activity title")
    credits: Optional[float] = Field(None, ge=0, description="CME credits earned")
    completion_date: Optional[date] = Field(None, description="Date of completion")
    activity_type: Optional[str] = Field(None, description="Type of CME activity")
    category: Optional[str] = Field(None, description="CME category")

    # Optional fields
    provider: Optional[str] = Field(None, description="CME provider organization")
    state: Optional[str] = Field(None, description="State for which credits apply")
    certificate_number: Optional[str] = Field(None, description="Certificate number")

    # Metadata
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional extracted data (topics, hours, etc.)"
    )

    # AI confidence scores
    confidence_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Overall confidence in extraction (0.0-1.0)"
    )
    field_confidence: Dict[str, float] = Field(
        default_factory=dict,
        description="Per-field confidence scores"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Advanced Cardiology Update 2024",
                "credits": 10.0,
                "completion_date": "2024-03-15",
                "activity_type": "Conference",
                "category": "Category 1",
                "provider": "American College of Cardiology",
                "state": "CA",
                "certificate_number": "ACC-2024-12345",
                "metadata": {
                    "topics": ["Cardiology", "Heart Failure", "ECG"],
                    "hours": 10.0
                },
                "confidence_score": 0.93,
                "field_confidence": {
                    "title": 0.98,
                    "credits": 0.95,
                    "completion_date": 0.90,
                    "provider": 0.88
                }
            }
        }


class DocumentParseResponse(BaseModel):
    """Response from document parsing API."""

    success: bool = Field(..., description="Whether parsing was successful")
    document_type: Literal["license", "cme_certificate"] = Field(
        ...,
        description="Type of document that was parsed"
    )

    # Parsed data (one will be populated based on document_type)
    license_data: Optional[ParsedLicenseData] = None
    cme_data: Optional[ParsedCMEData] = None
    cme_activities: List[ParsedCMEData] = Field(
        default_factory=list,
        description="All CME activities extracted from the document (supports multi-activity bundles)"
    )

    # Error information
    error: Optional[str] = Field(None, description="Error message if parsing failed")
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-critical warnings about the extraction"
    )

    # Processing metadata
    processing_time_seconds: float = Field(..., description="Time taken to process")
    ai_model_used: str = Field(..., description="AI model used for parsing")

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "document_type": "license",
                "license_data": {
                    "state": "CA",
                    "license_type": "MD",
                    "license_number": "A123456",
                    "expiration_date": "2025-01-15",
                    "confidence_score": 0.95,
                    "field_confidence": {}
                },
                "cme_data": None,
                "cme_activities": [],
                "error": None,
                "warnings": ["Could not extract NPI from document"],
                "processing_time_seconds": 5.2,
                "ai_model_used": "anthropic.claude-3-sonnet-20240229"
            }
        }


class DocumentUploadError(BaseModel):
    """Error response for document upload."""

    detail: str = Field(..., description="Error message")
    error_code: str = Field(..., description="Machine-readable error code")
    suggestions: list[str] = Field(
        default_factory=list,
        description="Suggestions for fixing the error"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "detail": "Unsupported file type. Only PDF, JPG, and PNG are supported.",
                "error_code": "UNSUPPORTED_FILE_TYPE",
                "suggestions": [
                    "Convert your document to PDF format",
                    "Take a clear photo and upload as JPG/PNG"
                ]
            }
        }
