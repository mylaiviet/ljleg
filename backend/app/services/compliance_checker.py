"""
CME Compliance Checker Service.

Validates whether a physician's CME activities meet state-specific requirements
for license renewal. Calculates compliance status, identifies gaps, and tracks
which requirements are satisfied.

Classes:
- ComplianceStatus: Enum for compliance states
- ComplianceGap: Represents a missing requirement
- TopicStatus: Tracks status of a specific topic requirement
- ComplianceResult: Complete compliance check result
- ComplianceChecker: Main service class

Author: Claude Code (Backend + Data)
Session: 20251111-224241
Module: compliance_checker
"""

from enum import Enum
from dataclasses import dataclass
from typing import List, Optional
from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.services.state_requirements_provider import (
    StateRequirementsProvider,
    StateRequirement,
    TopicRequirement
)
from app.models.cme_activity import CMEActivity


class ComplianceStatus(str, Enum):
    """Compliance status enumeration."""
    COMPLIANT = "compliant"
    PARTIAL = "partial"
    NON_COMPLIANT = "non_compliant"
    NEEDS_REVIEW = "needs_review"


@dataclass
class ComplianceGap:
    """
    Represents a missing or incomplete requirement.

    Attributes:
        topic_name: Name of the required topic
        requirement_id: ContentSpecificCME requirement_id
        hours_required: Total hours required
        hours_completed: Hours completed so far
        hours_remaining: Hours still needed
        frequency_type: How often required
        last_completed_date: When last satisfied (if ever)
    """
    topic_name: str
    requirement_id: str
    hours_required: float
    hours_completed: float
    hours_remaining: float
    frequency_type: str
    last_completed_date: Optional[date] = None


@dataclass
class TopicStatus:
    """
    Tracks completion status of a specific topic requirement.

    Attributes:
        topic_name: Name of the topic
        requirement_id: ContentSpecificCME requirement_id
        hours_required: Hours required
        hours_completed: Hours completed
        is_complete: Whether requirement is satisfied
        last_completed_date: Most recent activity for this topic
        activities_count: Number of activities that satisfy this
    """
    topic_name: str
    requirement_id: str
    hours_required: float
    hours_completed: float
    is_complete: bool
    last_completed_date: Optional[date] = None
    activities_count: int = 0


@dataclass
class ComplianceResult:
    """
    Complete result of a compliance check.

    Attributes:
        status: Overall compliance status
        state_code: State being checked
        license_type: MD, DO, etc.
        total_hours_required: Total hours needed
        total_hours_completed: Total hours completed
        renewal_date: Target renewal date
        gaps: List of missing requirements
        topic_status: Status of each topic requirement
        last_checked: When this check was performed
    """
    status: ComplianceStatus
    state_code: str
    license_type: str
    total_hours_required: int
    total_hours_completed: float
    renewal_date: date
    gaps: List[ComplianceGap]
    topic_status: List[TopicStatus]
    last_checked: date


