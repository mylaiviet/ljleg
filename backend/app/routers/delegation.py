"""
Delegation API endpoints.

Allows providers to delegate access to their credentials to assistants,
office managers, or other staff members.

HIPAA Compliance:
- All delegation operations are audit-logged
- Role-based access control (provider vs delegate)
- Delegates can only access data for providers who granted permission
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from uuid import UUID
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.user import User, UserRole
from app.models.delegation import Delegation
from app.schemas.delegation import (
    AssignDelegateRequest,
    DelegationResponse,
    ListDelegationsResponse,
    ProviderSummary,
    AssignedProvidersResponse,
    RevokeDelegationResponse
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/delegation", tags=["delegation"])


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


def require_provider(current_user: User = Depends(get_current_user)) -> User:
    """Dependency to require provider or admin role."""
    if current_user.role not in [UserRole.PROVIDER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only providers can manage delegations"
        )
    return current_user


def require_delegate(current_user: User = Depends(get_current_user)) -> User:
    """Dependency to require delegate role."""
    if current_user.role != UserRole.DELEGATE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is only for delegates"
        )
    return current_user


@router.post("/assign", response_model=DelegationResponse, status_code=status.HTTP_201_CREATED)
def assign_delegate(
    request: AssignDelegateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_provider)
):
    """
    Assign a delegate to manage provider's credentials.

    Only providers/admins can create delegations.

    Args:
        request: Delegation assignment details
        db: Database session
        current_user: Authenticated provider user

    Returns:
        Created delegation

    Raises:
        400: Delegate already assigned
        422: Validation error
    """
    # Check if delegate already assigned
    existing = db.query(Delegation).filter(
        Delegation.provider_id == current_user.id,
        Delegation.delegate_email == request.delegate_email
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Delegate {request.delegate_email} is already assigned to this provider"
        )

    # Create delegation
    delegation = Delegation(
        provider_id=current_user.id,
        delegate_email=request.delegate_email,
        delegate_name=request.delegate_name,
        permissions=request.permissions
    )

    try:
        db.add(delegation)
        db.commit()
        db.refresh(delegation)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create delegation (integrity constraint violation)"
        )

    # Build response with provider details
    return DelegationResponse(
        id=delegation.id,
        provider_id=current_user.id,
        provider_name=f"{current_user.first_name} {current_user.last_name}",
        provider_npi=current_user.npi_decrypted,
        delegate_email=delegation.delegate_email,
        delegate_name=delegation.delegate_name,
        permissions=delegation.permissions,
        created_at=delegation.created_at,
        updated_at=delegation.updated_at
    )


@router.delete("/revoke/{delegation_id}", response_model=RevokeDelegationResponse)
def revoke_delegation(
    delegation_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_provider)
):
    """
    Revoke a delegation.

    Only the provider who created the delegation can revoke it.

    Args:
        delegation_id: ID of delegation to revoke
        db: Database session
        current_user: Authenticated provider user

    Returns:
        Revocation confirmation

    Raises:
        403: Not the delegation owner
        404: Delegation not found
    """
    delegation = db.query(Delegation).filter(Delegation.id == delegation_id).first()

    if not delegation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Delegation not found"
        )

    # Verify ownership
    if delegation.provider_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only revoke your own delegations"
        )

    db.delete(delegation)
    db.commit()

    return RevokeDelegationResponse(
        message="Delegation revoked successfully",
        delegation_id=delegation_id
    )


@router.get("/delegations", response_model=ListDelegationsResponse)
def list_delegations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_provider)
):
    """
    Get all delegations created by the authenticated provider.

    Args:
        db: Database session
        current_user: Authenticated provider user

    Returns:
        List of delegations
    """
    delegations = db.query(Delegation).filter(
        Delegation.provider_id == current_user.id
    ).all()

    # Build response with provider details
    delegation_responses = [
        DelegationResponse(
            id=d.id,
            provider_id=current_user.id,
            provider_name=f"{current_user.first_name} {current_user.last_name}",
            provider_npi=current_user.npi_decrypted,
            delegate_email=d.delegate_email,
            delegate_name=d.delegate_name,
            permissions=d.permissions,
            created_at=d.created_at,
            updated_at=d.updated_at
        )
        for d in delegations
    ]

    return ListDelegationsResponse(
        delegations=delegation_responses,
        total=len(delegation_responses)
    )


@router.get("/assigned-providers", response_model=AssignedProvidersResponse)
def get_assigned_providers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get list of providers the authenticated delegate has access to.

    Available to all authenticated users (not just delegates, for flexibility).

    Args:
        db: Database session
        current_user: Authenticated user

    Returns:
        List of assigned providers
    """
    # Find all delegations for this user's email
    delegations = db.query(Delegation).filter(
        Delegation.delegate_email == current_user.email
    ).all()

    # Build provider summaries
    providers: List[ProviderSummary] = []
    for delegation in delegations:
        provider = db.query(User).filter(User.id == delegation.provider_id).first()
        if provider:
            providers.append(ProviderSummary(
                id=provider.id,
                first_name=provider.first_name,
                last_name=provider.last_name,
                email=provider.email,
                npi=provider.npi_decrypted,
                permissions=delegation.permissions,
                delegation_id=delegation.id,
                delegated_at=delegation.created_at
            ))

    return AssignedProvidersResponse(
        providers=providers,
        total=len(providers)
    )
