"""
CME Activity management API endpoints.

Endpoints:
- POST /api/cme-activities - Create new CME activity
- GET /api/cme-activities - List user's CME activities
- GET /api/cme-activities/{id} - Get CME activity by ID
- PUT /api/cme-activities/{id} - Update CME activity
- DELETE /api/cme-activities/{id} - Delete CME activity

Author: Claude Code
Module: cme
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import uuid

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.user import User
from app.models.cme_activity import CMEActivity
from app.schemas.cme_activity import CMEActivityCreate, CMEActivityUpdate, CMEActivityResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/cme-activities", tags=["cme"])


# ===== Helper Functions =====

async def get_current_user(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
) -> User:
    """Get current authenticated user."""
    auth_service = AuthService(db)
    return auth_service.get_current_user(user_id)


# ===== API Endpoints =====

@router.post("/", response_model=CMEActivityResponse, status_code=status.HTTP_201_CREATED)
async def create_cme_activity(
    activity_data: CMEActivityCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new CME activity for the authenticated user.

    All CME activity data is PHI and requires authentication.
    """
    # Create new CME activity
    cme_activity = CMEActivity(
        user_id=current_user.id,
        title=activity_data.title,
        provider=activity_data.provider,
        activity_type=activity_data.activity_type,
        category=activity_data.category,
        credits=activity_data.credits,
        completion_date=activity_data.completion_date,
        state=activity_data.state,
        certificate_url=activity_data.certificate_url,
        notes=activity_data.notes,
        cme_metadata=activity_data.metadata,
    )

    db.add(cme_activity)
    db.commit()
    db.refresh(cme_activity)

    return cme_activity


@router.get("/", response_model=List[CMEActivityResponse])
async def list_cme_activities(
    state: Optional[str] = Query(None, description="Filter by state (optional)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all CME activities for the authenticated user.

    Optionally filter by state.
    Users can only see their own CME activities.
    """
    query = db.query(CMEActivity).filter(CMEActivity.user_id == current_user.id)

    if state:
        query = query.filter(CMEActivity.state == state.upper())

    activities = query.order_by(CMEActivity.completion_date.desc()).all()

    return activities


@router.get("/{activity_id}", response_model=CMEActivityResponse)
async def get_cme_activity(
    activity_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific CME activity by ID.

    Users can only access their own CME activities.
    """
    try:
        activity_uuid = uuid.UUID(activity_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid activity ID format. Must be a valid UUID."
        )

    activity = db.query(CMEActivity).filter(
        CMEActivity.id == activity_uuid,
        CMEActivity.user_id == current_user.id
    ).first()

    if not activity:
        # Check if activity exists but belongs to another user
        exists = db.query(CMEActivity).filter(CMEActivity.id == activity_uuid).first()
        if exists:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this CME activity."
            )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"CME activity with ID {activity_id} not found."
        )

    return activity


@router.put("/{activity_id}", response_model=CMEActivityResponse)
async def update_cme_activity(
    activity_id: str,
    activity_data: CMEActivityUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update a CME activity.

    Users can only update their own CME activities.
    """
    try:
        activity_uuid = uuid.UUID(activity_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid activity ID format. Must be a valid UUID."
        )

    activity = db.query(CMEActivity).filter(
        CMEActivity.id == activity_uuid,
        CMEActivity.user_id == current_user.id
    ).first()

    if not activity:
        # Check if activity exists but belongs to another user
        exists = db.query(CMEActivity).filter(CMEActivity.id == activity_uuid).first()
        if exists:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this CME activity."
            )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"CME activity with ID {activity_id} not found."
        )

    # Update fields
    activity.title = activity_data.title
    activity.provider = activity_data.provider
    activity.activity_type = activity_data.activity_type
    activity.category = activity_data.category
    activity.credits = activity_data.credits
    activity.completion_date = activity_data.completion_date
    activity.state = activity_data.state
    activity.certificate_url = activity_data.certificate_url
    activity.notes = activity_data.notes
    activity.cme_metadata = activity_data.metadata

    db.commit()
    db.refresh(activity)

    return activity


@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cme_activity(
    activity_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a CME activity.

    Users can only delete their own CME activities.
    Deletion is permanent (no soft delete).
    """
    try:
        activity_uuid = uuid.UUID(activity_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid activity ID format. Must be a valid UUID."
        )

    activity = db.query(CMEActivity).filter(
        CMEActivity.id == activity_uuid,
        CMEActivity.user_id == current_user.id
    ).first()

    if not activity:
        # Check if activity exists but belongs to another user
        exists = db.query(CMEActivity).filter(CMEActivity.id == activity_uuid).first()
        if exists:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this CME activity."
            )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"CME activity with ID {activity_id} not found."
        )

    db.delete(activity)
    db.commit()

    return None
