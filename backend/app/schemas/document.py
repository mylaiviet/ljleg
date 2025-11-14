"""
Pydantic schemas for document API endpoints.

Author: Claude Code
Module: documents
Session: 20251108-145817
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class DocumentType(str, Enum):
    """Document type enumeration."""
    STATE_LICENSE = "state_license"
    BOARD_CERTIFICATION = "board_certification"
    CME = "cme"
    DEA = "dea"
    CONTROLLED_SUBSTANCE = "controlled_substance"
    DRIVERS_LICENSE = "drivers_license"
    DIPLOMA = "diploma"
    OTHER = "other"


class DocumentStatus(str, Enum):
    """Document processing status."""
    UPLOADED = "uploaded"
    PARSING = "parsing"
    PARSED = "parsed"
    REVIEW = "review"
    APPROVED = "approved"
    REJECTED = "rejected"
    ERROR = "error"


class DocumentBase(BaseModel):
    """Base schema for document data."""
    document_type: DocumentType
    document_status: DocumentStatus = DocumentStatus.UPLOADED


class DocumentCreate(DocumentBase):
    """Schema for creating a document."""
    original_filename: str = Field(..., min_length=1, max_length=255)
    stored_filename: str = Field(..., min_length=1, max_length=255)
    file_path: str = Field(..., min_length=1, max_length=512)
    file_size_bytes: float = Field(..., gt=0)
    mime_type: str = Field(..., min_length=1, max_length=100)
    uploaded_by_name: str = Field(..., min_length=1, max_length=255)

    # Optional parsed data
    extracted_data: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    parsing_method: Optional[str] = Field(None, max_length=50)
    document_metadata: Optional[Dict[str, Any]] = None


class DocumentUpdate(BaseModel):
    """Schema for updating a document."""
    document_status: Optional[DocumentStatus] = None
    extracted_data: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    reviewed_at: Optional[datetime] = None
    document_metadata: Optional[Dict[str, Any]] = None


class DocumentResponse(DocumentBase):
    """Schema for document response."""
    id: str
    user_id: str
    original_filename: str
    stored_filename: str
    file_path: str
    file_size_bytes: float
    mime_type: str

    # Parsed data
    extracted_data: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = None
    parsing_method: Optional[str] = None

    # Audit trail
    uploaded_by_name: str
    uploaded_at: datetime
    parsed_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    # Metadata
    document_metadata: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Schema for paginated document list response."""
    documents: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


class DocumentFilter(BaseModel):
    """Schema for filtering documents."""
    document_type: Optional[DocumentType] = None
    document_status: Optional[DocumentStatus] = None
    uploaded_after: Optional[datetime] = None
    uploaded_before: Optional[datetime] = None
    search: Optional[str] = Field(None, max_length=255, description="Search in filename")
