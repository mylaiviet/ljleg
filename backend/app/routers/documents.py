"""
Document management API endpoints.

Provides endpoints for:
- Listing user documents
- Retrieving document details
- Deleting documents
- Downloading document files

Author: Claude Code
Module: documents
Session: 20251108-145817
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_, and_
from typing import Optional
from datetime import datetime
import logging
import io

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.core.config import settings
from app.models.document import Document as DocumentModel, DocumentType, DocumentStatus
from app.models.user import User
from app.schemas.document import (
    DocumentResponse,
    DocumentListResponse,
    DocumentUpdate,
    DocumentFilter
)
from app.services.file_storage import get_file_storage_service
from app.services.s3_storage import get_s3_storage_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List user documents",
    description="Get paginated list of documents uploaded by current user with optional filters."
)
async def list_documents(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    document_type: Optional[str] = Query(None, description="Filter by document type"),
    document_status: Optional[str] = Query(None, description="Filter by status"),
    search: Optional[str] = Query(None, description="Search in filename"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
) -> DocumentListResponse:
    """
    List documents for current user with pagination and filtering.

    Args:
        page: Page number (1-indexed)
        page_size: Number of items per page
        document_type: Filter by document type
        document_status: Filter by status
        search: Search term for filename
        db: Database session
        user_id: Current user ID

    Returns:
        DocumentListResponse with paginated documents
    """
    try:
        # Build query
        query = db.query(DocumentModel).filter(DocumentModel.user_id == user_id)

        # Apply filters
        if document_type:
            query = query.filter(DocumentModel.document_type == document_type)

        if document_status:
            query = query.filter(DocumentModel.document_status == document_status)

        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                or_(
                    DocumentModel.original_filename.ilike(search_pattern),
                    DocumentModel.stored_filename.ilike(search_pattern)
                )
            )

        # Get total count
        total = query.count()

        # Apply pagination and ordering
        documents = (
            query
            .order_by(desc(DocumentModel.uploaded_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        # Convert to response models
        document_responses = [
            DocumentResponse(
                id=str(doc.id),
                user_id=str(doc.user_id),
                document_type=doc.document_type,
                document_status=doc.document_status,
                original_filename=doc.original_filename,
                stored_filename=doc.stored_filename,
                file_path=doc.file_path,
                file_size_bytes=doc.file_size_bytes,
                mime_type=doc.mime_type,
                extracted_data=doc.extracted_data,
                confidence_score=doc.confidence_score,
                parsing_method=doc.parsing_method,
                uploaded_by_name=doc.uploaded_by_name,
                uploaded_at=doc.uploaded_at,
                parsed_at=doc.parsed_at,
                reviewed_at=doc.reviewed_at,
                created_at=doc.created_at,
                updated_at=doc.updated_at,
                document_metadata=doc.document_metadata
            )
            for doc in documents
        ]

        has_more = (page * page_size) < total

        return DocumentListResponse(
            documents=document_responses,
            total=total,
            page=page,
            page_size=page_size,
            has_more=has_more
        )

    except Exception as e:
        logger.error(f"Error listing documents for user {user_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve documents"
        )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get document details",
    description="Get detailed information about a specific document."
)
async def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
) -> DocumentResponse:
    """
    Get document details by ID.

    Args:
        document_id: Document ID
        db: Database session
        user_id: Current user ID

    Returns:
        DocumentResponse with document details

    Raises:
        HTTPException: 404 if document not found or unauthorized
    """
    try:
        # Query document
        document = (
            db.query(DocumentModel)
            .filter(
                and_(
                    DocumentModel.id == document_id,
                    DocumentModel.user_id == user_id
                )
            )
            .first()
        )

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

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
        logger.error(f"Error retrieving document {document_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve document"
        )


@router.patch(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Update document",
    description="Update document status or metadata."
)
async def update_document(
    document_id: str,
    update_data: DocumentUpdate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
) -> DocumentResponse:
    """
    Update document.

    Args:
        document_id: Document ID
        update_data: Document update data
        db: Database session
        user_id: Current user ID

    Returns:
        Updated DocumentResponse

    Raises:
        HTTPException: 404 if document not found or unauthorized
    """
    try:
        # Query document
        document = (
            db.query(DocumentModel)
            .filter(
                and_(
                    DocumentModel.id == document_id,
                    DocumentModel.user_id == user_id
                )
            )
            .first()
        )

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        # Update fields
        if update_data.document_status is not None:
            document.document_status = update_data.document_status

        if update_data.extracted_data is not None:
            document.extracted_data = update_data.extracted_data

        if update_data.confidence_score is not None:
            document.confidence_score = update_data.confidence_score

        if update_data.reviewed_at is not None:
            document.reviewed_at = update_data.reviewed_at

        if update_data.document_metadata is not None:
            document.document_metadata = update_data.document_metadata

        # Save changes
        db.commit()
        db.refresh(document)

        logger.info(f"Document updated: {document_id} by user {user_id}")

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
        logger.error(f"Error updating document {document_id}: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update document"
        )


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete document",
    description="Delete document and associated file from storage."
)
async def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
) -> None:
    """
    Delete document and file.

    Args:
        document_id: Document ID
        db: Database session
        user_id: Current user ID

    Raises:
        HTTPException: 404 if document not found or unauthorized
    """
    try:
        # Query document
        document = (
            db.query(DocumentModel)
            .filter(
                and_(
                    DocumentModel.id == document_id,
                    DocumentModel.user_id == user_id
                )
            )
            .first()
        )

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        # Delete file from storage (S3 or local)
        if settings.FILE_STORAGE_TYPE == "s3":
            s3_storage = get_s3_storage_service()
            file_deleted = s3_storage.delete_file(document.file_path)
        else:
            file_storage = get_file_storage_service()
            file_deleted = file_storage.delete_file(document.file_path)

        if not file_deleted:
            logger.warning(f"File not found in storage: {document.file_path}")

        # Delete database record
        db.delete(document)
        db.commit()

        logger.info(f"Document deleted: {document_id} by user {user_id}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting document {document_id}: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete document"
        )


@router.get(
    "/{document_id}/download",
    summary="Download document file",
    description="""
