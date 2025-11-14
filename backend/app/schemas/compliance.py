"""
Pydantic schemas for Compliance API endpoints.

Schemas:
- ComplianceStatusResponse: Overall compliance status response
- StateComplianceStatus: Per-state compliance details
- GapAnalysisResponse: CME gap analysis response
- StateGapAnalysis: Per-state gap analysis details
- ComplianceReport: Detailed compliance check result (NEW)
- ComplianceGapDetail: Specific requirement gap (NEW)
- TopicComplianceStatus: Topic-specific compliance status (NEW)

Author: Claude Code
Module: compliance
Session: 20251111-224241 (compliance checker integration)
"""

from pydantic import BaseModel, Field, ConfigDict
from datetime import date, datetime
from typing import List, Optional, Dict


class StateComplianceStatus(BaseModel):
    """Compliance status for a single state."""

    state: str = Field(..., description="Two-letter US state code")
    state_name: str = Field(..., description="Full state name")
    license_id: str = Field(..., description="License UUID")
    license_type: str = Field(..., description="License type (MD, DO, NP, etc.)")
    license_status: str = Field(..., description="License status (active, expired, etc.)")
    expiration_date: date = Field(..., description="License expiration date")
    days_until_expiration: int = Field(..., description="Days until license expires (negative if expired)")

    # CME requirements and progress
    total_cme_required: float = Field(..., description="Total CME hours required")
    total_cme_earned: float = Field(..., description="Total CME hours earned")
    cme_percentage: float = Field(..., description="Percentage of required CME completed (0-100+)")

    # Compliance status
    compliance_status: str = Field(..., description="Overall status: 'compliant', 'at-risk', 'expired', or 'non-compliant'")
    compliance_color: str = Field(..., description="Color code: 'green', 'yellow', 'red'")

    # Action items
    action_items: List[str] = Field(default_factory=list, description="List of action items needed")

    model_config = ConfigDict(from_attributes=True)


class ComplianceStatusResponse(BaseModel):
    """Overall compliance status for all user licenses."""

    user_id: str = Field(..., description="User UUID")
    total_licenses: int = Field(..., description="Total number of licenses")
    compliant_count: int = Field(..., description="Number of compliant licenses")
    at_risk_count: int = Field(..., description="Number of at-risk licenses")
    non_compliant_count: int = Field(..., description="Number of non-compliant licenses")

    overall_status: str = Field(..., description="Overall status: 'compliant', 'at-risk', or 'non-compliant'")
    overall_color: str = Field(..., description="Color code: 'green', 'yellow', 'red'")

    states: List[StateComplianceStatus] = Field(default_factory=list, description="Per-state compliance details")

    model_config = ConfigDict(from_attributes=True)


class CategoryGap(BaseModel):
    """CME gap for a specific category."""

    category: str = Field(..., description="Category name (e.g., 'Pain Management', 'Ethics')")
    required: float = Field(..., description="Required hours for this category")
    earned: float = Field(..., description="Earned hours for this category")
    remaining: float = Field(..., description="Remaining hours needed (0 if complete)")
    is_complete: bool = Field(..., description="Whether requirement is met")


class StateGapAnalysis(BaseModel):
    """Gap analysis for a single state."""

    state: str = Field(..., description="Two-letter US state code")
    state_name: str = Field(..., description="Full state name")
    license_id: str = Field(..., description="License UUID")
    expiration_date: date = Field(..., description="License expiration date")
    days_until_expiration: int = Field(..., description="Days until license expires")

    # Overall CME gap
    total_required: float = Field(..., description="Total CME hours required")
    total_earned: float = Field(..., description="Total CME hours earned")
    total_remaining: float = Field(..., description="Total hours remaining (0 if complete)")

    # Category breakdown
    category_gaps: List[CategoryGap] = Field(default_factory=list, description="Per-category gap analysis")

    # Recommendations
    is_on_track: bool = Field(..., description="Whether user is on track to meet requirements")
    urgency_level: str = Field(..., description="Urgency: 'low', 'medium', 'high', 'critical'")
    recommendations: List[str] = Field(default_factory=list, description="Personalized recommendations")

    model_config = ConfigDict(from_attributes=True)


