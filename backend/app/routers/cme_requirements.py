"""
CME Requirements API endpoints.

Provides access to state-specific CME requirements for healthcare providers.
This is reference data (not PHI) accessible to all authenticated users.

Endpoints:
- GET /api/cme-requirements/states - List all states with requirements
- GET /api/cme-requirements/states/{state_code} - Get specific state requirements
- GET /api/cme-requirements/content - List content-specific requirements
- GET /api/cme-requirements/exemptions - List exemptions/equivalents
- GET /api/cme-requirements/special - List special population requirements
- GET /api/cme-requirements/boards - List state board contacts
- GET /api/cme-requirements/export/csv - Export all data to CSV

Author: Claude Code
Module: cme_requirements
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import csv
import io
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.cme_requirements import (
    StateCMEBaseRequirement,
    ContentSpecificCME,
    ExemptionEquivalent,
    SpecialPopulationRequirement,
    StateBoardContact
)

router = APIRouter(prefix="/api/cme-requirements", tags=["cme-requirements"])


# ===== State Base Requirements Endpoints =====

@router.get("/states")
async def list_states(
    board_type: Optional[str] = Query(None, description="Filter by board type (MEDICAL, OSTEOPATHIC, COMBINED)"),
    provider_type: Optional[str] = Query(None, description="Filter by provider type (MD, DO, BOTH)"),
    substantial_cme_only: Optional[bool] = Query(None, description="Only states requiring substantial CME"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    List all state CME base requirements.

    Returns base CME requirements for all states/territories.
    Supports filtering by board type, provider type, and CME requirement level.
    """
    query = db.query(StateCMEBaseRequirement)

    # Apply filters
    if board_type:
        query = query.filter(StateCMEBaseRequirement.board_type == board_type.upper())
    if provider_type:
        query = query.filter(StateCMEBaseRequirement.provider_type == provider_type.upper())
    if substantial_cme_only is not None:
        query = query.filter(StateCMEBaseRequirement.substantial_cme_required == substantial_cme_only)

    # Order by state name
    query = query.order_by(StateCMEBaseRequirement.state_name)

    results = query.all()

    return {
        "count": len(results),
        "states": [state.to_dict() for state in results]
    }


