"""
CME Compliance Service - Phase 6: Provider Compliance Tracking.

This service evaluates provider CME compliance against state requirements.
It integrates:
- User licenses (from License model)
- State CME requirements (from CME requirements tables)
- CME activities (from CMEActivity model)

Key features:
1. Get CME requirements for user's active licenses
2. Calculate compliance status (hours completed vs required)
3. Identify gaps in topic-specific requirements
4. Evaluate conditional requirements (DEA, specialty, demographics)
5. Calculate renewal deadlines and urgency
6. Handle one-time vs recurring requirements

Author: Claude Code
Module: services
Session: Phase 6 - Provider Compliance Tracking
TDD: Implementation follows test-first approach
"""

from dataclasses import dataclass
from typing import List, Optional
from uuid import UUID
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.license import License, LicenseStatus
from app.models.cme_activity import CMEActivity
from app.models.cme_requirements import (
    StateCMEBaseRequirement,
    ContentSpecificCME
)
from app.services.state_requirements_provider import (
    StateRequirement,
    TopicRequirement,
    StateRequirementsProvider
)


@dataclass
class TopicGap:
    """
    Represents a gap in a topic-specific CME requirement.

    Attributes:
        topic_category: Standardized topic (OPIOID_PRESCRIBING, etc.)
        topic_name: Human-readable topic name
        hours_required: Total hours required for this topic
        hours_completed: Hours completed so far
        hours_remaining: Hours still needed
        is_satisfied: Whether requirement is fully met
        requirement_id: ID of the content-specific requirement
        is_conditional: Whether this requirement has conditions
        condition_description: Description of conditions (if any)
    """
    topic_category: str
    topic_name: str
    hours_required: float
    hours_completed: float
    hours_remaining: float
    is_satisfied: bool
    requirement_id: str
    is_conditional: bool = False
    condition_description: Optional[str] = None


@dataclass
class StateComplianceStatus:
    """
    Represents compliance status for one state.

    Attributes:
        state_code: State code (e.g., "CA-M", "TX")
        state_name: Full state name
        license_type: MD, DO, or BOTH
        total_hours_required: Total CME hours required
        total_hours_completed: Total hours completed
        total_hours_remaining: Hours still needed
        is_compliant: Whether all requirements are met
        topic_gaps: List of topic-specific gaps
        renewal_date: License renewal date
        days_until_renewal: Days remaining until renewal
        is_urgent: Whether renewal is within 90 days
    """
    state_code: str
    state_name: str
    license_type: str
    total_hours_required: int
    total_hours_completed: float
    total_hours_remaining: float
    is_compliant: bool
    topic_gaps: List[TopicGap]
    renewal_date: date
    days_until_renewal: int
    is_urgent: bool


