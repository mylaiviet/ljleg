"""
Compliance API endpoints.

Provides endpoints for:
- Compliance status calculation
- CME gap analysis
- Compliance reports
- Activity export

Author: Claude Code
Module: compliance
Status: Restored after file corruption (2025-11-05)
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Dict
from datetime import date, timedelta
import json
import io
import os
from functools import lru_cache

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.user import User
from app.models.license import License, LicenseStatus
from app.models.cme_activity import CMEActivity
from app.schemas.compliance import (
    ComplianceStatusResponse,
    GapAnalysisResponse,
    ComplianceSummaryReport,
    ComplianceReport,
)
from app.services.auth_service import AuthService
from app.services.compliance_checker import ComplianceChecker
from app.services.state_requirements_provider import StateRequirementsProvider


router = APIRouter(prefix="/api/compliance", tags=["compliance"])

# Cache for state requirements with 5-minute TTL
_state_requirements_cache = None
_cache_timestamp = None
CACHE_TTL_SECONDS = 300  # 5 minutes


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


def load_state_requirements() -> Dict:
    """
    Load state CME requirements from JSON file with caching.

    Caches results for 5 minutes to avoid repeated file I/O.

    Returns:
        Dictionary of state requirements

    Raises:
        HTTPException: If file not found or invalid
    """
    global _state_requirements_cache, _cache_timestamp
    import time

    current_time = time.time()

    # Return cached value if still valid
    if (_state_requirements_cache is not None and
        _cache_timestamp is not None and
        current_time - _cache_timestamp < CACHE_TTL_SECONDS):
        return _state_requirements_cache

    try:
        # Get path to requirements file
        current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        requirements_path = os.path.join(
            current_dir.replace('backend', '').replace('\\backend', ''),
            'data', 'state_requirements', 'cme_requirements.json'
        )

        with open(requirements_path, 'r') as f:
            _state_requirements_cache = json.load(f)
            _cache_timestamp = current_time
            return _state_requirements_cache
    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="State requirements file not found"
        )
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail="Error parsing state requirements file"
        )


def calculate_compliance_status(user: User, db: Session) -> Dict:
    """
    Calculate compliance status for a user.

    Optimized to avoid N+1 queries by fetching all activities at once.

    Args:
        user: User object
        db: Database session

    Returns:
        Compliance status dictionary
    """
    # Load state requirements
    state_reqs = load_state_requirements()

    # Get user's licenses
    licenses = db.query(License).filter(License.user_id == user.id).all()

    if not licenses:
        return {
            "user_id": str(user.id),
            "total_licenses": 0,
            "compliant_count": 0,
            "at_risk_count": 0,
            "non_compliant_count": 0,
            "overall_status": "no-licenses",
            "overall_color": "gray",
            "states": []
        }

    # OPTIMIZATION: Fetch all CME activities in one query instead of per-license
    all_activities = db.query(CMEActivity).filter(
        CMEActivity.user_id == user.id
    ).all()

    # Group activities by state for fast lookup
    activities_by_state = {}
    for activity in all_activities:
        state = activity.state
        if state not in activities_by_state:
            activities_by_state[state] = []
        activities_by_state[state].append(activity)

    states = []
    compliant_count = 0
    at_risk_count = 0
    non_compliant_count = 0

    for license in licenses:
        # Get state requirements (use defaults if not found)
        state_req = state_reqs.get(license.state, {
            "state": license.state,
            "state_name": license.state,
            "total_cme_hours_required": 50,
            "renewal_cycle_years": 2,
            "categories": {}
        })

        # Get CME activities for this state from pre-fetched data
        cme_activities = activities_by_state.get(license.state, [])
        total_cme_earned = sum(activity.credits for activity in cme_activities)

        # Calculate days until expiration
        days_until_expiration = (license.expiration_date - date.today()).days

        # Calculate CME percentage
        total_cme_required = state_req.get("total_cme_hours_required", 50)
        cme_percentage = (total_cme_earned / total_cme_required * 100) if total_cme_required > 0 else 0

        # Determine compliance status
        if days_until_expiration < 0:
            compliance_status = "expired"
            compliance_color = "red"
            non_compliant_count += 1
        elif days_until_expiration < 90 and cme_percentage < 100:
            compliance_status = "non-compliant"
            compliance_color = "red"
            non_compliant_count += 1
        elif days_until_expiration < 90 or cme_percentage < 100:
            compliance_status = "at-risk"
            compliance_color = "yellow"
            at_risk_count += 1
        else:
            compliance_status = "compliant"
            compliance_color = "green"
            compliant_count += 1

        # Generate action items
        action_items = []
        if days_until_expiration < 0:
            action_items.append(f"🔴 License expired {abs(days_until_expiration)} days ago. Renew immediately.")
        elif days_until_expiration < 30:
            action_items.append(f"🔴 License expires in {days_until_expiration} days. Renew urgently.")
        elif days_until_expiration < 90:
            action_items.append(f"🟡 License expires in {days_until_expiration} days. Begin renewal process.")

        if cme_percentage < 100:
            remaining = total_cme_required - total_cme_earned
            action_items.append(f"🔴 Complete {remaining:.1f} CME hours for {license.state} renewal.")
        else:
            action_items.append(f"✅ CME requirements met for {license.state}. Stay current!")

        states.append({
            "state": license.state,
            "state_name": state_req.get("state_name", license.state),
            "license_id": str(license.id),
            "license_type": license.license_type,
            "license_status": license.status.value,
            "expiration_date": license.expiration_date.isoformat(),
            "days_until_expiration": days_until_expiration,
            "total_cme_required": total_cme_required,
            "total_cme_earned": total_cme_earned,
            "cme_percentage": round(cme_percentage, 1),
            "compliance_status": compliance_status,
            "compliance_color": compliance_color,
            "action_items": action_items
        })

    # Determine overall status
    if non_compliant_count > 0:
        overall_status = "non-compliant"
        overall_color = "red"
    elif at_risk_count > 0:
        overall_status = "at-risk"
        overall_color = "yellow"
    else:
        overall_status = "compliant"
        overall_color = "green"

    return {
        "user_id": str(user.id),
        "total_licenses": len(licenses),
        "compliant_count": compliant_count,
        "at_risk_count": at_risk_count,
        "non_compliant_count": non_compliant_count,
        "overall_status": overall_status,
        "overall_color": overall_color,
        "states": states
    }


# ===== Endpoints =====

@router.get("/status")
async def get_compliance_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """
    Get compliance status for the current user.

    Returns compliance status for all user licenses including:
    - Overall compliance status
    - Per-state compliance status
    - CME completion percentage
    - Days until expiration
    - Action items

    Returns:
        Compliance status response
    """
    return calculate_compliance_status(current_user, db)


@router.get("/gap-analysis")
async def get_gap_analysis(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """
    Get CME gap analysis for the current user.

    Returns detailed gap analysis including:
    - Total CME remaining
    - Category-specific gaps
    - Urgency level
    - Personalized recommendations

    Optimized to avoid N+1 queries by fetching all activities at once.

    Returns:
        Gap analysis response
    """
    # Load state requirements
    state_reqs = load_state_requirements()

    # Get user's licenses
    licenses = db.query(License).filter(License.user_id == current_user.id).all()

    # OPTIMIZATION: Fetch all CME activities in one query instead of per-license
    all_activities = db.query(CMEActivity).filter(
        CMEActivity.user_id == current_user.id
    ).all()

    # Group activities by state for fast lookup
    activities_by_state = {}
    for activity in all_activities:
        state = activity.state
        if state not in activities_by_state:
            activities_by_state[state] = []
        activities_by_state[state].append(activity)

    states_analysis = []

    for license in licenses:
        # Get state requirements
        state_req = state_reqs.get(license.state, {
            "state": license.state,
            "state_name": license.state,
            "total_cme_hours_required": 50,
            "categories": {}
        })

        # Get CME activities for this state from pre-fetched data
        cme_activities = activities_by_state.get(license.state, [])
        total_cme_earned = sum(activity.credits for activity in cme_activities)
        total_required = state_req.get("total_cme_hours_required", 50)
        total_remaining = max(0, total_required - total_cme_earned)

        # Calculate days until expiration
        days_until_expiration = (license.expiration_date - date.today()).days

        # Determine urgency
        if days_until_expiration < 0:
            urgency_level = "critical"
        elif days_until_expiration < 30:
            urgency_level = "critical"
        elif days_until_expiration < 90:
            urgency_level = "high"
        elif days_until_expiration < 180:
            urgency_level = "medium"
        else:
            urgency_level = "low"

        # Generate recommendations
        recommendations = []
        if total_remaining > 0:
            recommendations.append(f"Complete {total_remaining:.1f} total CME hours")
            if days_until_expiration > 0:
                months_left = max(1, days_until_expiration / 30)
                hours_per_month = total_remaining / months_left
                recommendations.append(f"Target {hours_per_month:.1f} CME hours per month to meet deadline")
        else:
            recommendations.append("✅ All requirements met! Keep up the great work.")

        # Category gaps (simplified for now)
        category_gaps = []
        for cat_name, cat_info in state_req.get("categories", {}).items():
            required = cat_info.get("hours_required", 0)
            # Calculate earned for this category (simplified)
            earned = sum(a.credits for a in cme_activities if a.category == cat_name)
            remaining = max(0, required - earned)

            category_gaps.append({
                "category": cat_name,
                "required": required,
                "earned": earned,
                "remaining": remaining,
                "is_complete": remaining == 0
            })

        states_analysis.append({
            "state": license.state,
            "state_name": state_req.get("state_name", license.state),
            "license_id": str(license.id),
            "expiration_date": license.expiration_date.isoformat(),
            "days_until_expiration": days_until_expiration,
            "total_required": total_required,
            "total_earned": total_cme_earned,
            "total_remaining": total_remaining,
            "category_gaps": category_gaps,
            "is_on_track": total_remaining == 0,
            "urgency_level": urgency_level,
            "recommendations": recommendations
        })

    return {
        "user_id": str(current_user.id),
        "analysis_date": date.today().isoformat(),
        "total_licenses": len(licenses),
        "states": states_analysis
    }


@router.get("/reports/summary")
async def get_summary_report(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict:
    """
    Get compliance summary report.

    Returns summary report data for display/printing.

    Returns:
        Summary report response
    """
    status_data = calculate_compliance_status(current_user, db)

    return {
        "user_id": str(current_user.id),
        "generated_at": date.today().isoformat(),
        "total_licenses": status_data["total_licenses"],
        "compliant_licenses": status_data["compliant_count"],
        "states": status_data["states"]
    }


@router.get("/reports/activities")
async def export_activities_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Export all CME activities as CSV file.

    Returns:
        StreamingResponse with CSV content
    """
    # Get all user activities
    activities = db.query(CMEActivity).filter(
        CMEActivity.user_id == current_user.id
    ).order_by(CMEActivity.completion_date.desc()).all()

    # Create CSV content
    csv_lines = [
        "Completion Date,Title,Provider,Activity Type,Category,Credits,State,Notes"
    ]

    for activity in activities:
        # Escape fields that might contain commas
        title = f'"{activity.title}"' if ',' in activity.title else activity.title
        provider = f'"{activity.provider}"' if ',' in activity.provider else activity.provider
        notes = f'"{activity.notes}"' if activity.notes and ',' in activity.notes else (activity.notes or "")

        csv_lines.append(
            f"{activity.completion_date},{title},{provider},"
            f"{activity.activity_type},{activity.category},{activity.credits},"
            f"{activity.state or ''},{notes}"
        )

    csv_content = "\n".join(csv_lines)

    # Create streaming response
    return StreamingResponse(
        io.StringIO(csv_content),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=cme_activities_{date.today().isoformat()}.csv"
        }
    )


