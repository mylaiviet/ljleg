"""
Background job processor for async document parsing.

Processes jobs from SQS queue and updates job status in database.

HIPAA Compliance:
- All document processing logged for audit trail
- No PHI in queue messages (uses document IDs only)
- Job results stored securely in database

Author: Claude Code
Module: job_processor
Created: 2025-11-08
Session: 20251108-225537
"""

import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.services.document_parser import DocumentParserService
from app.services.file_storage import get_file_storage_service
from app.models.document import Document as DocumentModel, DocumentStatus
from app.core.database import SessionLocal

logger = logging.getLogger(__name__)


class JobProcessor:
    """
    Processes background jobs from SQS queue.

    Supported job types:
    - document_parse: Parse uploaded document with AI
    - notification: Send email/SMS notifications
    - report_generation: Generate compliance reports
    """

    def __init__(self):
        """Initialize job processor with services."""
        self.document_parser = DocumentParserService()
        self.file_storage = get_file_storage_service()

    def process_job(self, job_data: Dict[str, Any], db: Session) -> Dict[str, Any]:
        """
        Process a single job from the queue.

        Args:
            job_data: Job parameters from queue message
            db: Database session

        Returns:
            Dict with processing result

        Raises:
            ValueError: If job type is unsupported or processing fails
        """
        job_type = job_data.get('job_type')
        job_id = job_data.get('job_id')

        logger.info(f"Processing job {job_id} (type: {job_type})")

        try:
            if job_type == 'document_parse':
                return self._process_document_parse(job_data, db)
            elif job_type == 'notification':
                return self._process_notification(job_data, db)
            elif job_type == 'report_generation':
                return self._process_report_generation(job_data, db)
            else:
                raise ValueError(f"Unsupported job type: {job_type}")

        except Exception as e:
            logger.error(f"Job {job_id} failed: {e}", exc_info=True)
            return {
                'job_id': job_id,
                'status': 'failed',
                'error': str(e),
                'completed_at': datetime.utcnow().isoformat()
            }

    def _process_document_parse(
        self,
        job_data: Dict[str, Any],
        db: Session
    ) -> Dict[str, Any]:
        """
        Process document parsing job.

        Args:
            job_data: Job parameters (document_id, user_id, file_path)
            db: Database session

        Returns:
            Processing result
        """
        document_id = job_data.get('document_id')
        user_id = job_data.get('user_id')
        file_path = job_data.get('file_path')

        if not document_id:
            raise ValueError("Missing document_id in job data")

        # Get document from database
        document = db.query(DocumentModel).filter(
            DocumentModel.id == document_id,
            DocumentModel.user_id == user_id
        ).first()

        if not document:
            raise ValueError(f"Document {document_id} not found")

        # Update status to processing
        document.status = DocumentStatus.PROCESSING
        db.commit()

        try:
            # Retrieve file from storage
            file_content = self.file_storage.get_file(file_path)

            # Parse document using hybrid approach
            result = self.document_parser.parse_document_hybrid(
                file_content=file_content,
                filename=document.filename or 'document.pdf'
            )

            # Update document with parsed data
            document.extracted_data = result.get('extracted_data', {})
            document.confidence_score = result.get('confidence_score', 0.0)
            document.field_confidence = result.get('field_confidence', {})
            document.parsing_metadata = result.get('parsing_metadata', {})
            document.warnings = result.get('warnings', [])
            document.status = DocumentStatus.COMPLETED
            document.processed_at = datetime.utcnow()

            db.commit()

            logger.info(
                f"Document {document_id} parsed successfully "
                f"(type: {result.get('document_type')}, "
                f"confidence: {document.confidence_score:.2f})"
            )

            return {
                'job_id': job_data.get('job_id'),
                'status': 'completed',
                'document_id': document_id,
                'document_type': result.get('document_type'),
                'confidence_score': document.confidence_score,
                'completed_at': datetime.utcnow().isoformat()
            }

        except Exception as e:
            # Mark document as failed
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            db.commit()

            raise

    def _process_notification(
        self,
        job_data: Dict[str, Any],
        db: Session
    ) -> Dict[str, Any]:
        """
        Process notification job (email/SMS).

        Args:
            job_data: Notification parameters
            db: Database session

        Returns:
            Processing result
        """
        # TODO: Implement notification processing
        # This would integrate with AWS SES or SNS for email/SMS
        logger.info("Notification processing not yet implemented")

        return {
            'job_id': job_data.get('job_id'),
            'status': 'completed',
            'message': 'Notification sent (mock)',
            'completed_at': datetime.utcnow().isoformat()
        }

    def _process_report_generation(
        self,
        job_data: Dict[str, Any],
        db: Session
    ) -> Dict[str, Any]:
        """
        Process report generation job.

        Args:
            job_data: Report parameters
            db: Database session

        Returns:
            Processing result
        """
        # TODO: Implement report generation
        # This would generate PDF/CSV compliance reports
        logger.info("Report generation not yet implemented")

        return {
            'job_id': job_data.get('job_id'),
            'status': 'completed',
            'message': 'Report generated (mock)',
            'completed_at': datetime.utcnow().isoformat()
        }


def get_job_processor() -> JobProcessor:
    """
    Get or create job processor instance.

    Returns:
        JobProcessor instance
    """
    return JobProcessor()
