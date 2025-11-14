"""
License management API endpoints.

Endpoints:
- POST /api/licenses - Create new license
- GET /api/licenses - List user's licenses
- GET /api/licenses/{id} - Get license by ID
- PUT /api/licenses/{id} - Update license
- DELETE /api/licenses/{id} - Delete license

Author: Claude Code
Module: licenses
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List, Optional
from uuid import UUID
import uuid

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.user import User
from app.models.license import License, LicenseStatus
from app.schemas.license import LicenseCreate, LicenseUpdate, LicenseResponse
from app.services.auth_service import AuthService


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


def _validate_license_id(license_id: str) -> UUID:
    """
    Validate and convert license ID string to UUID.

    Args:
        license_id: License ID string

    Returns:
        UUID object

    Raises:
        HTTPException: If license ID format is invalid
    """
    try:
        return uuid.UUID(license_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid license ID format. Must be a valid UUID."
        )


def _get_license_by_id(
    db: Session,
    license_id: UUID,
    user_id: UUID
) -> License:
    """
    Get license by ID and verify ownership.

    Args:
        db: Database session
        license_id: License UUID
        user_id: User UUID

    Returns:
        License object

    Raises:
        HTTPException: If license not found or user doesn't own it
    """
    license = db.query(License).filter(
        License.id == license_id,
        License.user_id == user_id
    ).first()

    if not license:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"License with ID {license_id} not found or you don't have access to it."
        )

    return license


def _check_duplicate_license(
    db: Session,
    user_id: UUID,
    state: str,
    exclude_license_id: Optional[UUID] = None
) -> None:
    """
    Check if user already has a license for the specified state.

    Args:
        db: Database session
        user_id: User UUID
        state: State code
        exclude_license_id: License ID to exclude from check (for updates)

    Raises:
        HTTPException: If duplicate license exists
    """
    query = db.query(License).filter(
        License.user_id == user_id,
        License.state == state
    )

    if exclude_license_id:
        query = query.filter(License.id != exclude_license_id)

    existing_license = query.first()

    if existing_license:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You already have a license for state {state}. Only one license per state is allowed."
        )


def _update_license_fields(
    license: License,
    license_data: LicenseUpdate
) -> None:
    """
    Update license object with new data.

    Args:
        license: License object to update
        license_data: New license data
    """
    license.state = license_data.state
    license.license_number = license_data.license_number
    license.license_type = license_data.license_type
    license.issue_date = license_data.issue_date
    license.expiration_date = license_data.expiration_date
    license.status = LicenseStatus(license_data.status)
    license.renewal_cycle_months = license_data.renewal_cycle_months
    license.license_metadata = license_data.metadata


# ===== API Router =====

router = APIRouter(prefix="/api/licenses", tags=["licenses"])


@router.post("/", response_model=LicenseResponse, status_code=status.HTTP_201_CREATED)
async def create_license(
    license_data: LicenseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> LicenseResponse:
    """
    Create a new medical license for the current user.

    Each user can only have one license per state. The license includes information
    about the medical license type, issue/expiration dates, and state-specific metadata.

    Args:
        license_data: License information including state, license number, type, etc.
        db: Database session
        current_user: Authenticated user

    Returns:
        Created license object with all fields including UUID and timestamps

    Raises:
        HTTPException 400: If user already has a license for this state
        HTTPException 422: If validation fails (invalid state code, dates, etc.)

    HIPAA Note: All license data is PHI and access is audited.
    """
    # Check for duplicate license
    _check_duplicate_license(db, current_user.id, license_data.state)

    # Create new license
    new_license = License(
        user_id=current_user.id,
        state=license_data.state,
        license_number=license_data.license_number,
        license_type=license_data.license_type,
        issue_date=license_data.issue_date,
        expiration_date=license_data.expiration_date,
        status=LicenseStatus(license_data.status),
        renewal_cycle_months=license_data.renewal_cycle_months,
        license_metadata=license_data.metadata
    )

    try:
        db.add(new_license)
        db.commit()
        db.refresh(new_license)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create license due to database constraint violation."
        )

    return LicenseResponse.model_validate(new_license)


@router.get("/", response_model=List[LicenseResponse])
async def list_licenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> List[LicenseResponse]:
    """
    List all medical licenses for the current user.

    Returns all licenses owned by the authenticated user, ordered by state.
    Users can only see their own licenses (user isolation enforced).

    Args:
        db: Database session
        current_user: Authenticated user

    Returns:
        List of user's licenses (empty list if user has no licenses)

    HIPAA Note: All license data is PHI and access is audited.
    """
    licenses = db.query(License).filter(
        License.user_id == current_user.id
    ).order_by(License.state).all()

    return [LicenseResponse.model_validate(lic) for lic in licenses]


@router.get("/{license_id}", response_model=LicenseResponse)
async def get_license(
    license_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> LicenseResponse:
    """
    Get a specific medical license by ID.

    Retrieves detailed information about a single license. Users can only
    access their own licenses (ownership verified).

    Args:
        license_id: License UUID (string format)
        db: Database session
        current_user: Authenticated user

    Returns:
        License object with all fields

    Raises:
        HTTPException 400: If license ID format is invalid
        HTTPException 404: If license not found or user doesn't own it

    HIPAA Note: All license data is PHI and access is audited.
    """
    license_uuid = _validate_license_id(license_id)
    license = _get_license_by_id(db, license_uuid, current_user.id)
    return LicenseResponse.model_validate(license)


@router.put("/{license_id}", response_model=LicenseResponse)
async def update_license(
    license_id: str,
    license_data: LicenseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> LicenseResponse:
    """
    Update an existing medical license.

    Updates all fields of a license. Users can only update their own licenses.
    Note: Changing the state is allowed, but the new state must not conflict
    with an existing license.

    Args:
        license_id: License UUID (string format)
        license_data: Updated license information
        db: Database session
        current_user: Authenticated user

    Returns:
        Updated license object

    Raises:
        HTTPException 400: If validation fails or update creates a duplicate
        HTTPException 404: If license not found or user doesn't own it

    HIPAA Note: All license data is PHI. Updates are audited.
    """
    license_uuid = _validate_license_id(license_id)
    license = _get_license_by_id(db, license_uuid, current_user.id)

    # Check for duplicate if state is being changed
    if license.state != license_data.state:
        _check_duplicate_license(db, current_user.id, license_data.state, exclude_license_id=license_uuid)

    # Update all fields
    _update_license_fields(license, license_data)

    try:
        db.commit()
        db.refresh(license)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update license due to database constraint violation."
        )

    return LicenseResponse.model_validate(license)


@router.delete("/{license_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_license(
    license_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> None:
    """
    Delete a medical license.

    Permanently removes a license from the system. This action cannot be undone.
    Users can only delete their own licenses.

    Args:
        license_id: License UUID (string format)
        db: Database session
        current_user: Authenticated user

    Returns:
        None (204 No Content on success)

    Raises:
        HTTPException 400: If license ID format is invalid
        HTTPException 404: If license not found or user doesn't own it

    HIPAA Note: License deletion is audited for compliance.
    """
    license_uuid = _validate_license_id(license_id)
    license = _get_license_by_id(db, license_uuid, current_user.id)

    db.delete(license)
    db.commit()