@router.get("/states/{state_code}")
async def get_state_requirements(
    state_code: str,
    include_content: bool = Query(True, description="Include content-specific requirements"),
    include_exemptions: bool = Query(True, description="Include exemptions/equivalents"),
    include_special: bool = Query(True, description="Include special population requirements"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Get complete CME requirements for a specific state.

    Returns comprehensive CME requirements including:
    - Base requirements (hours, renewal period, etc.)
    - Content-specific requirements (opioid, ethics, etc.)
    - Exemptions/equivalents (board certification, etc.)
    - Special population requirements (geriatrics, etc.)
    """
    # Get base requirement
    base_req = db.query(StateCMEBaseRequirement).filter(
        StateCMEBaseRequirement.state_code == state_code.upper()
    ).first()

    if not base_req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No CME requirements found for state code: {state_code}"
        )

    result = {
        "base_requirements": base_req.to_dict(),
    }

    # Include content-specific requirements
    if include_content:
        content_reqs = db.query(ContentSpecificCME).filter(
            ContentSpecificCME.state_code == state_code.upper()
        ).all()
        result["content_requirements"] = [req.to_dict() for req in content_reqs]

    # Include exemptions
    if include_exemptions:
        exemptions = db.query(ExemptionEquivalent).filter(
            ExemptionEquivalent.state_code == state_code.upper()
        ).all()
        result["exemptions"] = [exemption.to_dict() for exemption in exemptions]

    # Include special population requirements
    if include_special:
        special_reqs = db.query(SpecialPopulationRequirement).filter(
            SpecialPopulationRequirement.state_code == state_code.upper()
        ).all()
        result["special_requirements"] = [req.to_dict() for req in special_reqs]

    return result


# ===== Content-Specific Requirements Endpoints =====

@router.get("/content")
async def list_content_requirements(
    state_code: Optional[str] = Query(None, description="Filter by state code"),
    topic_category: Optional[str] = Query(None, description="Filter by topic category"),
    conditional_only: Optional[bool] = Query(None, description="Only conditional requirements"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    List content-specific CME requirements.

    Returns topic-specific requirements (opioid, ethics, etc.) with optional filtering.
    """
    query = db.query(ContentSpecificCME)

    # Apply filters
    if state_code:
        query = query.filter(ContentSpecificCME.state_code == state_code.upper())
    if topic_category:
        query = query.filter(ContentSpecificCME.topic_category == topic_category.upper())
    if conditional_only is not None:
        query = query.filter(ContentSpecificCME.conditional == conditional_only)

    # Order by state, then topic
    query = query.order_by(ContentSpecificCME.state_code, ContentSpecificCME.topic_category)

    results = query.all()

    return {
        "count": len(results),
        "requirements": [req.to_dict() for req in results]
    }


# ===== Exemptions/Equivalents Endpoints =====

@router.get("/exemptions")
async def list_exemptions(
    state_code: Optional[str] = Query(None, description="Filter by state code"),
    exemption_type: Optional[str] = Query(None, description="Filter by exemption type"),
    full_exemption_only: Optional[bool] = Query(None, description="Only full exemptions"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    List CME exemptions and equivalents.

    Returns exemptions (board certification, MOC, etc.) with optional filtering.
    """
    query = db.query(ExemptionEquivalent)

    # Apply filters
    if state_code:
        query = query.filter(ExemptionEquivalent.state_code == state_code.upper())
    if exemption_type:
        query = query.filter(ExemptionEquivalent.exemption_type == exemption_type.upper())
    if full_exemption_only is not None:
        query = query.filter(ExemptionEquivalent.full_exemption == full_exemption_only)

    # Order by state, then type
    query = query.order_by(ExemptionEquivalent.state_code, ExemptionEquivalent.exemption_type)

    results = query.all()

    return {
        "count": len(results),
        "exemptions": [exemption.to_dict() for exemption in results]
    }


# ===== Special Population Requirements Endpoints =====

@router.get("/special")
async def list_special_requirements(
    state_code: Optional[str] = Query(None, description="Filter by state code"),
    specialty_type: Optional[str] = Query(None, description="Filter by specialty"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    List special population CME requirements.

    Returns conditional requirements based on specialty or patient demographics.
    """
    query = db.query(SpecialPopulationRequirement)

    # Apply filters
    if state_code:
        query = query.filter(SpecialPopulationRequirement.state_code == state_code.upper())
    if specialty_type:
        query = query.filter(SpecialPopulationRequirement.specialty_type.ilike(f'%{specialty_type}%'))

    # Order by state
    query = query.order_by(SpecialPopulationRequirement.state_code)

    results = query.all()

    return {
        "count": len(results),
        "requirements": [req.to_dict() for req in results]
    }


# ===== Board Contacts Endpoints =====

@router.get("/boards")
async def list_board_contacts(
    state_code: Optional[str] = Query(None, description="Filter by state code"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    List state medical board contact information.

    Returns contact information and links for state medical boards.
    """
    query = db.query(StateBoardContact)

    # Apply filters
    if state_code:
        query = query.filter(StateBoardContact.state_code == state_code.upper())

    # Order by state code
    query = query.order_by(StateBoardContact.state_code)

    results = query.all()

    return {
        "count": len(results),
        "boards": [board.to_dict() for board in results]
    }


# ===== CSV Export Endpoints =====

@router.get("/export/csv/base-requirements")
async def export_base_requirements_csv(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Export state base requirements to CSV.

    Returns a CSV file with all state base CME requirements.
    """
    # Get all base requirements
    requirements = db.query(StateCMEBaseRequirement).order_by(
        StateCMEBaseRequirement.state_code
    ).all()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        'state_code', 'state_name', 'board_type', 'provider_type',
        'substantial_cme_required', 'cme_equivalent_accepted',
        'total_hours_required', 'renewal_period_months', 'hours_per_year_equivalent',
        'min_category1_hours', 'category1_percentage', 'max_category2_hours',
        'rollover_allowed', 'max_rollover_hours', 'accreditation_required',
        'effective_date', 'last_updated', 'statute_citation', 'board_guidance_url', 'notes'
    ])

    writer.writeheader()
    for req in requirements:
        writer.writerow(req.to_dict())

    # Prepare response
    output.seek(0)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"cme_base_requirements_{timestamp}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/export/csv/content-requirements")
async def export_content_requirements_csv(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Export content-specific requirements to CSV.

    Returns a CSV file with all content-specific CME requirements.
    """
    # Get all content requirements
    requirements = db.query(ContentSpecificCME).order_by(
        ContentSpecificCME.state_code, ContentSpecificCME.topic_category
    ).all()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        'requirement_id', 'state_code', 'board_type', 'provider_type',
        'topic_category', 'topic_subcategory', 'hours_required',
        'requirement_type', 'frequency_months', 'frequency_description',
        'conditional', 'condition_type', 'condition_description',
        'applies_to_new_licensees', 'new_licensee_timeframe',
        'effective_date', 'statute_citation', 'notes'
    ])

    writer.writeheader()
    for req in requirements:
        writer.writerow(req.to_dict())

    # Prepare response
    output.seek(0)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"cme_content_requirements_{timestamp}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/export/csv/exemptions")
async def export_exemptions_csv(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Export exemptions/equivalents to CSV.

    Returns a CSV file with all CME exemptions and equivalents.
    """
    # Get all exemptions
    exemptions = db.query(ExemptionEquivalent).order_by(
        ExemptionEquivalent.state_code, ExemptionEquivalent.exemption_type
    ).all()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        'exemption_id', 'state_code', 'board_type', 'exemption_type',
        'exemption_category', 'description', 'credit_hours_granted',
        'full_exemption', 'conditions', 'documentation_required',
        'board_organizations', 'statute_citation', 'notes'
    ])

    writer.writeheader()
    for exemption in exemptions:
        writer.writerow(exemption.to_dict())

    # Prepare response
    output.seek(0)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"cme_exemptions_{timestamp}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/export/csv/special-requirements")
async def export_special_requirements_csv(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Export special population requirements to CSV.

    Returns a CSV file with all special population CME requirements.
    """
    # Get all special requirements
    requirements = db.query(SpecialPopulationRequirement).order_by(
        SpecialPopulationRequirement.state_code
    ).all()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        'requirement_id', 'state_code', 'provider_type', 'specialty_type',
        'population_criteria', 'hours_required', 'percentage_of_total',
        'topic_area', 'statute_citation', 'notes'
    ])

    writer.writeheader()
    for req in requirements:
        writer.writerow(req.to_dict())

    # Prepare response
    output.seek(0)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"cme_special_requirements_{timestamp}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/export/csv/board-contacts")
async def export_board_contacts_csv(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Export state board contacts to CSV.

    Returns a CSV file with all state medical board contact information.
    """
    # Get all board contacts
    contacts = db.query(StateBoardContact).order_by(
        StateBoardContact.state_code
    ).all()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        'state_code', 'board_name', 'board_abbreviation', 'website_url',
        'cme_guidance_url', 'contact_email', 'phone', 'last_verified', 'notes'
    ])

    writer.writeheader()
    for contact in contacts:
        writer.writerow(contact.to_dict())

    # Prepare response
    output.seek(0)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"cme_board_contacts_{timestamp}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/export/csv/complete")
