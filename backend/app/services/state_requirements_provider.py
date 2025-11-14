"""
State Requirements Provider - Database-backed CME requirement queries.

This module provides an abstraction layer for querying state-specific CME
requirements from the database. It interfaces with the content_specific_cme
table populated by the PDF parsing agent.

Classes:
- StateRequirementsProvider: Database query interface
- StateRequirement: Data structure for state requirements
- TopicRequirement: Data structure for topic-specific requirements

Author: Claude Code (Backend + Data)
Session: 20251111-224241
Module: state_requirements_provider
"""

from dataclasses import dataclass
from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import date, timedelta

from app.models.cme_requirements import (
    StateCMEBaseRequirement,
    ContentSpecificCME
)


@dataclass
class TopicRequirement:
    """
    Represents a single topic-specific CME requirement.

    Attributes:
        requirement_id: Unique ID from content_specific_cme table
        topic_name: Human-readable topic name
        topic_category: Standardized category (OPIOID_PRESCRIBING, etc.)
        required_hours: Hours required for this topic
        frequency_type: ONE_TIME, PER_RENEWAL, PER_YEAR, EVERY_N_YEARS
        frequency_months: How often required (for recurring)
        frequency_years: Calculated years between requirements
        conditional: Whether requirement has conditions
        condition_description: Full condition details
        applies_to_new_licensees: Special requirement for new licensees
    """
    requirement_id: str
    topic_name: str
    topic_category: str
    required_hours: float
    frequency_type: str
    frequency_months: Optional[int] = None
    frequency_years: Optional[int] = None
    conditional: bool = False
    condition_description: Optional[str] = None
    applies_to_new_licensees: bool = False


@dataclass
class StateRequirement:
    """
    Represents complete CME requirements for a state and license type.

    Attributes:
        state_code: State code (e.g., "CA-M", "TX")
        state_name: Full state name
        license_type: MD, DO, or BOTH
        total_hours: Total CME hours per cycle
        renewal_period_months: License renewal period
        renewal_period_years: Calculated renewal period in years
        topics: List of topic-specific requirements
    """
    state_code: str
    state_name: str
    license_type: str
    total_hours: int
    renewal_period_months: int
    renewal_period_years: int
    topics: List[TopicRequirement]


class StateRequirementsProvider:
    """
    Database-backed provider for state CME requirements.

    Queries the content_specific_cme table to retrieve state-specific
    CME requirements including topic-specific hours, frequencies, and conditions.

    Usage:
        provider = StateRequirementsProvider(db_session)
        requirements = provider.get_requirements("CA", "MD")

    This replaces the need for a mock provider - we use real data from the database.
    """

    def __init__(self, db: Session):
        """
        Initialize provider with database session.

        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_requirements(self, state: str, license_type: str) -> Optional[StateRequirement]:
        """
        Get complete CME requirements for a state and license type.

        Args:
            state: Two-letter state code (e.g., "CA", "TX")
            license_type: "MD", "DO", or "BOTH"

        Returns:
            StateRequirement object with all requirements, or None if not found

        Example:
            requirements = provider.get_requirements("CA", "MD")
            print(f"California MD requires {requirements.total_hours} hours")
            for topic in requirements.topics:
                print(f"  - {topic.topic_name}: {topic.required_hours} hours")
        """
        # Query base requirements
        # Handle both "CA" and "CA-M" style state codes
        state_code_pattern = f"{state.upper()}%"

        base_req = self.db.query(StateCMEBaseRequirement).filter(
            StateCMEBaseRequirement.state_code.like(state_code_pattern),
            StateCMEBaseRequirement.provider_type.in_([license_type, "BOTH"])
        ).first()

        if not base_req:
            return None

        # Query content-specific requirements
        content_reqs = self.db.query(ContentSpecificCME).filter(
            ContentSpecificCME.state_code == base_req.state_code,
            ContentSpecificCME.provider_type.in_([license_type, "BOTH"])
        ).all()

        # Convert to TopicRequirement objects
        topics = []
        for req in content_reqs:
            # Calculate frequency in years if applicable
            frequency_years = None
            if req.frequency_months:
                frequency_years = req.frequency_months // 12

            topics.append(TopicRequirement(
                requirement_id=req.requirement_id,
                topic_name=req.topic_subcategory or req.topic_category,
                topic_category=req.topic_category,
                required_hours=float(req.hours_required),
                frequency_type=req.requirement_type,
                frequency_months=req.frequency_months,
                frequency_years=frequency_years,
                conditional=req.conditional,
                condition_description=req.condition_description,
                applies_to_new_licensees=req.applies_to_new_licensees
            ))

        # Calculate renewal period in years
        renewal_years = base_req.renewal_period_months // 12 if base_req.renewal_period_months else 2

        return StateRequirement(
            state_code=base_req.state_code,
            state_name=base_req.state_name,
            license_type=license_type,
            total_hours=base_req.total_hours_required or 0,
            renewal_period_months=base_req.renewal_period_months or 24,
            renewal_period_years=renewal_years,
            topics=topics
        )

    def get_all_states(self) -> List[str]:
        """
        Get list of all states with CME requirements.

        Returns:
            List of state codes
        """
        states = self.db.query(StateCMEBaseRequirement.state_code).distinct().all()
        return [state[0] for state in states]

    def get_topic_categories(self) -> List[str]:
        """
        Get list of all topic categories across all states.

        Returns:
            List of standardized topic categories
        """
        categories = self.db.query(ContentSpecificCME.topic_category).distinct().all()
        return [cat[0] for cat in categories]

    def search_requirements_by_topic(self, topic_category: str) -> List[ContentSpecificCME]:
        """
        Find all states that require a specific topic.

        Args:
            topic_category: Standardized topic (e.g., "OPIOID_PRESCRIBING")

        Returns:
            List of ContentSpecificCME records
        """
        return self.db.query(ContentSpecificCME).filter(
            ContentSpecificCME.topic_category == topic_category.upper()
        ).all()
