"""
Compliance Tracker Service

Tracks credential expiration, calculates compliance status, and provides
countdown alerts for licenses, DEA registrations, and CME requirements.

Session: 20251111-CSV-PARSER
Task: CSV-006

Usage:
    from app.services.compliance_tracker import ComplianceTrackerService

    tracker = ComplianceTrackerService(db_session)
    status = tracker.get_credential_status(user_id, "state_license")
    expiring = tracker.get_all_expiring_credentials(user_id, threshold_days=30)
"""

from typing import List, Dict, Optional, Any
from datetime import date, datetime, timedelta
from dataclasses import dataclass
from sqlalchemy.orm import Session
import logging

from app.config.compliance_rules import (
    get_renewal_interval,
    get_cme_requirements,
    get_alert_threshold,
    calculate_compliance_status,
    get_cme_gap_analysis
)
from app.models.license import License
from app.models.cme_activity import CMEActivity
from app.models.document import Document

logger = logging.getLogger(__name__)


@dataclass
class CredentialStatus:
    """
    Status information for a credential.

    Attributes:
        credential_type: Type of credential (state_license, dea, etc.)
        credential_id: Database ID
        license_number: License/registration number
        state: Two-letter state code (if applicable)
        issue_date: Issue date
        expiration_date: Expiration date
        days_until_expiration: Days until credential expires
        compliance_status: compliant, at-risk, or non-compliant
        alert_level: critical, warning, info, or none
        renewal_interval_months: Expected renewal interval
    """
    credential_type: str
    credential_id: str
    license_number: str
    state: Optional[str]
    issue_date: Optional[date]
    expiration_date: date
    days_until_expiration: int
    compliance_status: str
    alert_level: str
    renewal_interval_months: int


@dataclass
class CMEComplianceStatus:
    """
    CME compliance status for a user.

    Attributes:
        user_id: User UUID
        state: State code for requirements
        total_required: Total CME hours required
        total_earned: Total CME hours earned
        total_gap: Hours needed to meet requirement
        category_gaps: Hours needed per category
        is_compliant: Whether user meets all requirements
        cycle_months: CME cycle length in months
        license_expiration: Associated license expiration date
        days_until_expiration: Days until license expires
    """
    user_id: str
    state: str
    total_required: float
    total_earned: float
    total_gap: float
    category_gaps: Dict[str, float]
    is_compliant: bool
    cycle_months: int
    license_expiration: Optional[date]
    days_until_expiration: Optional[int]