Download the original uploaded file.

**S3 Storage Mode**: Returns redirect to pre-signed URL (300 redirect)
**Local Storage Mode**: Streams file directly (200 response)

Pre-signed URLs expire after 1 hour for security.
"""
)
async def download_document(
    document_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Download document file.

    When using S3 storage, this endpoint redirects to a pre-signed URL
    for direct download from S3 (more efficient, no proxy overhead).

    When using local storage, this endpoint streams the file directly.

    Args:
        document_id: Document ID
        db: Database session
        user_id: Current user ID

    Returns:
        RedirectResponse (S3) or StreamingResponse (local)

    Raises:
        HTTPException: 404 if document or file not found
    """
    try:
        # Query document
        document = (
            db.query(DocumentModel)
            .filter(
                and_(
                    DocumentModel.id == document_id,
                    DocumentModel.user_id == user_id
                )
            )
            .first()
        )

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        # Use S3 pre-signed URL if configured
        if settings.FILE_STORAGE_TYPE == "s3":
            s3_storage = get_s3_storage_service()

            # Generate pre-signed URL (valid for 1 hour)
            presigned_url = s3_storage.generate_presigned_url(
                s3_key=document.file_path,
                expiration=3600,  # 1 hour
                http_method="GET"
            )

            logger.info(
                f"Generated pre-signed URL for document download: "
                f"document_id={document_id}, user_id={user_id}"
            )

            # Redirect to pre-signed URL
            # Client will download directly from S3
            return RedirectResponse(
                url=presigned_url,
                status_code=status.HTTP_307_TEMPORARY_REDIRECT
            )

        else:
            # Use local storage - stream file through API
            file_storage = get_file_storage_service()
            file_content = file_storage.get_file(document.file_path)

            # Create streaming response
            file_stream = io.BytesIO(file_content)

            logger.info(
                f"Streaming document from local storage: "
                f"document_id={document_id}, user_id={user_id}"
            )

            return StreamingResponse(
                file_stream,
                media_type=document.mime_type,
                headers={
                    "Content-Disposition": f'attachment; filename="{document.original_filename}"',
                    "Content-Length": str(len(file_content))
                }
            )

    except HTTPException:
        raise
    except FileNotFoundError:
        logger.error(f"File not found in storage: {document.file_path}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document file not found in storage"
        )
    except Exception as e:
        logger.error(f"Error downloading document {document_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download document"
        )


@router.get(
    "/health",
    summary="Health check",
    description="Check if documents service is operational."
)
async def health_check():
    """Health check for documents service."""
    return {
        "status": "healthy",
        "service": "documents",
        "storage_type": get_file_storage_service().storage_type
    }
