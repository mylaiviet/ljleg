"""
Notification Scheduler Service using APScheduler

Initiative: NOTIF-001
Task: Phase 3 - Scheduler Integration (GREEN Phase)
Purpose: Schedule periodic batch processing of notification queue

Features:
- APScheduler with AsyncIOScheduler backend
- Configurable batch size and interval
- Exception handling and graceful shutdown
- Statistics tracking (runs, failures)
- Singleton pattern for application-wide instance

Architecture:
- Runs in background as FastAPI lifespan event
- Calls NotificationProcessor.process_batch() every 60 seconds
- Handles errors gracefully without crashing scheduler
- Thread-safe and async-compatible

Usage:
    from app.services.notification_scheduler import get_scheduler

    # Start scheduler (typically in FastAPI lifespan)
    scheduler = get_scheduler()
    scheduler.start()

    # Stop scheduler on shutdown
    scheduler.stop()

Author: Claude Code (Backend)
Session: 20251112-221052
TDD Phase: GREEN (implementation)
"""

import logging
from datetime import datetime
from typing import Optional, Dict, Any
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from app.services.queue_processor import get_processor

logger = logging.getLogger(__name__)


class NotificationScheduler:
    """
    APScheduler-based notification batch processor.

    Schedules periodic execution of NotificationProcessor.process_batch()
    to dequeue and send notifications from the notification_queue table.

    Configuration:
    - batch_size: Number of notifications to process per batch (default: 10)
    - interval_seconds: Seconds between batch runs (default: 60)

    Statistics:
    - total_runs: Total number of batch runs
    - successful_runs: Number of successful batch runs
    - failed_runs: Number of failed batch runs
    - last_run_at: Timestamp of last batch run
    - next_run_at: Timestamp of next scheduled run
    """

    def __init__(
        self,
        batch_size: int = 10,
        interval_seconds: int = 60
    ):
        """
        Initialize the notification scheduler.

        Args:
            batch_size: Number of notifications to process per batch
            interval_seconds: Seconds between batch processing runs
        """
        self.batch_size = batch_size
        self.interval_seconds = interval_seconds

        # Statistics
        self._total_runs = 0
        self._successful_runs = 0
        self._failed_runs = 0
        self._last_run_at: Optional[datetime] = None

        # Initialize AsyncIOScheduler
        self.scheduler = AsyncIOScheduler()

        # Add batch processor job
        self.scheduler.add_job(
            self._run_batch_processor,
            trigger=IntervalTrigger(seconds=interval_seconds),
            id="notification_batch_processor",
            name="Notification Batch Processor",
            replace_existing=True,
            max_instances=1,  # Only one instance running at a time
        )

        # Add event listeners for statistics
        self.scheduler.add_listener(
            self._on_job_executed,
            EVENT_JOB_EXECUTED
        )
        self.scheduler.add_listener(
            self._on_job_error,
            EVENT_JOB_ERROR
        )

        logger.info(
            f"Notification scheduler initialized "
            f"(batch_size={batch_size}, interval={interval_seconds}s)"
        )

    def _run_batch_processor(self):
        """
        Run the batch processor job.

        This method is called by APScheduler on the configured interval.
        It retrieves the NotificationProcessor and processes a batch.
        """
        try:
            self._total_runs += 1
            self._last_run_at = datetime.utcnow()

            logger.info(f"Starting notification batch processor (run #{self._total_runs})")

            # Get processor and run batch
            processor = get_processor()
            stats = processor.process_batch(batch_size=self.batch_size)

            logger.info(
                f"Batch processing complete: {stats}",
                extra={"stats": stats, "run_number": self._total_runs}
            )

            self._successful_runs += 1

        except Exception as e:
            self._failed_runs += 1
            logger.error(
                f"Batch processor job failed: {str(e)}",
                extra={"run_number": self._total_runs},
                exc_info=True
            )
            # Don't re-raise - scheduler should continue running

    def _on_job_executed(self, event):
        """Event listener for successful job execution."""
        logger.debug(f"Job {event.job_id} executed successfully")

    def _on_job_error(self, event):
        """Event listener for job errors."""
        logger.error(
            f"Job {event.job_id} raised an exception: {event.exception}",
            exc_info=event.exception
        )

    def start(self):
        """
        Start the scheduler.

        Begins scheduling batch processor jobs according to the
        configured interval. Safe to call multiple times.
        """
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Notification scheduler started")
        else:
            logger.warning("Notification scheduler already running")

    def stop(self, wait: bool = True):
        """
        Stop the scheduler gracefully.

        Args:
            wait: If True, wait for running jobs to finish before stopping
        """
        if self.scheduler.running:
            self.scheduler.shutdown(wait=wait)
            logger.info("Notification scheduler stopped")
        else:
            logger.warning("Notification scheduler not running")

    def get_stats(self) -> Dict[str, Any]:
        """
        Get scheduler statistics.

        Returns:
            Dictionary containing:
            - total_runs: Total number of batch runs
            - successful_runs: Number of successful runs
            - failed_runs: Number of failed runs
            - last_run_at: ISO timestamp of last run (or None)
            - next_run_at: ISO timestamp of next run (or None)
        """
        # Get next run time from scheduler
        next_run_at = None
        jobs = self.scheduler.get_jobs()
        for job in jobs:
            if job.id == "notification_batch_processor":
                next_run_at = job.next_run_time
                break

        return {
            "total_runs": self._total_runs,
            "successful_runs": self._successful_runs,
            "failed_runs": self._failed_runs,
            "last_run_at": self._last_run_at.isoformat() if self._last_run_at else None,
            "next_run_at": next_run_at.isoformat() if next_run_at else None,
        }

    def trigger_now(self):
        """
        Manually trigger a batch run immediately.

        Useful for testing or manual intervention.
        """
        logger.info("Manually triggering batch processor")
        self._run_batch_processor()


# Singleton instance
_scheduler: Optional[NotificationScheduler] = None


def get_scheduler(
    batch_size: int = 10,
    interval_seconds: int = 60
) -> NotificationScheduler:
    """
    Get or create singleton scheduler instance.

    Args:
        batch_size: Number of notifications per batch (default: 10)
        interval_seconds: Seconds between runs (default: 60)

    Returns:
        NotificationScheduler singleton instance
    """
    global _scheduler
    if _scheduler is None:
        _scheduler = NotificationScheduler(
            batch_size=batch_size,
            interval_seconds=interval_seconds
        )
    return _scheduler