class ComplianceTrackerService:
    """
    Service for tracking credential compliance and expiration.

    Integrates with License and CMEActivity models to provide
    real-time compliance status and alerts.
    """

    def __init__(self, db: Session):
        """
        Initialize compliance tracker.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def calculate_days_until_expiration(self, expiration_date: date) -> int:
        """
        Calculate days until a credential expires.

        Args:
            expiration_date: Expiration date

        Returns:
            Number of days until expiration (negative if expired)

        Example:
            >>> tracker.calculate_days_until_expiration(date(2025, 12, 31))
            50  # If today is 2025-11-11
        """
        today = date.today()
        delta = expiration_date - today
        return delta.days

    def get_alert_level(
        self,
        days_until_expiration: int,
        credential_type: str
    ) -> str:
        """
        Determine alert level based on days until expiration.

        Args:
            days_until_expiration: Days until credential expires
            credential_type: Type of credential

        Returns:
            Alert level: "critical", "warning", "info", or "none"

        Example:
            >>> tracker.get_alert_level(20, "state_license")
            'critical'  # <30 days for state licenses
        """
        if days_until_expiration < 0:
            return "critical"  # Expired

        critical_threshold = get_alert_threshold(credential_type, "critical")
        warning_threshold = get_alert_threshold(credential_type, "warning")
        info_threshold = get_alert_threshold(credential_type, "info")

        if days_until_expiration <= critical_threshold:
            return "critical"
        elif days_until_expiration <= warning_threshold:
            return "warning"
        elif days_until_expiration <= info_threshold:
            return "info"
        else:
            return "none"

    def get_credential_status(
        self,
        user_id: str,
        credential_type: str,
        state: Optional[str] = None
    ) -> Optional[CredentialStatus]:
        """
        Get compliance status for a specific credential type.

        Args:
            user_id: User UUID
            credential_type: Type of credential (state_license, dea, etc.)
            state: Optional state filter

        Returns:
            CredentialStatus object or None if not found

        Example:
            >>> status = tracker.get_credential_status(user_id, "state_license", "MO")
            >>> status.compliance_status
            'at-risk'
        """
        # Query for the credential
        query = self.db.query(License).filter(License.user_id == user_id)

        # Filter by credential type mapping
        # Note: License model doesn't have credential_type, uses license_type
        # This is a simplified implementation - adjust based on actual schema
        if state:
            query = query.filter(License.state == state)

        # Get most recent active license
        license_obj = query.filter(License.status == "active").order_by(
            License.expiration_date.desc()
        ).first()

        if not license_obj:
            return None

        # Calculate days until expiration
        days_until_exp = self.calculate_days_until_expiration(license_obj.expiration_date)

        # Get compliance status
        compliance_status = calculate_compliance_status(days_until_exp, credential_type)

        # Get alert level
        alert_level = self.get_alert_level(days_until_exp, credential_type)

        # Get renewal interval
        renewal_interval = get_renewal_interval(credential_type, license_obj.state)

        return CredentialStatus(
            credential_type=credential_type,
            credential_id=str(license_obj.id),
            license_number=license_obj.license_number,
            state=license_obj.state,
            issue_date=license_obj.issue_date,
            expiration_date=license_obj.expiration_date,
            days_until_expiration=days_until_exp,
            compliance_status=compliance_status,
            alert_level=alert_level,
            renewal_interval_months=renewal_interval
        )

    def get_all_expiring_credentials(
        self,
        user_id: str,
        threshold_days: int = 90
    ) -> List[CredentialStatus]:
        """
        Get all credentials expiring within threshold.

        Args:
            user_id: User UUID
            threshold_days: Number of days to look ahead

        Returns:
            List of CredentialStatus objects for expiring credentials

        Example:
            >>> expiring = tracker.get_all_expiring_credentials(user_id, 30)
            >>> len(expiring)
            2  # 2 credentials expiring in next 30 days
        """
        today = date.today()
        threshold_date = today + timedelta(days=threshold_days)

        # Query all active licenses expiring before threshold
        licenses = self.db.query(License).filter(
            License.user_id == user_id,
            License.status == "active",
            License.expiration_date <= threshold_date,
            License.expiration_date >= today  # Exclude already expired
        ).all()

        statuses = []
        for license_obj in licenses:
            days_until_exp = self.calculate_days_until_expiration(license_obj.expiration_date)

            # Determine credential type from license metadata
            # This is simplified - adjust based on actual schema
            credential_type = "state_license"  # Default

            compliance_status = calculate_compliance_status(days_until_exp, credential_type)
            alert_level = self.get_alert_level(days_until_exp, credential_type)
            renewal_interval = get_renewal_interval(credential_type, license_obj.state)

            statuses.append(CredentialStatus(
                credential_type=credential_type,
                credential_id=str(license_obj.id),
                license_number=license_obj.license_number,
                state=license_obj.state,
                issue_date=license_obj.issue_date,
                expiration_date=license_obj.expiration_date,
                days_until_expiration=days_until_exp,
                compliance_status=compliance_status,
                alert_level=alert_level,
                renewal_interval_months=renewal_interval
            ))

        # Sort by days until expiration (most urgent first)
        statuses.sort(key=lambda x: x.days_until_expiration)

        return statuses

    def get_cme_compliance_status(
        self,
        user_id: str,
        state: str
    ) -> CMEComplianceStatus:
        """
        Get CME compliance status for a user.

        Args:
            user_id: User UUID
            state: Two-letter state code for requirements

        Returns:
            CMEComplianceStatus object

        Example:
            >>> cme_status = tracker.get_cme_compliance_status(user_id, "MO")
            >>> cme_status.total_gap
            5.0  # Need 5 more hours
        """
        # Get license expiration date for the state
        license_obj = self.db.query(License).filter(
            License.user_id == user_id,
            License.state == state,
            License.status == "active"
        ).first()

        license_expiration = license_obj.expiration_date if license_obj else None
        days_until_exp = None
        if license_expiration:
            days_until_exp = self.calculate_days_until_expiration(license_expiration)

        # Get CME requirements for the state
        cme_req = get_cme_requirements(state)

        # Get all CME activities for the user
        # Note: This is simplified - should filter by cycle dates
        cme_activities = self.db.query(CMEActivity).filter(
            CMEActivity.user_id == user_id
        ).all()

        # Calculate total earned credits
        total_earned = sum(activity.credits for activity in cme_activities)

        # Calculate credits by category
        category_credits = {}
        for activity in cme_activities:
            category = activity.category or "General"
            category_credits[category] = category_credits.get(category, 0) + activity.credits

        # Perform gap analysis
        gap_analysis = get_cme_gap_analysis(
            earned_credits=total_earned,
            state=state,
            category_credits=category_credits
        )

        return CMEComplianceStatus(
            user_id=user_id,
            state=state,
            total_required=gap_analysis["total_required"],
            total_earned=gap_analysis["total_earned"],
            total_gap=gap_analysis["total_gap"],
            category_gaps=gap_analysis["category_gaps"],
            is_compliant=gap_analysis["is_compliant"],
            cycle_months=gap_analysis["cycle_months"],
            license_expiration=license_expiration,
            days_until_expiration=days_until_exp
        )

    def get_compliance_dashboard(self, user_id: str) -> Dict[str, Any]:
        """
        Generate compliance dashboard summary for a user.

        Args:
            user_id: User UUID

        Returns:
            Dictionary with comprehensive compliance status

        Example:
            >>> dashboard = tracker.get_compliance_dashboard(user_id)
            >>> dashboard["overall_status"]
            'at-risk'
        """
        # Get all active licenses
        licenses = self.db.query(License).filter(
            License.user_id == user_id,
            License.status == "active"
        ).all()

        credential_statuses = []
        critical_count = 0
        warning_count = 0

        for license_obj in licenses:
            days_until_exp = self.calculate_days_until_expiration(license_obj.expiration_date)
            credential_type = "state_license"  # Simplified
            compliance_status = calculate_compliance_status(days_until_exp, credential_type)
            alert_level = self.get_alert_level(days_until_exp, credential_type)

            if alert_level == "critical":
                critical_count += 1
            elif alert_level == "warning":
                warning_count += 1

            credential_statuses.append({
                "type": credential_type,
                "license_number": license_obj.license_number,
                "state": license_obj.state,
                "expiration_date": license_obj.expiration_date.isoformat(),
                "days_until_expiration": days_until_exp,
                "compliance_status": compliance_status,
                "alert_level": alert_level
            })

        # Determine overall status
        if critical_count > 0:
            overall_status = "non-compliant"
        elif warning_count > 0:
            overall_status = "at-risk"
        else:
            overall_status = "compliant"

        return {
            "user_id": user_id,
            "overall_status": overall_status,
            "credential_count": len(licenses),
            "critical_alerts": critical_count,
            "warning_alerts": warning_count,
            "credentials": credential_statuses,
            "last_updated": datetime.now().isoformat()
        }


# Convenience function for dependency injection
def get_compliance_tracker(db: Session) -> ComplianceTrackerService:
    """Get ComplianceTrackerService instance"""
    return ComplianceTrackerService(db)
