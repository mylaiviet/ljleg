"""
Background worker for processing async jobs from SQS queue.

This worker runs as a separate process/container and polls the SQS queue
for jobs (document parsing, notifications, reports).

Usage:
    python worker.py

Environment Variables:
    AWS_SQS_QUEUE_URL - SQS queue URL
    AWS_REGION - AWS region (default: us-east-1)
    WORKER_POLL_INTERVAL - Polling interval in seconds (default: 20)
    WORKER_MAX_MESSAGES - Max messages per batch (default: 10)

HIPAA Compliance:
    - All job processing is logged for audit trail
    - No PHI in queue messages (document IDs only)
    - Database transactions for job state management

Author: Claude Code
Created: 2025-11-08
Session: 20251108-225537
"""

import json
import logging
import time
import signal
import sys
from typing import Optional

from app.services.queue_service import get_queue_service
from app.services.job_processor import get_job_processor
from app.core.database import SessionLocal
from app.core.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global flag for graceful shutdown
shutdown_requested = False


def signal_handler(signum, frame):
    """Handle shutdown signals (SIGTERM, SIGINT)."""
    global shutdown_requested
    logger.info(f"Received signal {signum}. Initiating graceful shutdown...")
    shutdown_requested = True


def process_message(message: dict, job_processor, queue_service) -> bool:
    """
    Process a single SQS message.

    Args:
        message: SQS message dict
        job_processor: Job processor instance
        queue_service: Queue service instance

    Returns:
        True if processing succeeded and message should be deleted
    """
    message_id = message.get('MessageId')
    receipt_handle = message.get('ReceiptHandle')

    try:
        # Parse message body
        body = json.loads(message.get('Body', '{}'))
        job_id = body.get('job_id')
        job_type = body.get('job_type')

        logger.info(f"Processing message {message_id} (job: {job_id}, type: {job_type})")

        # Create database session for this job
        db = SessionLocal()

        try:
            # Process the job
            result = job_processor.process_job(body.get('job_data', {}), db)

            logger.info(
                f"Job {job_id} completed successfully: {result.get('status')}"
            )

            # Delete message from queue (job completed)
            queue_service.delete_message(receipt_handle)

            return True

        except Exception as e:
            logger.error(f"Job {job_id} processing failed: {e}", exc_info=True)

            # TODO: Implement retry logic with exponential backoff
            # For now, delete message to avoid infinite retries
            # In production, move to DLQ (dead letter queue)
            queue_service.delete_message(receipt_handle)

            return False

        finally:
            db.close()

    except Exception as e:
        logger.error(f"Failed to process message {message_id}: {e}", exc_info=True)

        # Delete malformed messages
        if receipt_handle:
            queue_service.delete_message(receipt_handle)

        return False


def worker_loop(
    poll_interval: int = 20,
    max_messages: int = 10,
    visibility_timeout: int = 300
):
    """
    Main worker loop - polls SQS and processes jobs.

    Args:
        poll_interval: Seconds to wait between polls (long polling)
        max_messages: Max messages to retrieve per poll
        visibility_timeout: Seconds message is hidden while processing
    """
    logger.info("Starting CredentialMate background worker...")
    logger.info(f"Config: poll_interval={poll_interval}s, max_messages={max_messages}")

    # Initialize services
    queue_service = get_queue_service()
    job_processor = get_job_processor()

    # Check queue connection
    try:
        attrs = queue_service.get_queue_attributes()
        queue_depth = attrs.get('ApproximateNumberOfMessages', 'unknown')
        logger.info(f"Connected to queue. Current depth: {queue_depth} messages")
    except Exception as e:
        logger.warning(f"Could not retrieve queue attributes: {e}")

    # Main processing loop
    messages_processed = 0
    errors_count = 0

    while not shutdown_requested:
        try:
            # Receive messages from queue (long polling)
            messages = queue_service.receive_messages(
                max_messages=max_messages,
                wait_time_seconds=poll_interval,
                visibility_timeout=visibility_timeout
            )

            if not messages:
                logger.debug("No messages in queue. Waiting...")
                continue

            logger.info(f"Received {len(messages)} messages from queue")

            # Process each message
            for message in messages:
                if shutdown_requested:
                    logger.info("Shutdown requested. Stopping message processing.")
                    break

                success = process_message(message, job_processor, queue_service)

                if success:
                    messages_processed += 1
                else:
                    errors_count += 1

            # Log statistics
            if messages_processed % 10 == 0 and messages_processed > 0:
                logger.info(
                    f"Worker stats: {messages_processed} processed, "
                    f"{errors_count} errors"
                )

        except KeyboardInterrupt:
            logger.info("KeyboardInterrupt received. Shutting down...")
            break

        except Exception as e:
            logger.error(f"Worker loop error: {e}", exc_info=True)
            errors_count += 1

            # Back off on repeated errors
            if errors_count >= 5:
                logger.warning("Multiple errors. Backing off for 60 seconds...")
                time.sleep(60)
                errors_count = 0

    logger.info(
        f"Worker shutting down. "
        f"Total processed: {messages_processed}, errors: {errors_count}"
    )


def main():
    """Main entry point for worker."""
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    # Get configuration from environment
    poll_interval = int(getattr(settings, 'WORKER_POLL_INTERVAL', 20))
    max_messages = int(getattr(settings, 'WORKER_MAX_MESSAGES', 10))
    visibility_timeout = int(getattr(settings, 'WORKER_VISIBILITY_TIMEOUT', 300))

    logger.info("="*70)
    logger.info("CredentialMate Background Worker")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Queue URL: {getattr(settings, 'AWS_SQS_QUEUE_URL', 'Not configured (using mock)')}")
    logger.info("="*70)

    try:
        worker_loop(
            poll_interval=poll_interval,
            max_messages=max_messages,
            visibility_timeout=visibility_timeout
        )
    except Exception as e:
        logger.critical(f"Worker crashed: {e}", exc_info=True)
        sys.exit(1)

    logger.info("Worker exited cleanly")
    sys.exit(0)


if __name__ == "__main__":
    main()
