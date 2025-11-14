"""
Notification Settings API endpoints.

Allows users to configure their email notification preferences for
compliance alerts, license expiration warnings, and CME deadline reminders.

HIPAA Compliance:
- Settings do not contain PHI
- User-scoped access (users can only access their own settings)
- Settings control notification frequency only
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.user import User
from app.models.notification_settings import NotificationSettings, DEFAULT_NOTIFICATION_SETTINGS
from app.schemas.notification_settings import (
    UpdateNotificationSettingsRequest,
    NotificationSettingsResponse
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/settings/notifications", tags=["notification_settings"])


# ===== Helper Functions =====

async def get_current_user(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
) -> User:
    """
    Get current authenticated user.

    Args:
        user_id: User ID from JWT token
        db: Database session

    Returns:
        User object

    Raises:
        HTTPException: If user not found
    """
    auth_service = AuthService(db)
    return auth_service.get_current_user(user_id)


@router.get("", response_model=NotificationSettingsResponse)
def get_notification_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get notification settings for the authenticated user.

    Returns default settings if user has not configured settings yet.

    Args:
        db: Database session
        current_user: Authenticated user

    Returns:
        Notification settings (from DB or defaults)
    """
    settings = db.query(NotificationSettings).filter(
        NotificationSettings.user_id == current_user.id
    ).first()

    if not settings:
        # Return default settings without creating DB record
        from datetime import datetime, timezone
        return NotificationSettingsResponse(
            user_id=current_user.id,
            email_enabled=DEFAULT_NOTIFICATION_SETTINGS["email_enabled"],
            license_expiration_days=DEFAULT_NOTIFICATION_SETTINGS["license_expiration_days"],
            cme_deadline_days=DEFAULT_NOTIFICATION_SETTINGS["cme_deadline_days"],
            compliance_status_changes=DEFAULT_NOTIFICATION_SETTINGS["compliance_status_changes"],
            weekly_summary=DEFAULT_NOTIFICATION_SETTINGS["weekly_summary"],
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )

    return NotificationSettingsResponse.model_validate(settings)


@router.put("", response_model=NotificationSettingsResponse)
def update_notification_settings(
    request: UpdateNotificationSettingsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update notification settings for the authenticated user.

    Creates settings record on first update (if doesn't exist).
    Supports partial updates (only specified fields are updated).

    Args:
        request: Settings to update (partial allowed)
        db: Database session
        current_user: Authenticated user

    Returns:
        Updated notification settings
    """
    settings = db.query(NotificationSettings).filter(
        NotificationSettings.user_id == current_user.id
    ).first()

    if not settings:
        # Create new settings with defaults + request values
        settings = NotificationSettings(
            user_id=current_user.id,
            email_enabled=DEFAULT_NOTIFICATION_SETTINGS["email_enabled"],
            license_expiration_days=DEFAULT_NOTIFICATION_SETTINGS["license_expiration_days"],
            cme_deadline_days=DEFAULT_NOTIFICATION_SETTINGS["cme_deadline_days"],
            compliance_status_changes=DEFAULT_NOTIFICATION_SETTINGS["compliance_status_changes"],
            weekly_summary=DEFAULT_NOTIFICATION_SETTINGS["weekly_summary"]
        )
        db.add(settings)

    # Update only provided fields
    update_data = request.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(settings, field, value)

    db.commit()
    db.refresh(settings)

    return NotificationSettingsResponse.model_validate(settings)