class GapAnalysisResponse(BaseModel):
    """Gap analysis for all user licenses."""

    user_id: str = Field(..., description="User UUID")
    analysis_date: date = Field(..., description="Date of analysis")
    total_licenses: int = Field(..., description="Total number of licenses")

    states: List[StateGapAnalysis] = Field(default_factory=list, description="Per-state gap analysis")

    model_config = ConfigDict(from_attributes=True)


class ComplianceSummaryReport(BaseModel):
    """Compliance summary report data."""

    user_id: str = Field(..., description="User UUID")
    generated_at: date = Field(..., description="Report generation date")

    # User info (non-PHI for report header)
    total_licenses: int = Field(..., description="Total number of licenses")
    compliant_licenses: int = Field(..., description="Number of compliant licenses")

    # Summary data
    states: List[StateComplianceStatus] = Field(default_factory=list, description="Per-state compliance")

    model_config = ConfigDict(from_attributes=True)


class ActivityExportRecord(BaseModel):
    """Single CME activity record for export."""

    completion_date: date = Field(..., description="Completion date")
    title: str = Field(..., description="Activity title")
    provider: str = Field(..., description="Provider name")
    activity_type: str = Field(..., description="Activity type")
    category: str = Field(..., description="Category")
    credits: float = Field(..., description="Credits earned")
    state: Optional[str] = Field(None, description="State (if applicable)")
    notes: Optional[str] = Field(None, description="Notes")

    model_config = ConfigDict(from_attributes=True)


class ActivityExportResponse(BaseModel):
    """CME activity export response."""

    user_id: str = Field(..., description="User UUID")
    generated_at: date = Field(..., description="Export generation date")
    total_activities: int = Field(..., description="Total number of activities")
    total_credits: float = Field(..., description="Total credits earned")

    activities: List[ActivityExportRecord] = Field(default_factory=list, description="Activity records")

    model_config = ConfigDict(from_attributes=True)


# ===== NEW: Compliance Checker Schemas (Session: 20251111-224241) =====

class ComplianceGapDetail(BaseModel):
    """Detailed information about a specific compliance gap."""

    topic_name: str = Field(..., description="Name of the required topic")
    requirement_id: str = Field(..., description="ContentSpecificCME requirement_id")
    hours_required: float = Field(..., description="Total hours required for this topic")
    hours_completed: float = Field(..., description="Hours completed so far")
    hours_remaining: float = Field(..., description="Hours still needed")
    frequency_type: str = Field(..., description="How often required (ONE_TIME, PER_RENEWAL, etc.)")
    last_completed_date: Optional[date] = Field(None, description="When last satisfied (if ever)")

    model_config = ConfigDict(from_attributes=True)


class TopicComplianceStatus(BaseModel):
    """Compliance status for a specific topic requirement."""

    topic_name: str = Field(..., description="Name of the topic")
    requirement_id: str = Field(..., description="ContentSpecificCME requirement_id")
    hours_required: float = Field(..., description="Hours required")
    hours_completed: float = Field(..., description="Hours completed")
    is_complete: bool = Field(..., description="Whether requirement is satisfied")
    last_completed_date: Optional[date] = Field(None, description="Most recent activity for this topic")
    activities_count: int = Field(0, description="Number of activities that satisfy this")

    model_config = ConfigDict(from_attributes=True)


class ComplianceReport(BaseModel):
    """Complete compliance check result for a state and license type."""

    user_id: str = Field(..., description="User UUID")
    status: str = Field(..., description="Overall compliance status: compliant, partial, non_compliant, needs_review")
    state_code: str = Field(..., description="State being checked")
    license_type: str = Field(..., description="MD, DO, etc.")
    total_hours_required: int = Field(..., description="Total hours needed")
    total_hours_completed: float = Field(..., description="Total hours completed")
    renewal_date: date = Field(..., description="Target renewal date")
    last_checked: date = Field(..., description="When this check was performed")

    gaps: List[ComplianceGapDetail] = Field(default_factory=list, description="List of missing requirements")
    topic_status: List[TopicComplianceStatus] = Field(default_factory=list, description="Status of each topic requirement")

    model_config = ConfigDict(from_attributes=True)
