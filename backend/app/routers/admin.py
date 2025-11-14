"""
Admin router for multi-provider management.

Provides endpoints for admins and delegates to:
- List all providers
- View aggregate compliance metrics
- Access individual provider details

All endpoints require admin or delegate role.

Author: Claude Code
Module: admin
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, case

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.user import User, UserRole
from app.models.license import License, LicenseStatus
from app.models.cme_activity import CMEActivity
from app.schemas.admin import (
    ProviderListResponse,
    ProviderSummary,
    ComplianceOverviewResponse,
    ProviderComplianceStatus,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/admin", tags=["admin"])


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


def require_admin_or_delegate(current_user: User = Depends(get_current_user)) -> User:
    """
    Dependency to require admin or delegate role.

    Args:
        current_user: Current authenticated user

    Returns:
        User if admin or delegate

    Raises:
        HTTPException: 403 if user is not admin or delegate
    """
    if current_user.role not in [UserRole.ADMIN, UserRole.DELEGATE]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin or delegate access required"
        )
    return current_user


@router.get("/providers", response_model=ProviderListResponse)
def list_providers(
    skip: int = 0,
    limit: int = 100,
    role_filter: Optional[str] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_delegate),
):
    """
    List all providers with summary statistics.

    Returns list of providers with:
    - Basic user info (name, email, NPI)
    - License count
    - Active license count
    - Compliance status (compliant/at-risk/non-compliant)

    Query Parameters:
        skip: Offset for pagination (default: 0)
        limit: Max results to return (default: 100, max: 1000)
        role_filter: Filter by role (provider/admin/delegate)
        active_only: Only return active users (default: true)
    """
    # Build query
    query = db.query(User)

    if active_only:
        query = query.filter(User.is_active == True)

    if role_filter:
        try:
            role = UserRole(role_filter.lower())
            query = query.filter(User.role == role)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role filter: {role_filter}"
            )

    # Get total count
    total = query.count()

    # Apply pagination
    limit = min(limit, 1000)  # Max 1000 results
    users = query.offset(skip).limit(limit).all()

    # Build provider summaries
    providers = []
    for user in users:
        # Count licenses
        total_licenses = db.query(License).filter(License.user_id == user.id).count()
        active_licenses = db.query(License).filter(
            License.user_id == user.id,
            License.status == LicenseStatus.ACTIVE
        ).count()

        # Determine compliance status (simplified for list view)
        compliance_status = "compliant"
        if active_licenses == 0:
            compliance_status = "non-compliant"
        elif active_licenses < total_licenses:
            compliance_status = "at-risk"

        providers.append(ProviderSummary(
            id=str(user.id),
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            npi=user.npi_decrypted,
            role=user.role.value,
            is_active=user.is_active,
            total_licenses=total_licenses,
            active_licenses=active_licenses,
            compliance_status=compliance_status,
            last_login=user.last_login.isoformat() if user.last_login else None,
        ))

    return ProviderListResponse(
        total=total,
        skip=skip,
        limit=limit,
        providers=providers,
    )


@router.get("/compliance/overview", response_model=ComplianceOverviewResponse)
def get_compliance_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_delegate),
):
    """
    Get aggregate compliance overview for all providers.

    Returns:
    - Total provider count
    - Compliant/at-risk/non-compliant counts
    - Per-provider compliance status
    - System-wide metrics
    """
    # Get all active providers
    providers = db.query(User).filter(
        User.is_active == True,
        User.role == UserRole.PROVIDER
    ).all()

    total_providers = len(providers)
    compliant_count = 0
    at_risk_count = 0
    non_compliant_count = 0

    provider_statuses = []

    for provider in providers:
        # Get license counts
        total_licenses = db.query(License).filter(License.user_id == provider.id).count()
        active_licenses = db.query(License).filter(
            License.user_id == provider.id,
            License.status == LicenseStatus.ACTIVE
        ).count()
        expired_licenses = db.query(License).filter(
            License.user_id == provider.id,
            License.status == LicenseStatus.EXPIRED
        ).count()

        # Get CME count
        total_cme_activities = db.query(CMEActivity).filter(
            CMEActivity.user_id == provider.id
        ).count()

        # Determine compliance status
        if total_licenses == 0:
            status = "non-compliant"
            status_color = "red"
            non_compliant_count += 1
        elif expired_licenses > 0:
            status = "non-compliant"
            status_color = "red"
            non_compliant_count += 1
        elif active_licenses < total_licenses:
            status = "at-risk"
            status_color = "yellow"
            at_risk_count += 1
        else:
            status = "compliant"
            status_color = "green"
            compliant_count += 1

        provider_statuses.append(ProviderComplianceStatus(
            provider_id=str(provider.id),
            provider_name=f"{provider.first_name} {provider.last_name}",
            provider_email=provider.email,
            npi=provider.npi_decrypted,
            total_licenses=total_licenses,
            active_licenses=active_licenses,
            expired_licenses=expired_licenses,
            total_cme_activities=total_cme_activities,
            compliance_status=status,
            compliance_color=status_color,
        ))

    return ComplianceOverviewResponse(
        total_providers=total_providers,
        compliant_count=compliant_count,
        at_risk_count=at_risk_count,
        non_compliant_count=non_compliant_count,
        providers=provider_statuses,
    )


@router.get("/providers/{provider_id}/compliance")
def get_provider_compliance(
    provider_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_delegate),
):
    """
    Get detailed compliance status for a specific provider.

    This endpoint allows admins/delegates to view any provider's
    detailed compliance data (same format as /api/compliance/status
    but for any user).
    """
    from uuid import UUID
    from app.routers.compliance import calculate_compliance_status

    # Verify provider exists
    try:
        provider_uuid = UUID(provider_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid provider ID format"
        )

    provider = db.query(User).filter(User.id == provider_uuid).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Provider {provider_id} not found"
        )

    # Use the same compliance calculation as the regular endpoint
    # but with the target provider instead of current user
    return calculate_compliance_status(provider, db)


# ===== Email Template Preview Endpoints =====

@router.get("/email-templates/list")
async def list_email_templates(
    current_user: User = Depends(require_admin_or_delegate)
):
    """
    List all available email templates

    Returns:
        List of template IDs
    """
    templates = [
        # License expiration
        "license_expiration/90_days",
        "license_expiration/60_days",
        "license_expiration/30_days",
        "license_expiration/14_days",
        "license_expiration/7_days",
        # CME deadline
        "cme_deadline/90_days",
        "cme_deadline/60_days",
        "cme_deadline/30_days",
        "cme_deadline/overdue",
        # Compliance
        "compliance/status_at_risk",
        "compliance/status_non_compliant",
        "compliance/status_restored",
    ]

    return {"templates": templates, "count": len(templates)}


@router.get("/email-templates/preview/{template_id:path}", response_class=HTMLResponse)
async def preview_email_template(
    template_id: str,
    current_user: User = Depends(require_admin_or_delegate)
):
    """
    Preview an email template with sample data

    Args:
        template_id: Template identifier (e.g., "license_expiration/30_days")

    Returns:
        HTML preview of the template
    """
    from app.services.template_service import get_template_service
    from fastapi.responses import HTMLResponse
    from jinja2 import TemplateNotFound

    try:
        template_service = get_template_service()
        html_preview, text_preview = await template_service.preview_template(template_id)

        # Return HTML preview with navigation
        nav_html = f"""
        <div style="position: fixed; top: 0; left: 0; right: 0; background: #1e40af; color: white; padding: 16px; z-index: 1000; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
            <h2 style="margin: 0 0 12px 0; font-family: sans-serif;">Email Template Preview: {template_id}</h2>
            <div style="display: flex; gap: 12px;">
                <a href="/api/admin/email-templates/list" style="color: white; text-decoration: underline;">View All Templates</a>
                <span style="color: rgba(255,255,255,0.6);">|</span>
                <a href="/docs" style="color: white; text-decoration: underline;">API Docs</a>
            </div>
        </div>
        <div style="margin-top: 120px;">
            {html_preview}
        </div>
        """

        return HTMLResponse(content=nav_html)

    except TemplateNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Template '{template_id}' not found"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error rendering template: {str(e)}"
        )


# ===== Dashboard Data Endpoints =====

@router.get("/dashboard/providers")
def get_dashboard_providers(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_delegate),
):
    """
    Get provider metrics for admin dashboard.

    Returns list of all providers with aggregated metrics:
    - Basic info (name, email, specialty)
    - Compliance score (0-100)
    - License counts by status
    - Total CME credits
    - States licensed in
    - Last login

    @session 20251112-DASHBOARD-REAL-DATA
    @governance CSV-tracked
    """
    from datetime import datetime, timedelta

    providers = db.query(User).filter(
        User.is_active == True,
        User.role == UserRole.PROVIDER
    ).all()

    result = []
    for provider in providers:
        # Count licenses
        total_licenses = db.query(License).filter(License.user_id == provider.id).count()
        active_licenses = db.query(License).filter(
            License.user_id == provider.id,
            License.status == LicenseStatus.ACTIVE
        ).count()
        expired_licenses = db.query(License).filter(
            License.user_id == provider.id,
            License.status == LicenseStatus.EXPIRED
        ).count()

        # Get states licensed
        states_licensed = list(set(
            db.query(License.state).filter(License.user_id == provider.id).all()
        ))
        states_licensed = [s[0] for s in states_licensed if s[0]]

        # Count CME credits
        total_cme = db.query(func.sum(CMEActivity.credits)).filter(
            CMEActivity.user_id == provider.id
        ).scalar() or 0

        # Calculate compliance score (0-100)
        if total_licenses == 0:
            compliance_score = 0
        else:
            license_score = (active_licenses / total_licenses) * 60
            cme_score = min(total_cme / 50 * 40, 40)  # Max 40 points for CME
            compliance_score = int(license_score + cme_score)

        result.append({
            "id": str(provider.id),
            "name": f"{provider.first_name} {provider.last_name}",
            "email": provider.email,
            "specialty": provider.specialty or "Unspecified",
            "complianceScore": compliance_score,
            "activeLicenses": active_licenses,
            "totalCMECredits": int(total_cme),
            "statesLicensed": states_licensed,
            "licensesByStatus": {
                "active": active_licenses,
                "expiringSoon": 0,  # Would need date check
                "expired": expired_licenses
            },
            "cmeDeficitCount": 0,  # Would need CME requirement check
            "lastLogin": provider.last_login.isoformat() if provider.last_login else None
        })

    return result


@router.get("/dashboard/licenses")
def get_dashboard_licenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_delegate),
):
    """
    Get all licenses aggregated by state for admin dashboard.

    @session 20251112-DASHBOARD-REAL-DATA
    """
    from datetime import datetime

    licenses = db.query(License).all()

    # Aggregate by state
    by_state = {}
    for license in licenses:
        state = license.state
        if state not in by_state:
            by_state[state] = {
                "state": state,
                "total": 0,
                "active": 0,
                "expiringSoon": 0,
                "expired": 0
            }

        by_state[state]["total"] += 1

        if license.status == LicenseStatus.EXPIRED:
            by_state[state]["expired"] += 1
        elif license.status == LicenseStatus.ACTIVE:
            # Check if expiring soon (within 60 days)
            if license.expiration_date:
                days_until = (license.expiration_date - datetime.now().date()).days
                if days_until <= 60:
                    by_state[state]["expiringSoon"] += 1
                else:
                    by_state[state]["active"] += 1
            else:
                by_state[state]["active"] += 1

    return list(by_state.values())


@router.get("/dashboard/cme")
def get_dashboard_cme(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_delegate),
):
    """
    Get CME compliance aggregated by state for admin dashboard.

    @session 20251112-DASHBOARD-REAL-DATA
    """
    from app.models.cme_requirement import CMERequirement

    # Get all states with requirements
    requirements = db.query(CMERequirement).all()

    result = []
    for req in requirements:
        # Get all CME activities for this state
        activities = db.query(CMEActivity).filter(
            CMEActivity.state == req.state
        ).all()

        earned = sum(a.credits for a in activities)
        required = req.required_hours
        percentage = int((earned / required * 100) if required > 0 else 0)

        result.append({
            "state": req.state,
            "required": required,
            "earned": earned,
            "percentage": min(percentage, 100)
        })

    return result


@router.get("/dashboard/documents")
def get_dashboard_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_delegate),
):
    """
    Get documents aggregated by status for admin dashboard.

    @session 20251112-DASHBOARD-REAL-DATA
    """
    from app.models.document import Document, DocumentStatus

    documents = db.query(Document).all()

    return [{
        "id": str(doc.id),
        "documentType": doc.document_type,
        "documentStatus": doc.document_status.value if doc.document_status else "unknown",
        "originalFilename": doc.original_filename,
        "uploadedAt": doc.uploaded_at.isoformat() if doc.uploaded_at else None,
        "parsedAt": doc.parsed_at.isoformat() if doc.parsed_at else None,
        "confidenceScore": doc.confidence_score
    } for doc in documents]
