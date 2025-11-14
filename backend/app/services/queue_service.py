"""
SQS Queue Service for async job processing.

Handles queueing and retrieving background jobs for document parsing,
notifications, and other async tasks.

HIPAA Compliance:
- No PHI in queue messages (uses document IDs only)
- Message encryption via AWS SQS server-side encryption
- Audit logging for all queue operations

Author: Claude Code
Module: queue_service
Created: 2025-11-08
Session: 20251108-225537
"""

import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import uuid

try:
    import boto3
    from botocore.exceptions import ClientError
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False
    logging.warning("boto3 not installed. SQS integration disabled.")

from app.core.config import settings

logger = logging.getLogger(__name__)


class QueueService:
    """
    Service for managing SQS job queue operations.

    Supports:
    - Document parsing jobs
    - Notification delivery
    - Background report generation
    """

    def __init__(
        self,
        queue_url: Optional[str] = None,
        region: str = None,
        use_mock: bool = False
    ):
        """
        Initialize SQS queue service.

        Args:
            queue_url: SQS queue URL (from AWS Console or Terraform)
            region: AWS region
            use_mock: If True, simulate queue operations without AWS
        """
        self.queue_url = queue_url or getattr(settings, 'AWS_SQS_QUEUE_URL', None)
        self.region = region or settings.AWS_REGION
        self.use_mock = use_mock or not BOTO3_AVAILABLE

        if not self.use_mock and BOTO3_AVAILABLE:
            self.sqs_client = boto3.client(
                'sqs',
                region_name=self.region
            )
        else:
            self.sqs_client = None
            if not use_mock:
                logger.warning("SQS client not initialized. Using mock mode.")
                self.use_mock = True

        # In-memory mock queue for local development
        self._mock_queue: Dict[str, Dict[str, Any]] = {}

    def send_message(
        self,
        job_type: str,
        job_data: Dict[str, Any],
        delay_seconds: int = 0
    ) -> str:
        """
        Send a job message to the queue.

        Args:
            job_type: Type of job (e.g., "document_parse", "notification")
            job_data: Job parameters (no PHI - use IDs only)
            delay_seconds: Delay before job becomes visible (0-900 seconds)

        Returns:
            Job ID (message ID)

        Raises:
            ValueError: If queue operations fail
        """
        job_id = str(uuid.uuid4())

        message_body = {
            "job_id": job_id,
            "job_type": job_type,
            "job_data": job_data,
            "created_at": datetime.utcnow().isoformat(),
            "status": "queued"
        }

        if self.use_mock:
            # Mock mode: Store in memory
            self._mock_queue[job_id] = {
                **message_body,
                "status": "queued",
                "delay_seconds": delay_seconds
            }
            logger.info(f"Mock SQS: Queued job {job_id} (type: {job_type})")
            return job_id

        # Real SQS: Send message
        try:
            response = self.sqs_client.send_message(
                QueueUrl=self.queue_url,
                MessageBody=json.dumps(message_body),
                DelaySeconds=delay_seconds,
                MessageAttributes={
                    'JobType': {
                        'StringValue': job_type,
                        'DataType': 'String'
                    }
                }
            )

            message_id = response['MessageId']
            logger.info(
                f"Queued job {job_id} to SQS (type: {job_type}, message_id: {message_id})"
            )

            return job_id

        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            logger.error(f"SQS error [{error_code}]: {error_msg}")
            raise ValueError(f"Failed to queue job: {error_msg}")
        except Exception as e:
            logger.error(f"Failed to send SQS message: {e}")
            raise ValueError(f"Failed to queue job: {str(e)}")

    def receive_messages(
        self,
        max_messages: int = 10,
        wait_time_seconds: int = 20,
        visibility_timeout: int = 300
    ) -> list[Dict[str, Any]]:
        """
        Receive messages from the queue (for workers).

        Args:
            max_messages: Max messages to retrieve (1-10)
            wait_time_seconds: Long polling wait time (0-20)
            visibility_timeout: How long message is hidden (30-43200 seconds)

        Returns:
            List of messages with receipt handles
        """
        if self.use_mock:
            # Mock mode: Return queued items
            messages = []
            for job_id, job in list(self._mock_queue.items()):
                if job['status'] == 'queued':
                    messages.append({
                        'MessageId': job_id,
                        'Body': json.dumps(job),
                        'ReceiptHandle': f"mock-receipt-{job_id}"
                    })
                    # Mark as processing in mock
                    self._mock_queue[job_id]['status'] = 'processing'

                if len(messages) >= max_messages:
                    break

            return messages

        # Real SQS: Receive messages
        try:
            response = self.sqs_client.receive_message(
                QueueUrl=self.queue_url,
                MaxNumberOfMessages=max_messages,
                WaitTimeSeconds=wait_time_seconds,
                VisibilityTimeout=visibility_timeout,
                MessageAttributeNames=['All']
            )

            messages = response.get('Messages', [])
            logger.info(f"Received {len(messages)} messages from SQS")

            return messages

        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            logger.error(f"SQS error [{error_code}]: {error_msg}")
            return []
        except Exception as e:
            logger.error(f"Failed to receive SQS messages: {e}")
            return []

    def delete_message(self, receipt_handle: str) -> bool:
        """
        Delete a message from the queue (after processing).

        Args:
            receipt_handle: Receipt handle from receive_messages

        Returns:
            True if deleted successfully
        """
        if self.use_mock:
            # Mock mode: Remove from memory
            for job_id, job in list(self._mock_queue.items()):
                if f"mock-receipt-{job_id}" == receipt_handle:
                    self._mock_queue[job_id]['status'] = 'completed'
                    logger.info(f"Mock SQS: Deleted job {job_id}")
                    return True
            return False

        # Real SQS: Delete message
        try:
            self.sqs_client.delete_message(
                QueueUrl=self.queue_url,
                ReceiptHandle=receipt_handle
            )
            logger.info("Deleted message from SQS")
            return True

        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            logger.error(f"SQS error [{error_code}]: {error_msg}")
            return False
        except Exception as e:
            logger.error(f"Failed to delete SQS message: {e}")
            return False

    def get_queue_attributes(self) -> Dict[str, Any]:
        """
        Get queue statistics (depth, in-flight, etc).

        Returns:
            Dict with queue metrics
        """
        if self.use_mock:
            # Mock mode: Count items
            queued = sum(1 for j in self._mock_queue.values() if j['status'] == 'queued')
            processing = sum(1 for j in self._mock_queue.values() if j['status'] == 'processing')

            return {
                'ApproximateNumberOfMessages': queued,
                'ApproximateNumberOfMessagesNotVisible': processing,
                'ApproximateNumberOfMessagesDelayed': 0
            }

        # Real SQS: Get attributes
        try:
            response = self.sqs_client.get_queue_attributes(
                QueueUrl=self.queue_url,
                AttributeNames=['All']
            )

            return response.get('Attributes', {})

        except Exception as e:
            logger.error(f"Failed to get queue attributes: {e}")
            return {}


# Global queue service instance
_queue_service: Optional[QueueService] = None


def get_queue_service() -> QueueService:
    """
    Get or create global queue service instance.

    Returns:
        QueueService instance
    """
    global _queue_service

    if _queue_service is None:
        _queue_service = QueueService()

    return _queue_service
