"""
Admin schemas for multi-provider management.

Author: Claude Code
Module: admin
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class ProviderSummary(BaseModel):
    """Provider summary for list view."""
    id: str
    email: str
    first_name: str
    last_name: str
    npi: str
    role: str
    is_active: bool
    total_licenses: int
    active_licenses: int
    compliance_status: str  # "compliant", "at-risk", "non-compliant"
    last_login: Optional[str] = None

    class Config:
        from_attributes = True


class ProviderListResponse(BaseModel):
    """Response for provider list endpoint."""
    total: int = Field(..., description="Total number of providers matching filters")
    skip: int = Field(..., description="Pagination offset")
    limit: int = Field(..., description="Pagination limit")
    providers: List[ProviderSummary] = Field(..., description="List of provider summaries")


class ProviderComplianceStatus(BaseModel):
    """Provider compliance status for overview."""
    provider_id: str
    provider_name: str
    provider_email: str
    npi: str
    total_licenses: int
    active_licenses: int
    expired_licenses: int
    total_cme_activities: int
    compliance_status: str  # "compliant", "at-risk", "non-compliant"
    compliance_color: str  # "green", "yellow", "red"


class ComplianceOverviewResponse(BaseModel):
    """Aggregate compliance overview for all providers."""
    total_providers: int
    compliant_count: int
    at_risk_count: int
    non_compliant_count: int
    providers: List[ProviderComplianceStatus]
