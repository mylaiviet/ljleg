"""
Document model for uploaded document tracking.

Tracks all documents uploaded by users including:
- Original files (licenses, certificates, etc.)
- Parsed metadata
- Upload history and audit trail

Author: Claude Code
Module: documents
Session: 20251108-145817
"""

from sqlalchemy import Column, String, DateTime, Enum as SQLEnum, ForeignKey, Index, Float
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class DocumentType(str, enum.Enum):
    """Document type enumeration (matches AI parser output)."""
    STATE_LICENSE = "state_license"
    BOARD_CERTIFICATION = "board_certification"
    CME = "cme"
    DEA = "dea"
    CONTROLLED_SUBSTANCE = "controlled_substance"
    DRIVERS_LICENSE = "drivers_license"
    DIPLOMA = "diploma"
    OTHER = "other"


class DocumentStatus(str, enum.Enum):
    """Document processing status."""
    UPLOADED = "uploaded"  # File uploaded, not yet parsed
    PARSING = "parsing"  # Currently being parsed by AI
    PARSED = "parsed"  # Successfully parsed
    REVIEW = "review"  # Awaiting user review
    APPROVED = "approved"  # User reviewed and approved
    REJECTED = "rejected"  # User rejected/marked invalid
    ERROR = "error"  # Parsing error occurred


class Document(Base):
    """
    Document model for tracking uploaded documents.

    Represents a document uploaded by a user for credential tracking.
    Stores file reference, parsed metadata, and processing status.
    All fields are considered PHI and must be handled according to HIPAA requirements.

    Attributes:
        id: Primary key (UUID)
        user_id: Foreign key to users.id (who uploaded)
        document_type: Type of document (state_license, cme, etc.)
        document_status: Processing status (uploaded, parsed, approved, etc.)
        original_filename: Original filename from upload
        stored_filename: Filename in storage system
        file_path: Full path to stored file (local or S3 key)
        file_size_bytes: File size in bytes
        mime_type: MIME type (application/pdf, image/jpeg, etc.)

        # Parsed data
        extracted_data: Full extracted data from AI parser (JSONB)
        confidence_score: Overall confidence score (0.0-1.0)
        parsing_method: Method used (rigid_schema, conversational, etc.)

        # Metadata
        uploaded_by_name: Name of person who uploaded (denormalized for audit)
        uploaded_at: Upload timestamp
        parsed_at: When parsing completed
        reviewed_at: When user reviewed
        created_at: Record creation timestamp
        updated_at: Last update timestamp
        document_metadata: Extensible JSONB metadata
    """

    __tablename__ = "documents"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Foreign key to user
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Document classification
    document_type = Column(
        SQLEnum(DocumentType, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True,
        comment="Document type from AI classification"
    )
    document_status = Column(
        SQLEnum(DocumentStatus, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=DocumentStatus.UPLOADED,
        index=True,
        comment="Processing status"
    )

    # File information
    original_filename = Column(String(255), nullable=False, comment="Original filename from upload")
    stored_filename = Column(String(255), nullable=False, unique=True, comment="Unique filename in storage")
    file_path = Column(String(512), nullable=False, comment="Full path or S3 key")
    file_size_bytes = Column(Float, nullable=False, comment="File size in bytes")
    mime_type = Column(String(100), nullable=False, comment="MIME type")

    # Parsed data (from AI)
    extracted_data = Column(JSONB, nullable=True, comment="Full extracted data from AI parser")
    confidence_score = Column(Float, nullable=True, comment="Overall confidence score (0.0-1.0)")
    parsing_method = Column(String(50), nullable=True, comment="Parsing method used (rigid_schema, conversational)")

    # Audit trail
    uploaded_by_name = Column(String(255), nullable=False, comment="Name of uploader (denormalized for audit)")
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="Upload timestamp")  # Index defined in __table_args__
    parsed_at = Column(DateTime, nullable=True, comment="When parsing completed")
    reviewed_at = Column(DateTime, nullable=True, comment="When user reviewed")

    # Timestamp fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="Record creation timestamp")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="Last update timestamp")

    # Extensible metadata
    document_metadata = Column(JSONB, nullable=True, comment="Additional metadata (HIPAA: audit all access)")

    # Relationships
    user = relationship("User", back_populates="documents")

    # Indexes for common queries
    __table_args__ = (
        Index("ix_documents_user_type", "user_id", "document_type"),  # List documents by user and type
        Index("ix_documents_user_status", "user_id", "document_status"),  # List documents by user and status
        Index("ix_documents_uploaded_at", "uploaded_at"),  # Sort by upload date
    )

    def __repr__(self):
        return (
            f"<Document(id={self.id}, type={self.document_type.value}, "
            f"filename={self.original_filename}, status={self.document_status.value})>"
        )