class CMEComplianceService:
    """
    Service for evaluating CME compliance against state requirements.

    This service bridges the gap between:
    - Provider licenses (what states they're licensed in)
    - State requirements (what CME is required)
    - CME activities (what credits they've earned)

    Usage:
        service = CMEComplianceService(db_session)

        # Get requirements for user's licenses
        requirements = service.get_user_requirements(user_id)

        # Calculate compliance status
        compliance = service.calculate_compliance(user_id, license_expiration_date)

        # Check if one-time requirement is satisfied
        is_satisfied = service.check_one_time_requirement_satisfied(
            user_id, state_code, requirement_id
        )
    """

    def __init__(self, db: Session):
        """
        Initialize service with database session.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.requirements_provider = StateRequirementsProvider(db)

    def get_user_requirements(self, user_id: UUID) -> List[StateRequirement]:
        """
        Get CME requirements for all of a user's active licenses.

        Args:
            user_id: User ID

        Returns:
            List of StateRequirement objects (one per active license)

        Example:
            requirements = service.get_user_requirements(user_id)
            for req in requirements:
                print(f"{req.state_name}: {req.total_hours} hours required")
                for topic in req.topics:
                    print(f"  - {topic.topic_name}: {topic.required_hours} hours")
        """
        # Get all active licenses for user
        licenses = self.db.query(License).filter(
            License.user_id == user_id,
            License.status == LicenseStatus.ACTIVE
        ).all()

        if not licenses:
            return []

        # Get CME requirements for each licensed state
        requirements = []

        for license in licenses:
            # Get requirements for this state and license type
            state_req = self.requirements_provider.get_requirements(
                license.state,
                license.license_type
            )

            if state_req:
                # Apply conditional requirement filtering
                filtered_topics = self._filter_conditional_requirements(
                    user_id,
                    state_req.topics
                )
                state_req.topics = filtered_topics
                requirements.append(state_req)

        return requirements

    def _filter_conditional_requirements(
        self,
        user_id: UUID,
        topics: List[TopicRequirement]
    ) -> List[TopicRequirement]:
        """
        Filter conditional requirements based on user profile.

        Args:
            user_id: User ID
            topics: List of topic requirements

        Returns:
            Filtered list of requirements that apply to this user
        """
        # Get user metadata
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return topics

        user_metadata = user.user_metadata or {}

        filtered = []
        for topic in topics:
            # If not conditional, always include
            if not topic.conditional:
                filtered.append(topic)
                continue

            # Check if condition is met
            condition_met = False

            # DEA registration check
            if "DEA" in str(topic.condition_description).upper():
                if user_metadata.get("dea_registration"):
                    condition_met = True

            # Specialty check
            elif "SPECIALTY" in str(topic.condition_description).upper():
                # TODO: Implement specialty matching logic
                # For now, conservatively include specialty requirements
                condition_met = True

            # Patient demographics check
            elif "PATIENT" in str(topic.condition_description).upper():
                # TODO: Implement patient demographics matching
                # For now, conservatively include demographic requirements
                condition_met = True

            # If condition not recognized, conservatively include
            else:
                condition_met = True

            if condition_met:
                filtered.append(topic)

        return filtered

    def calculate_compliance(
        self,
        user_id: UUID,
        license_expiration_date: date
    ) -> List[StateComplianceStatus]:
        """
        Calculate compliance status for all of a user's active licenses.

        Args:
            user_id: User ID
            license_expiration_date: License expiration date (for renewal period calc)

        Returns:
            List of StateComplianceStatus objects (one per active license)

        Example:
            compliance = service.calculate_compliance(user_id, expiration_date)
            for state in compliance:
                if not state.is_compliant:
                    print(f"{state.state_name}: {state.total_hours_remaining} hours needed")
                    for gap in state.topic_gaps:
                        if not gap.is_satisfied:
                            print(f"  - {gap.topic_name}: {gap.hours_remaining} hours")
        """
        # Get requirements for user's licenses
        requirements = self.get_user_requirements(user_id)

        if not requirements:
            return []

        # Get user's CME activities
        cme_activities = self.db.query(CMEActivity).filter(
            CMEActivity.user_id == user_id
        ).all()

        compliance_statuses = []

        for state_req in requirements:
            # Calculate renewal period window
            renewal_period_months = state_req.renewal_period_months
            renewal_start_date = license_expiration_date - timedelta(
                days=renewal_period_months * 30  # Approximate months to days
            )

            # Filter activities within renewal period and for this state
            state_code_short = state_req.state_code.split('-')[0]  # "CA-M" -> "CA"
            relevant_activities = [
                activity for activity in cme_activities
                if (
                    activity.completion_date >= renewal_start_date and
                    activity.completion_date <= license_expiration_date and
                    (activity.state == state_code_short or activity.state is None)
                )
            ]

            # Calculate compliance
            compliance = self._calculate_state_compliance(
                state_req,
                relevant_activities,
                license_expiration_date
            )

            compliance_statuses.append(compliance)

        return compliance_statuses

    def _calculate_state_compliance(
        self,
        state_req: StateRequirement,
        activities: List[CMEActivity],
        renewal_date: date
    ) -> StateComplianceStatus:
        """
        Calculate compliance for a single state.

        Args:
            state_req: State requirements
            activities: CME activities within renewal period
            renewal_date: License renewal date

        Returns:
            StateComplianceStatus object
        """
        # Initialize topic tracking
        topic_allocations = {}
        for topic in state_req.topics:
            topic_allocations[topic.topic_category] = {
                "required": topic.required_hours,
                "completed": 0.0,
                "requirement_id": topic.requirement_id,
                "topic_name": topic.topic_name,
                "is_conditional": topic.conditional,
                "condition_description": topic.condition_description
            }

        # Total credits tracker
        total_credits_used = 0.0

        # First pass: Allocate topic-specific credits
        for activity in activities:
            # Map activity category to topic category
            topic_category = self._map_activity_to_topic(activity.category)

            if topic_category and topic_category in topic_allocations:
                allocation = topic_allocations[topic_category]
                # Allocate up to the required amount
                needed = allocation["required"] - allocation["completed"]
                allocated = min(activity.credits, needed)
                allocation["completed"] += allocated
                total_credits_used += allocated

                # Track excess for general pool
                excess = activity.credits - allocated
                if excess > 0:
                    total_credits_used += excess
            else:
                # Activity doesn't match specific topic, counts toward general
                total_credits_used += activity.credits

        # Build topic gaps
        topic_gaps = []
        for topic_cat, allocation in topic_allocations.items():
            hours_remaining = max(0, allocation["required"] - allocation["completed"])
            topic_gaps.append(TopicGap(
                topic_category=topic_cat,
                topic_name=allocation["topic_name"],
                hours_required=allocation["required"],
                hours_completed=allocation["completed"],
                hours_remaining=hours_remaining,
                is_satisfied=hours_remaining == 0,
                requirement_id=allocation["requirement_id"],
                is_conditional=allocation["is_conditional"],
                condition_description=allocation["condition_description"]
            ))

        # Calculate overall compliance
        total_hours_remaining = max(0, state_req.total_hours - total_credits_used)
        is_compliant = total_hours_remaining == 0 and all(gap.is_satisfied for gap in topic_gaps)

        # Calculate urgency
        days_until_renewal = (renewal_date - date.today()).days
        is_urgent = days_until_renewal <= 90 and not is_compliant

        return StateComplianceStatus(
            state_code=state_req.state_code,
            state_name=state_req.state_name,
            license_type=state_req.license_type,
            total_hours_required=state_req.total_hours,
            total_hours_completed=total_credits_used,
            total_hours_remaining=total_hours_remaining,
            is_compliant=is_compliant,
            topic_gaps=topic_gaps,
            renewal_date=renewal_date,
            days_until_renewal=days_until_renewal,
            is_urgent=is_urgent
        )

    def _map_activity_to_topic(self, activity_category: str) -> Optional[str]:
        """
        Map CME activity category to standardized topic category.

        Args:
            activity_category: Activity category from CMEActivity

        Returns:
            Standardized topic category or None
        """
        # Mapping dictionary
        category_mapping = {
            "Pain Management": "PAIN_MANAGEMENT",
            "Opioid Prescribing": "OPIOID_PRESCRIBING",
            "Controlled Substances": "CONTROLLED_SUBSTANCES",
            "Medical Ethics": "MEDICAL_ETHICS",
            "End of Life": "END_OF_LIFE_CARE",
            "Palliative Care": "PALLIATIVE_CARE",
            # Add more mappings as needed
        }

        return category_mapping.get(activity_category)

    def check_one_time_requirement_satisfied(
        self,
        user_id: UUID,
        state_code: str,
        requirement_id: str
    ) -> bool:
        """
        Check if a one-time requirement has been satisfied (ever).

        Args:
            user_id: User ID
            state_code: State code (e.g., "CA-M")
            requirement_id: Requirement ID (e.g., "CA-PAIN-001")

        Returns:
            True if requirement has been satisfied at any point
        """
        # Get the requirement
        requirement = self.db.query(ContentSpecificCME).filter(
            ContentSpecificCME.requirement_id == requirement_id,
            ContentSpecificCME.state_code == state_code
        ).first()

        if not requirement or requirement.requirement_type != "ONE_TIME":
            return False

        # Check if user has completed the required hours for this topic
        # (at any point in time, not just within renewal period)
        topic_category = requirement.topic_category
        state_code_short = state_code.split('-')[0]  # "CA-M" -> "CA"

        # Get all activities matching this topic
        activities = self.db.query(CMEActivity).filter(
            CMEActivity.user_id == user_id,
            CMEActivity.state == state_code_short
        ).all()

        # Map activities to topic and sum credits
        total_credits = 0.0
        for activity in activities:
            mapped_topic = self._map_activity_to_topic(activity.category)
            if mapped_topic == topic_category:
                total_credits += activity.credits

        # Check if enough credits
        return total_credits >= float(requirement.hours_required)