async def export_complete_dataset_csv(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Export complete CME requirements dataset as a ZIP of CSV files.

    Returns a ZIP file containing all 5 CSV files:
    - base_requirements.csv
    - content_requirements.csv
    - exemptions.csv
    - special_requirements.csv
    - board_contacts.csv
    """
    import zipfile

    # Create ZIP file in memory
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # Add each CSV to the ZIP
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # 1. Base requirements
        base_reqs = db.query(StateCMEBaseRequirement).order_by(StateCMEBaseRequirement.state_code).all()
        csv_buffer = io.StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=list(base_reqs[0].to_dict().keys()) if base_reqs else [])
        writer.writeheader()
        for req in base_reqs:
            writer.writerow(req.to_dict())
        zip_file.writestr('base_requirements.csv', csv_buffer.getvalue())

        # 2. Content requirements
        content_reqs = db.query(ContentSpecificCME).order_by(ContentSpecificCME.state_code).all()
        csv_buffer = io.StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=list(content_reqs[0].to_dict().keys()) if content_reqs else [])
        writer.writeheader()
        for req in content_reqs:
            writer.writerow(req.to_dict())
        zip_file.writestr('content_requirements.csv', csv_buffer.getvalue())

        # 3. Exemptions
        exemptions = db.query(ExemptionEquivalent).order_by(ExemptionEquivalent.state_code).all()
        csv_buffer = io.StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=list(exemptions[0].to_dict().keys()) if exemptions else [])
        writer.writeheader()
        for exemption in exemptions:
            writer.writerow(exemption.to_dict())
        zip_file.writestr('exemptions.csv', csv_buffer.getvalue())

        # 4. Special requirements
        special_reqs = db.query(SpecialPopulationRequirement).order_by(SpecialPopulationRequirement.state_code).all()
        csv_buffer = io.StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=list(special_reqs[0].to_dict().keys()) if special_reqs else [])
        writer.writeheader()
        for req in special_reqs:
            writer.writerow(req.to_dict())
        zip_file.writestr('special_requirements.csv', csv_buffer.getvalue())

        # 5. Board contacts
        contacts = db.query(StateBoardContact).order_by(StateBoardContact.state_code).all()
        csv_buffer = io.StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=list(contacts[0].to_dict().keys()) if contacts else [])
        writer.writeheader()
        for contact in contacts:
            writer.writerow(contact.to_dict())
        zip_file.writestr('board_contacts.csv', csv_buffer.getvalue())

    # Prepare response
    zip_buffer.seek(0)
    filename = f"cme_requirements_complete_{timestamp}.zip"

    return StreamingResponse(
        iter([zip_buffer.getvalue()]),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ===== Summary Statistics Endpoint =====

@router.get("/statistics")
async def get_statistics(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Get summary statistics for CME requirements database.

    Returns counts and key metrics across all tables.
    """
    return {
        "total_states": db.query(StateCMEBaseRequirement).count(),
        "total_content_requirements": db.query(ContentSpecificCME).count(),
        "total_exemptions": db.query(ExemptionEquivalent).count(),
        "total_special_requirements": db.query(SpecialPopulationRequirement).count(),
        "total_board_contacts": db.query(StateBoardContact).count(),
        "states_with_substantial_cme": db.query(StateCMEBaseRequirement).filter(
            StateCMEBaseRequirement.substantial_cme_required == True
        ).count(),
        "states_accepting_equivalents": db.query(StateCMEBaseRequirement).filter(
            StateCMEBaseRequirement.cme_equivalent_accepted == True
        ).count(),
        "conditional_requirements": db.query(ContentSpecificCME).filter(
            ContentSpecificCME.conditional == True
        ).count(),
    }