@router.get("/state-requirements")
async def get_all_state_requirements(
    current_user: User = Depends(get_current_user)
) -> Dict:
    """
    Get all state CME requirements.

    Returns complete state requirements data for reference.
    This endpoint is primarily for admin/reference purposes.

    Args:
        current_user: Authenticated user

    Returns:
        Dictionary of all state requirements

    Note: This endpoint returns reference data and does not contain PHI.
    """
    return load_state_requirements()


@router.get("/check", response_model=ComplianceReport)
async def check_compliance(
    state_code: str,
    license_type: str,
    renewal_date: date = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Check CME compliance for a specific state and license type.

    This endpoint uses the ComplianceChecker service to:
    - Verify total CME hours meet state requirements
    - Check topic-specific requirements (e.g., Pain Management, Ethics)
    - Validate frequency requirements (one-time, per renewal, every N years)
    - Identify gaps in compliance

    Args:
        state_code: Two-letter state code (e.g., "CA", "NY")
        license_type: License type (e.g., "MD", "DO")
        renewal_date: Target renewal date (defaults to today)
        current_user: Authenticated user
        db: Database session

    Returns:
        ComplianceReport with status, gaps, and topic breakdown

    Raises:
        HTTPException 404: If no license found for state
        HTTPException 422: If state requirements not found

    Author: Claude Code (Backend + Testing)
    Session: 20251111-232508
    """
    # Default renewal date to today if not provided
    if renewal_date is None:
        renewal_date = date.today()

    # Get user's license for the specified state
    license_obj = db.query(License).filter(
        and_(
            License.user_id == current_user.id,
            License.state.like(f"{state_code}%"),  # Handle CA-M, CA-O, etc.
            License.license_type == license_type
        )
    ).first()

    if not license_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No {license_type} license found for state {state_code}"
        )

    # Get user's CME activities
    activities = db.query(CMEActivity).filter(
        CMEActivity.user_id == current_user.id
    ).all()

    # Initialize compliance checker with state requirements provider
    provider = StateRequirementsProvider(db)
    checker = ComplianceChecker(provider=provider)

    # Run compliance check
    result = checker.check_compliance(
        state_code=state_code,
        license_type=license_type,
        activities=activities,
        renewal_date=renewal_date
    )

    # Convert ComplianceResult to ComplianceReport schema
    from app.schemas.compliance import ComplianceGapDetail, TopicComplianceStatus

    return ComplianceReport(
        user_id=str(current_user.id),
        status=result.status.value,
        state_code=result.state_code,
        license_type=result.license_type,
        total_hours_required=result.total_hours_required,
        total_hours_completed=result.total_hours_completed,
        renewal_date=result.renewal_date,
        last_checked=result.last_checked,
        gaps=[
            ComplianceGapDetail(
                topic_name=gap.topic_name,
                requirement_id=gap.requirement_id,
                hours_required=gap.hours_required,
                hours_completed=gap.hours_completed,
                hours_remaining=gap.hours_remaining,
                frequency_type=gap.frequency_type,
                last_completed_date=gap.last_completed_date
            )
            for gap in result.gaps
        ],
        topic_status=[
            TopicComplianceStatus(
                topic_name=topic.topic_name,
                requirement_id=topic.requirement_id,
                hours_required=topic.hours_required,
                hours_completed=topic.hours_completed,
                is_complete=topic.is_complete,
                last_completed_date=topic.last_completed_date,
                activities_count=topic.activities_count
            )
            for topic in result.topic_status
        ]
    )


# ===== Provider Dashboard Endpoints =====
# These endpoints aggregate data for the provider's personal dashboard

provider_router = APIRouter(prefix="/api/provider/dashboard", tags=["provider-dashboard"])


@provider_router.get("/licenses")
async def get_provider_licenses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's licenses with expiration and urgency information.

    @session 20251112-DASHBOARD-REAL-DATA
    @governance CSV-tracked
    """
    from datetime import datetime

    licenses = db.query(License).filter(License.user_id == current_user.id).all()

    result = []
    for license in licenses:
        days_until = None
        if license.expiration_date:
            days_until = (license.expiration_date - date.today()).days

        urgency = 'good'
        if days_until:
            if days_until < 30:
                urgency = 'critical'
            elif days_until < 90:
                urgency = 'warning'

        result.append({
            "id": str(license.id),
            "state": license.state,
            "licenseNumber": license.license_number,
            "licenseType": license.license_type,
            "issueDate": license.issue_date.isoformat() if license.issue_date else None,
            "expirationDate": license.expiration_date.isoformat() if license.expiration_date else None,
            "status": license.status.value if license.status else "unknown",
            "renewalCycleMonths": 24,  # Default, would come from CME requirements
            "daysUntilExpiration": days_until,
            "urgencyLevel": urgency
        })

    return result


@provider_router.get("/cme")
async def get_provider_cme(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's CME activities and state requirements.

    @session 20251112-DASHBOARD-REAL-DATA
    """
    from app.models.cme_requirement import CMERequirement

    activities = db.query(CMEActivity).filter(CMEActivity.user_id == current_user.id).all()

    # Get all state requirements
    all_requirements = db.query(CMERequirement).all()

    state_requirements = {}
    for req in all_requirements:
        state_requirements[req.state] = {
            "required": req.required_hours,
            "state": req.state
        }

    result = {
        "activities": [{
            "id": str(activity.id),
            "title": activity.activity_title,
            "provider": activity.provider,
            "activityType": activity.activity_type,
            "category": activity.category,
            "credits": activity.credits,
            "completionDate": activity.completion_date.isoformat() if activity.completion_date else None,
            "state": activity.state,
            "complianceStatus": activity.compliance_status.value if hasattr(activity, 'compliance_status') else "valid"
        } for activity in activities],
        "stateRequirements": state_requirements
    }

    return result


@provider_router.get("/documents")
async def get_provider_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's documents with status information.

    @session 20251112-DASHBOARD-REAL-DATA
    """
    from app.models.document import Document

    documents = db.query(Document).filter(Document.user_id == current_user.id).all()

    return [{
        "id": str(doc.id),
        "documentType": doc.document_type,
        "documentStatus": doc.document_status.value if doc.document_status else "unknown",
        "originalFilename": doc.original_filename,
        "uploadedAt": doc.uploaded_at.isoformat() if doc.uploaded_at else None,
        "parsedAt": doc.parsed_at.isoformat() if doc.parsed_at else None,
        "confidenceScore": doc.confidence_score
    } for doc in documents]


@provider_router.get("/deadlines")
async def get_provider_deadlines(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get upcoming license expiration and CME requirement deadlines.

    @session 20251112-DASHBOARD-REAL-DATA
    """
    from datetime import datetime, timedelta

    deadlines = []

    # Get upcoming license expirations (critical if < 30 days)
    licenses = db.query(License).filter(License.user_id == current_user.id).all()
    for license in licenses:
        if license.expiration_date:
            days_until = (license.expiration_date - date.today()).days
            if days_until > 0:  # Only future dates
                urgency = 'critical' if days_until < 30 else 'warning' if days_until < 90 else 'good'
                deadlines.append({
                    "id": str(license.id),
                    "title": f"{license.state} {license.license_type} License Renewal",
                    "type": "license_expiration",
                    "dueDate": license.expiration_date.isoformat(),
                    "daysUntilDue": days_until,
                    "state": license.state,
                    "urgencyLevel": urgency
                })

    # Sort by urgency then days until
    urgency_order = {'critical': 0, 'warning': 1, 'good': 2}
    deadlines.sort(key=lambda x: (urgency_order.get(x['urgencyLevel'], 3), x['daysUntilDue']))

    return deadlines
