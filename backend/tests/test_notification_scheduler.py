"""
Tests for APScheduler-based Notification Batch Processor

Initiative: NOTIF-001
Task: Phase 3 - Scheduler Integration (RED Phase)
Purpose: Test APScheduler configuration and batch processing jobs

Test Coverage:
- Scheduler initialization and configuration
- Job registration (batch processor job)
- Job execution and error handling
- Graceful shutdown
- Interval configuration (every 60 seconds)

Author: Claude Code (Backend)
Session: 20251112-221052
TDD Phase: RED (failing tests)
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

# Import the scheduler service (doesn't exist yet - TDD RED)
from app.services.notification_scheduler import NotificationScheduler, get_scheduler


class TestNotificationSchedulerBasics:
    """Test basic scheduler initialization and configuration."""

    def test_scheduler_initializes_with_asyncio_scheduler(self):
        """Scheduler should initialize with AsyncIOScheduler."""
        scheduler = NotificationScheduler()
        assert scheduler is not None
        assert isinstance(scheduler.scheduler, AsyncIOScheduler)
        assert scheduler.scheduler.state == 0  # STATE_STOPPED

    def test_scheduler_starts_successfully(self):
        """Scheduler should start without errors."""
        scheduler = NotificationScheduler()
        scheduler.start()
        assert scheduler.scheduler.state == 1  # STATE_RUNNING
        scheduler.stop()

    def test_scheduler_stops_gracefully(self):
        """Scheduler should stop gracefully and wait for running jobs."""
        scheduler = NotificationScheduler()
        scheduler.start()
        scheduler.stop()
        assert scheduler.scheduler.state == 2  # STATE_STOPPED

    def test_scheduler_is_singleton(self):
        """get_scheduler() should return the same instance."""
        scheduler1 = get_scheduler()
        scheduler2 = get_scheduler()
        assert scheduler1 is scheduler2


class TestBatchProcessorJob:
    """Test batch processor job registration and execution."""

    def test_batch_processor_job_registered(self):
        """Scheduler should register the batch processor job."""
        scheduler = NotificationScheduler()
        scheduler.start()

        # Check that the job is registered
        jobs = scheduler.scheduler.get_jobs()
        assert len(jobs) > 0

        # Find the batch processor job
        batch_job = None
        for job in jobs:
            if job.id == "notification_batch_processor":
                batch_job = job
                break

        assert batch_job is not None
        assert batch_job.id == "notification_batch_processor"
        scheduler.stop()

    def test_batch_processor_job_uses_interval_trigger(self):
        """Batch processor job should use IntervalTrigger."""
        scheduler = NotificationScheduler()
        scheduler.start()

        jobs = scheduler.scheduler.get_jobs()
        batch_job = None
        for job in jobs:
            if job.id == "notification_batch_processor":
                batch_job = job
                break

        assert batch_job is not None
        assert isinstance(batch_job.trigger, IntervalTrigger)
        scheduler.stop()

    def test_batch_processor_interval_is_60_seconds(self):
        """Batch processor should run every 60 seconds."""
        scheduler = NotificationScheduler()
        scheduler.start()

        jobs = scheduler.scheduler.get_jobs()
        batch_job = None
        for job in jobs:
            if job.id == "notification_batch_processor":
                batch_job = job
                break

        assert batch_job is not None
        # Check interval is 60 seconds
        trigger = batch_job.trigger
        assert trigger.interval.total_seconds() == 60
        scheduler.stop()

    @patch('app.services.queue_processor.get_processor')
    def test_batch_processor_job_calls_process_batch(self, mock_get_processor):
        """Batch processor job should call NotificationProcessor.process_batch()."""
        mock_processor = Mock()
        mock_processor.process_batch.return_value = {"sent": 5, "failed": 0, "deferred": 1}
        mock_get_processor.return_value = mock_processor

        scheduler = NotificationScheduler()
        scheduler.start()

        # Manually trigger the job
        scheduler._run_batch_processor()

        # Verify processor was called
        mock_get_processor.assert_called_once()
        mock_processor.process_batch.assert_called_once_with(batch_size=10)
        scheduler.stop()

    @patch('app.services.queue_processor.get_processor')
    def test_batch_processor_handles_exceptions(self, mock_get_processor):
        """Batch processor should handle exceptions gracefully."""
        mock_processor = Mock()
        mock_processor.process_batch.side_effect = Exception("Database error")
        mock_get_processor.return_value = mock_processor

        scheduler = NotificationScheduler()
        scheduler.start()

        # Should not raise exception
        try:
            scheduler._run_batch_processor()
        except Exception as e:
            pytest.fail(f"Scheduler should handle exceptions gracefully, but raised: {e}")

        scheduler.stop()


class TestSchedulerConfiguration:
    """Test scheduler configuration and batch size."""

    def test_scheduler_accepts_custom_batch_size(self):
        """Scheduler should accept custom batch size."""
        scheduler = NotificationScheduler(batch_size=20)
        assert scheduler.batch_size == 20

    def test_scheduler_default_batch_size_is_10(self):
        """Scheduler should default to batch size of 10."""
        scheduler = NotificationScheduler()
        assert scheduler.batch_size == 10

    def test_scheduler_accepts_custom_interval(self):
        """Scheduler should accept custom interval in seconds."""
        scheduler = NotificationScheduler(interval_seconds=120)
        scheduler.start()

        jobs = scheduler.scheduler.get_jobs()
        batch_job = None
        for job in jobs:
            if job.id == "notification_batch_processor":
                batch_job = job
                break

        assert batch_job is not None
        assert batch_job.trigger.interval.total_seconds() == 120
        scheduler.stop()


class TestSchedulerStatistics:
    """Test scheduler statistics and monitoring."""

    @patch('app.services.queue_processor.get_processor')
    def test_scheduler_tracks_successful_runs(self, mock_get_processor):
        """Scheduler should track successful batch runs."""
        mock_processor = Mock()
        mock_processor.process_batch.return_value = {"sent": 5, "failed": 0, "deferred": 1}
        mock_get_processor.return_value = mock_processor

        scheduler = NotificationScheduler()
        scheduler.start()

        initial_count = scheduler.get_stats()["total_runs"]

        # Manually trigger the job
        scheduler._run_batch_processor()

        assert scheduler.get_stats()["total_runs"] == initial_count + 1
        assert scheduler.get_stats()["successful_runs"] == initial_count + 1
        scheduler.stop()

    @patch('app.services.queue_processor.get_processor')
    def test_scheduler_tracks_failed_runs(self, mock_get_processor):
        """Scheduler should track failed batch runs."""
        mock_processor = Mock()
        mock_processor.process_batch.side_effect = Exception("Database error")
        mock_get_processor.return_value = mock_processor

        scheduler = NotificationScheduler()
        scheduler.start()

        initial_failed = scheduler.get_stats()["failed_runs"]

        # Manually trigger the job
        scheduler._run_batch_processor()

        assert scheduler.get_stats()["failed_runs"] == initial_failed + 1
        scheduler.stop()

    def test_get_stats_returns_dict(self):
        """get_stats() should return a dictionary with statistics."""
        scheduler = NotificationScheduler()
        stats = scheduler.get_stats()

        assert isinstance(stats, dict)
        assert "total_runs" in stats
        assert "successful_runs" in stats
        assert "failed_runs" in stats
        assert "last_run_at" in stats
        assert "next_run_at" in stats
