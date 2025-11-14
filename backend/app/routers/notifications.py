"""
Admin Notification API Endpoints

Initiative: NOTIF-001
Task: Phase 3 - Admin API Integration (GREEN Phase)
Purpose: Admin endpoints for notification queue management and history

Endpoints:
- GET /api/notifications/queue - List queued notifications with filtering
- GET /api/notifications/history - List notification history with pagination
- POST /api/notifications/retry/{id} - Manual retry of failed notification

Author: Claude Code (Backend)
Session: 20251112-225441
TDD Phase: GREEN (implementation)
"""

import logging
from typing import List, Optional
from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models import NotificationQueue, NotificationStatus
from app.models.user import User, UserRole
from app.services.queue_processor import get_processor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/notifications", tags=["notifications-admin"])


async def get_current_admin_user(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
) -> User:
    """
    Get current authenticated admin user.

    Raises 403 if user is not an admin.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return user


@router.get("/queue", status_code=status.HTTP_200_OK)
async def get_notification_queue(
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get notification queue (admin only).

    Returns queued and deferred notifications with optional filtering.

    Query Parameters:
    - status: Filter by status (queued, processing, deferred, failed)
    - limit: Max results (1-100, default 50)
    - offset: Pagination offset (default 0)

    Returns:
    - notifications: List of notification objects
    - total: Total count matching filters
    """
    try:
        # Build query
        query = db.query(NotificationQueue)

        # Apply status filter
        if status_filter:
            try:
                status_enum = NotificationStatus(status_filter.lower())
                query = query.filter(NotificationQueue.status == status_enum)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid status: {status_filter}"
                )
        else:
            # Default: show active queue items (queued, processing, deferred)
            query = query.filter(
                NotificationQueue.status.in_([
                    NotificationStatus.QUEUED,
                    NotificationStatus.PROCESSING,
                    NotificationStatus.DEFERRED
                ])
            )

        # Get total count
        total = query.count()

        # Apply sorting (oldest first - FIFO)
        query = query.order_by(NotificationQueue.scheduled_at.asc())

        # Apply pagination
        notifications = query.offset(offset).limit(limit).all()

        # Convert to dict
        results = [notif.to_dict() for notif in notifications]

        return {
            "notifications": results,
            "total": total,
            "limit": limit,
            "offset": offset
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching notification queue: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching queue: {str(e)}"
        )


@router.get("/history", status_code=status.HTTP_200_OK)
async def get_notification_history(
    status_filter: Optional[str] = Query(None, alias="status"),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get notification history (admin only).

    Returns sent, bounced, complained, and failed notifications.

    Query Parameters:
    - status: Filter by status (sent, bounced, complained, failed, cancelled)
    - start_date: Filter by sent_at >= start_date (ISO format)
    - end_date: Filter by sent_at <= end_date (ISO format)
    - limit: Max results (1-100, default 50)
    - offset: Pagination offset (default 0)

    Returns:
    - notifications: List of notification objects
    - total: Total count matching filters
    """
    try:
        # Build query
        query = db.query(NotificationQueue)

        # Apply status filter
        if status_filter:
            try:
                status_enum = NotificationStatus(status_filter.lower())
                query = query.filter(NotificationQueue.status == status_enum)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid status: {status_filter}"
                )
        else:
            # Default: show terminal states
            query = query.filter(
                NotificationQueue.status.in_([
                    NotificationStatus.SENT,
                    NotificationStatus.BOUNCED,
                    NotificationStatus.COMPLAINED,
                    NotificationStatus.FAILED,
                    NotificationStatus.CANCELLED
                ])
            )

        # Apply date range filters
        if start_date:
            query = query.filter(NotificationQueue.sent_at >= start_date)
        if end_date:
            query = query.filter(NotificationQueue.sent_at <= end_date)

        # Get total count
        total = query.count()

        # Apply sorting (most recent first)
        query = query.order_by(desc(NotificationQueue.sent_at))

        # Apply pagination
        notifications = query.offset(offset).limit(limit).all()

        # Convert to dict
        results = [notif.to_dict() for notif in notifications]

        return {
            "notifications": results,
            "total": total,
            "limit": limit,
            "offset": offset,
            "filters": {
                "status": status_filter,
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching notification history: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching history: {str(e)}"
        )


@router.post("/retry/{notification_id}", status_code=status.HTTP_200_OK)
async def retry_notification(
    notification_id: UUID,
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Manually retry a failed or deferred notification (admin only).

    Resets the notification to QUEUED status, clears error messages,
    and resets retry count. The notification will be picked up by
    the next batch processor run.

    Path Parameters:
    - notification_id: UUID of the notification to retry

    Returns:
    - status: success
    - notification_id: ID of retried notification
    - message: Confirmation message
    """
    try:
        # Get notification
        notification = db.query(NotificationQueue).filter(
            NotificationQueue.id == notification_id
        ).first()

        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Notification {notification_id} not found"
            )

        # Check if notification can be retried
        if notification.status not in (NotificationStatus.FAILED, NotificationStatus.DEFERRED):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot retry notification in status {notification.status.value}. "
                       f"Only FAILED or DEFERRED notifications can be retried."
            )

        # Use processor's retry method
        processor = get_processor()
        success = processor.retry_failed_notification(
            notification_id=str(notification_id),
            db=db
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retry notification"
            )

        logger.info(
            f"Admin {current_user.id} manually retried notification {notification_id}",
            extra={
                "admin_id": str(current_user.id),
                "notification_id": str(notification_id),
                "action": "manual_retry"
            }
        )

        return {
            "status": "success",
            "notification_id": str(notification_id),
            "message": f"Notification {notification_id} reset to QUEUED. Retry count reset to 0."
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrying notification {notification_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrying notification: {str(e)}"
        )


@router.get("/stats", status_code=status.HTTP_200_OK)
async def get_notification_stats(
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get notification queue statistics (admin only).

    Returns counts by status and queue health metrics.

    Returns:
    - stats: Dictionary of counts by status
    - oldest_queued_at: Timestamp of oldest queued notification
    - oldest_queued_age_seconds: Age of oldest queued notification
    """
    try:
        processor = get_processor()
        stats = processor.get_queue_stats(db=db)

        return {
            "stats": stats,
            "timestamp": datetime.utcnow().isoformat()
        }

    except Exception as e:
        logger.error(f"Error fetching notification stats: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching stats: {str(e)}"
        )