class ComplianceChecker:
    """
    Main compliance checking service.

    Validates CME activities against state requirements and generates
    compliance reports with gap analysis.

    Usage:
        checker = ComplianceChecker(provider=StateRequirementsProvider(db))
        result = checker.check_compliance(
            state_code="CA",
            license_type="MD",
            activities=user_activities,
            renewal_date=date(2026, 1, 1)
        )
        if result.status == ComplianceStatus.COMPLIANT:
            print("All requirements met!")
    """

    def __init__(self, provider: StateRequirementsProvider):
        """
        Initialize compliance checker.

        Args:
            provider: State requirements provider instance
        """
        self.provider = provider

    def calculate_total_hours(self, activities: List[CMEActivity]) -> float:
        """
        Calculate total CME hours from activities.

        Args:
            activities: List of CME activities

        Returns:
            Total credit hours
        """
        return sum(activity.credits for activity in activities)

    def check_compliance(
        self,
        state_code: str,
        license_type: str,
        activities: List[CMEActivity],
        renewal_date: date
    ) -> ComplianceResult:
        """
        Check compliance for a physician's CME activities.

        Args:
            state_code: Two-letter state code
            license_type: MD, DO, etc.
            activities: List of completed CME activities
            renewal_date: Target license renewal date

        Returns:
            ComplianceResult with status and gap analysis
        """
        # Get requirements for this state/license type
        requirements = self.provider.get_requirements(state_code, license_type)

        if not requirements:
            return ComplianceResult(
                status=ComplianceStatus.NEEDS_REVIEW,
                state_code=state_code,
                license_type=license_type,
                total_hours_required=0,
                total_hours_completed=0,
                renewal_date=renewal_date,
                gaps=[],
                topic_status=[],
                last_checked=date.today()
            )

        # Calculate total hours
        total_hours = self.calculate_total_hours(activities)

        # Check each topic requirement
        topic_statuses = []
        gaps = []

        for topic_req in requirements.topics:
            topic_status = self._check_topic_requirement(
                topic_req=topic_req,
                activities=activities,
                renewal_date=renewal_date
            )
            topic_statuses.append(topic_status)

            if not topic_status.is_complete:
                gaps.append(ComplianceGap(
                    topic_name=topic_status.topic_name,
                    requirement_id=topic_status.requirement_id,
                    hours_required=topic_status.hours_required,
                    hours_completed=topic_status.hours_completed,
                    hours_remaining=topic_status.hours_required - topic_status.hours_completed,
                    frequency_type=topic_req.frequency_type,
                    last_completed_date=topic_status.last_completed_date
                ))

        # Determine overall compliance status
        if len(gaps) == 0 and total_hours >= requirements.total_hours:
            status = ComplianceStatus.COMPLIANT
        elif len(gaps) == len(requirements.topics):
            status = ComplianceStatus.NON_COMPLIANT
        else:
            status = ComplianceStatus.PARTIAL

        return ComplianceResult(
            status=status,
            state_code=requirements.state_code,
            license_type=license_type,
            total_hours_required=requirements.total_hours,
            total_hours_completed=total_hours,
            renewal_date=renewal_date,
            gaps=gaps,
            topic_status=topic_statuses,
            last_checked=date.today()
        )

    def _check_topic_requirement(
        self,
        topic_req: TopicRequirement,
        activities: List[CMEActivity],
        renewal_date: date
    ) -> TopicStatus:
        """
        Check if a specific topic requirement is satisfied.

        Args:
            topic_req: Topic requirement to check
            activities: List of CME activities
            renewal_date: Target renewal date

        Returns:
            TopicStatus indicating completion state
        """
        # Find activities that match this topic
        matching_activities = self._match_activities_to_topic(topic_req, activities)

        # Filter by frequency/date validity
        valid_activities = self._filter_by_frequency(
            activities=matching_activities,
            frequency_type=topic_req.frequency_type,
            frequency_years=topic_req.frequency_years,
            renewal_date=renewal_date
        )

        # Calculate hours
        hours_completed = sum(act.credits for act in valid_activities)
        is_complete = hours_completed >= topic_req.required_hours

        # Get most recent activity date
        last_date = None
        if valid_activities:
            last_date = max(act.completion_date for act in valid_activities)

        return TopicStatus(
            topic_name=topic_req.topic_name,
            requirement_id=topic_req.requirement_id,
            hours_required=topic_req.required_hours,
            hours_completed=hours_completed,
            is_complete=is_complete,
            last_completed_date=last_date,
            activities_count=len(valid_activities)
        )

    def _match_activities_to_topic(
        self,
        topic_req: TopicRequirement,
        activities: List[CMEActivity]
    ) -> List[CMEActivity]:
        """
        Find activities that satisfy a topic requirement.

        Matches based on:
        1. state_requirement_topic_ids field (explicit linkage)
        2. Category/title keywords (fuzzy matching)

        Args:
            topic_req: Topic requirement
            activities: List of all activities

        Returns:
            List of matching activities
        """
        matching = []

        for activity in activities:
            # Check explicit linkage first
            if activity.state_requirement_topic_ids:
                if topic_req.requirement_id in activity.state_requirement_topic_ids:
                    matching.append(activity)
                    continue

            # Fuzzy match on category/title
            # Match topic category keywords with activity category
            keywords = topic_req.topic_category.lower().replace("_", " ").split()
            activity_text = f"{activity.category} {activity.title}".lower()

            if any(keyword in activity_text for keyword in keywords):
                matching.append(activity)

        return matching

    def _filter_by_frequency(
        self,
        activities: List[CMEActivity],
        frequency_type: str,
        frequency_years: Optional[int],
        renewal_date: date
    ) -> List[CMEActivity]:
        """
        Filter activities by frequency/date validity.

        Args:
            activities: List of activities
            frequency_type: ONE_TIME, PER_RENEWAL, EVERY_N_YEARS
            frequency_years: Years between requirements
            renewal_date: Target renewal date

        Returns:
            List of valid activities within the frequency window
        """
        if frequency_type == "ONE_TIME":
            # One-time requirements: any past activity counts
            return activities

        if frequency_type == "PER_RENEWAL" or frequency_type == "PER_YEAR":
            # Must be within current renewal cycle
            # Assume 2-year renewal if not specified
            cycle_start = renewal_date - timedelta(days=365*2)
            return [
                act for act in activities
                if act.completion_date >= cycle_start
            ]

        if frequency_type == "EVERY_N_YEARS" and frequency_years:
            # Must be within N-year window
            window_start = renewal_date - timedelta(days=365*frequency_years)
            return [
                act for act in activities
                if act.completion_date >= window_start
            ]

        # Default: return all (conservative approach)
        return activities
