"""
CME Requirements models for state-specific continuing medical education requirements.

This module contains models for tracking state-level CME requirements that providers
must comply with for license renewal. Data sourced from FSMB and state medical boards.

Models:
- StateCMEBaseRequirement: Core CME hour requirements by state
- ContentSpecificCME: Topic-specific CME requirements (opioid, ethics, etc.)
- ExemptionEquivalent: Board certification and other exemptions
- SpecialPopulationRequirement: Conditional requirements based on specialty/patients
- StateBoardContact: Reference data for state medical boards

Author: Claude Code
Module: cme_requirements
"""

from sqlalchemy import (
    Column, String, Integer, Boolean, Date, DateTime, Text,
    ForeignKey, Index, CheckConstraint, UniqueConstraint
)
from sqlalchemy.types import Numeric as Decimal
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from typing import Optional

from app.core.database import Base


class StateCMEBaseRequirement(Base):
    """
    State-level base CME requirements for license renewal.

    Tracks the fundamental CME hour requirements for each state/territory,
    including renewal periods, category requirements, and rollover policies.

    Attributes:
        id: Primary key (UUID)
        state_code: State/territory code (e.g., "CA-M", "CA-O", "TX")
        state_name: Full state name
        board_type: MEDICAL, OSTEOPATHIC, or COMBINED
        provider_type: MD, DO, or BOTH
        substantial_cme_required: Whether state requires substantial CME
        cme_equivalent_accepted: Whether equivalents (board cert) accepted
        total_hours_required: Total CME hours per cycle
        renewal_period_months: License renewal period in months
        hours_per_year_equivalent: Calculated annual rate
        min_category1_hours: Minimum Category 1 hours required
        category1_percentage: Percentage that must be Category 1
        max_category2_hours: Maximum Category 2 hours allowed
        rollover_allowed: Whether credits can roll over
        max_rollover_hours: Maximum hours that can roll over
        accreditation_required: Required accrediting bodies (comma-separated)
        effective_date: When requirement became effective
        statute_citation: Legal reference
        board_guidance_url: Link to official guidance
        notes: Additional context and edge cases
    """

    __tablename__ = "state_cme_base_requirements"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # State identifiers
    state_code = Column(
        String(10),
        nullable=False,
        unique=True,
        index=True,
        comment="State/territory code with board designation (e.g., CA-M, CA-O, TX)"
    )
    state_name = Column(String(50), nullable=False, comment="Full state name")
    board_type = Column(
        String(20),
        nullable=False,
        comment="MEDICAL, OSTEOPATHIC, or COMBINED"
    )
    provider_type = Column(
        String(10),
        nullable=False,
        comment="MD, DO, or BOTH"
    )

    # CME requirement flags
    substantial_cme_required = Column(
        Boolean,
        nullable=False,
        default=True,
        comment="Whether state requires substantial CME (>=15 hrs/year)"
    )
    cme_equivalent_accepted = Column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether board certification/equivalents accepted"
    )

    # Hour requirements
    total_hours_required = Column(
        Integer,
        nullable=True,
        comment="Total CME hours required per cycle"
    )
    renewal_period_months = Column(
        Integer,
        nullable=True,
        comment="License renewal period in months (12, 24, 36, 48)"
    )
    hours_per_year_equivalent = Column(
        Decimal(5, 2),
        nullable=True,
        comment="Calculated: total_hours / (renewal_period_months / 12)"
    )

    # Category requirements
    min_category1_hours = Column(
        Integer,
        nullable=True,
        comment="Minimum Category 1 hours required"
    )
    category1_percentage = Column(
        Decimal(5, 2),
        nullable=True,
        comment="Percentage of total that must be Category 1"
    )
    max_category2_hours = Column(
        Integer,
        nullable=True,
        comment="Maximum Category 2 hours allowed"
    )

    # Rollover policy
    rollover_allowed = Column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether excess credits can roll over to next cycle"
    )
    max_rollover_hours = Column(
        Integer,
        nullable=True,
        comment="Maximum hours that can roll over"
    )

    # Accreditation
    accreditation_required = Column(
        String(200),
        nullable=True,
        comment="Required accrediting bodies (e.g., 'AMA, AOA, ACCME')"
    )

    # Dates and legal references
    effective_date = Column(
        Date,
        nullable=True,
        comment="When requirement became effective"
    )
    last_updated = Column(
        Date,
        nullable=False,
        default=datetime.utcnow,
        comment="When this record was last updated"
    )
    statute_citation = Column(
        Text,
        nullable=True,
        comment="Legal reference (statute, regulation, admin code)"
    )
    board_guidance_url = Column(
        String(500),
        nullable=True,
        comment="Link to official board guidance"
    )

    # Edge cases and additional details
    notes = Column(
        Text,
        nullable=True,
        comment="Additional context, exemptions, and edge cases that don't fit the normalized structure"
    )

    # Metadata
    requirement_metadata = Column(
        JSONB,
        nullable=True,
        comment="Extensible metadata for future requirements"
    )

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    content_requirements = relationship(
        "ContentSpecificCME",
        back_populates="base_requirement",
        cascade="all, delete-orphan"
    )
    exemptions = relationship(
        "ExemptionEquivalent",
        back_populates="base_requirement",
        cascade="all, delete-orphan"
    )
    special_requirements = relationship(
        "SpecialPopulationRequirement",
        back_populates="base_requirement",
        cascade="all, delete-orphan"
    )

    # Constraints and indexes
    __table_args__ = (
        CheckConstraint(
            "board_type IN ('MEDICAL', 'OSTEOPATHIC', 'COMBINED')",
            name='ck_board_type'
        ),
        CheckConstraint(
            "provider_type IN ('MD', 'DO', 'BOTH')",
            name='ck_provider_type'
        ),
        CheckConstraint(
            'total_hours_required IS NULL OR total_hours_required >= 0',
            name='ck_total_hours_non_negative'
        ),
        CheckConstraint(
            'renewal_period_months IS NULL OR renewal_period_months IN (12, 24, 36, 48)',
            name='ck_valid_renewal_period'
        ),
        Index('idx_state_base_state_code', 'state_code'),
        Index('idx_state_base_board_type', 'board_type'),
        Index('idx_state_base_provider_type', 'provider_type'),
    )

    def __repr__(self) -> str:
        return f"<StateCMEBaseRequirement(state_code={self.state_code}, hours={self.total_hours_required})>"

    def to_dict(self) -> dict:
        """Convert to dictionary for API responses and CSV export."""
        return {
            "id": str(self.id),
            "state_code": self.state_code,
            "state_name": self.state_name,
            "board_type": self.board_type,
            "provider_type": self.provider_type,
            "substantial_cme_required": self.substantial_cme_required,
            "cme_equivalent_accepted": self.cme_equivalent_accepted,
            "total_hours_required": self.total_hours_required,
            "renewal_period_months": self.renewal_period_months,
            "hours_per_year_equivalent": float(self.hours_per_year_equivalent) if self.hours_per_year_equivalent else None,
            "min_category1_hours": self.min_category1_hours,
            "category1_percentage": float(self.category1_percentage) if self.category1_percentage else None,
            "max_category2_hours": self.max_category2_hours,
            "rollover_allowed": self.rollover_allowed,
            "max_rollover_hours": self.max_rollover_hours,
            "accreditation_required": self.accreditation_required,
            "effective_date": self.effective_date.isoformat() if self.effective_date else None,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
            "statute_citation": self.statute_citation,
            "board_guidance_url": self.board_guidance_url,
            "notes": self.notes,
            "metadata": self.metadata,
        }


class ContentSpecificCME(Base):
    """
    Content-specific CME requirements (topics like opioid, ethics, etc.).

    Tracks state requirements for specific CME topics such as opioid prescribing,
    medical ethics, cultural competency, etc. Many states require specific hours
    in certain topics, often with conditions (DEA registration, specialty, etc.).

    Attributes:
        id: Primary key (UUID)
        requirement_id: Unique identifier (e.g., "AL-MD-OPIOID-001")
        state_code: Foreign key to state_cme_base_requirements
        board_type: MEDICAL, OSTEOPATHIC, or COMBINED
        provider_type: MD, DO, or BOTH
        topic_category: Standardized topic (OPIOID_PRESCRIBING, MEDICAL_ETHICS, etc.)
        topic_subcategory: Specific focus within category
        hours_required: Hours required for this topic
        requirement_type: ONE_TIME, PER_RENEWAL, PER_YEAR, EVERY_N_YEARS
        frequency_months: How often required (for recurring requirements)
        frequency_description: Human-readable frequency
        conditional: Whether requirement has conditions
        condition_type: Type of condition (DEA_REGISTRATION, SPECIALTY, etc.)
        condition_description: Full condition details
        applies_to_new_licensees: Special requirement for new licensees
        new_licensee_timeframe: Months for new licensees to complete
        effective_date: When requirement became effective
        statute_citation: Legal reference
        notes: Additional details and edge cases
    """

    __tablename__ = "content_specific_cme"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Unique identifier for this requirement
    requirement_id = Column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique identifier (e.g., AL-MD-OPIOID-001)"
    )

    # Foreign key to base requirement
    state_code = Column(
        String(10),
        ForeignKey("state_cme_base_requirements.state_code", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Links to state base requirements"
    )

    # Provider identifiers
    board_type = Column(
        String(20),
        nullable=False,
        comment="MEDICAL, OSTEOPATHIC, or COMBINED"
    )
    provider_type = Column(
        String(10),
        nullable=False,
        comment="MD, DO, or BOTH"
    )

    # Topic classification
    topic_category = Column(
        String(50),
        nullable=False,
        index=True,
        comment="Standardized topic (OPIOID_PRESCRIBING, MEDICAL_ETHICS, etc.)"
    )
    topic_subcategory = Column(
        String(100),
        nullable=True,
        comment="Specific focus within category"
    )

    # Hour requirements
    hours_required = Column(
        Decimal(4, 2),
        nullable=False,
        comment="Hours required for this topic"
    )

    # Frequency
    requirement_type = Column(
        String(20),
        nullable=False,
        comment="ONE_TIME, PER_RENEWAL, PER_YEAR, EVERY_N_YEARS"
    )
    frequency_months = Column(
        Integer,
        nullable=True,
        comment="How often required in months (for recurring requirements)"
    )
    frequency_description = Column(
        String(100),
        nullable=True,
        comment="Human-readable frequency (e.g., 'Every 2 years')"
    )

    # Conditional requirements
    conditional = Column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether this requirement has conditions"
    )
    condition_type = Column(
        String(50),
        nullable=True,
        comment="Type of condition (DEA_REGISTRATION, SPECIALTY, PATIENT_AGE, etc.)"
    )
    condition_description = Column(
        Text,
        nullable=True,
        comment="Full description of conditions that trigger this requirement"
    )

    # New licensee requirements
    applies_to_new_licensees = Column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether this is a new licensee requirement"
    )
    new_licensee_timeframe = Column(
        Integer,
        nullable=True,
        comment="Months for new licensees to complete"
    )

    # Dates and legal references
    effective_date = Column(
        Date,
        nullable=True,
        comment="When requirement became effective"
    )
    statute_citation = Column(
        Text,
        nullable=True,
        comment="Legal reference"
    )

    # Edge cases
    notes = Column(
        Text,
        nullable=True,
        comment="Additional details, exceptions, and edge cases"
    )

    # Metadata
    requirement_metadata = Column(
        JSONB,
        nullable=True,
        comment="Extensible metadata"
    )

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    base_requirement = relationship("StateCMEBaseRequirement", back_populates="content_requirements")

    # Constraints and indexes
    __table_args__ = (
        CheckConstraint(
            "requirement_type IN ('ONE_TIME', 'PER_RENEWAL', 'PER_YEAR', 'EVERY_N_YEARS')",
            name='ck_requirement_type'
        ),
        CheckConstraint(
            'hours_required > 0',
            name='ck_hours_positive'
        ),
        Index('idx_content_state_code', 'state_code'),
        Index('idx_content_topic_category', 'topic_category'),
        Index('idx_content_provider_type', 'provider_type'),
        Index('idx_content_conditional', 'conditional'),
    )

    def __repr__(self) -> str:
        return f"<ContentSpecificCME(requirement_id={self.requirement_id}, topic={self.topic_category})>"

    def to_dict(self) -> dict:
        """Convert to dictionary for API responses and CSV export."""
        return {
            "id": str(self.id),
            "requirement_id": self.requirement_id,
            "state_code": self.state_code,
            "board_type": self.board_type,
            "provider_type": self.provider_type,
            "topic_category": self.topic_category,
            "topic_subcategory": self.topic_subcategory,
            "hours_required": float(self.hours_required),
            "requirement_type": self.requirement_type,
            "frequency_months": self.frequency_months,
            "frequency_description": self.frequency_description,
            "conditional": self.conditional,
            "condition_type": self.condition_type,
            "condition_description": self.condition_description,
            "applies_to_new_licensees": self.applies_to_new_licensees,
            "new_licensee_timeframe": self.new_licensee_timeframe,
            "effective_date": self.effective_date.isoformat() if self.effective_date else None,
            "statute_citation": self.statute_citation,
            "notes": self.notes,
            "metadata": self.metadata,
        }


class ExemptionEquivalent(Base):
    """
    CME exemptions and equivalents (board certification, MOC, etc.).

    Tracks alternative ways to satisfy CME requirements, such as board
    certification, maintenance of certification (MOC), residency training,
    volunteer service, etc.

    Attributes:
        id: Primary key (UUID)
        exemption_id: Unique identifier (e.g., "AL-EQUIV-ABMS-001")
        state_code: Foreign key to state_cme_base_requirements
        board_type: MEDICAL, OSTEOPATHIC, or COMBINED
        exemption_type: Type of exemption
        exemption_category: Broader category
        description: What qualifies for exemption
        credit_hours_granted: Hours credited (or NULL if full exemption)
        full_exemption: Whether this exempts all requirements
        conditions: Requirements to qualify
        documentation_required: What must be submitted
        board_organizations: Recognized boards (e.g., ABMS, AOA, RCPSC)
        statute_citation: Legal reference
        notes: Additional details
    """

    __tablename__ = "exemptions_equivalents"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Unique identifier
    exemption_id = Column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique identifier (e.g., AL-EQUIV-ABMS-001)"
    )

    # Foreign key to base requirement
    state_code = Column(
        String(10),
        ForeignKey("state_cme_base_requirements.state_code", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Links to state base requirements"
    )

    # Board type
    board_type = Column(
        String(20),
        nullable=False,
        comment="MEDICAL, OSTEOPATHIC, or COMBINED"
    )

    # Exemption classification
    exemption_type = Column(
        String(50),
        nullable=False,
        index=True,
        comment="BOARD_CERTIFICATION, RESIDENCY_TRAINING, MOC_PARTICIPATION, etc."
    )
    exemption_category = Column(
        String(50),
        nullable=False,
        comment="SPECIALTY_BOARD, TRAINING, SERVICE, etc."
    )

    # Description
    description = Column(
        Text,
        nullable=False,
        comment="What qualifies for this exemption"
    )

    # Credit granted
    credit_hours_granted = Column(
        Integer,
        nullable=True,
        comment="Hours credited (NULL if full exemption)"
    )
    full_exemption = Column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether this exempts all CME requirements"
    )

    # Conditions
    conditions = Column(
        Text,
        nullable=True,
        comment="Requirements to qualify for exemption"
    )
    documentation_required = Column(
        Text,
        nullable=True,
        comment="What must be submitted to board"
    )

    # Recognized boards/organizations
    board_organizations = Column(
        String(200),
        nullable=True,
        comment="Recognized boards (e.g., 'ABMS, AOA, RCPSC')"
    )

    # Legal reference
    statute_citation = Column(
        Text,
        nullable=True,
        comment="Legal reference"
    )

    # Edge cases
    notes = Column(
        Text,
        nullable=True,
        comment="Additional details and exceptions"
    )

    # Metadata
    requirement_metadata = Column(
        JSONB,
        nullable=True,
        comment="Extensible metadata"
    )

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    base_requirement = relationship("StateCMEBaseRequirement", back_populates="exemptions")

    # Constraints and indexes
    __table_args__ = (
        Index('idx_exemption_state_code', 'state_code'),
        Index('idx_exemption_type', 'exemption_type'),
    )

    def __repr__(self) -> str:
        return f"<ExemptionEquivalent(exemption_id={self.exemption_id}, type={self.exemption_type})>"

    def to_dict(self) -> dict:
        """Convert to dictionary for API responses and CSV export."""
        return {
            "id": str(self.id),
            "exemption_id": self.exemption_id,
            "state_code": self.state_code,
            "board_type": self.board_type,
            "exemption_type": self.exemption_type,
            "exemption_category": self.exemption_category,
            "description": self.description,
            "credit_hours_granted": self.credit_hours_granted,
            "full_exemption": self.full_exemption,
            "conditions": self.conditions,
            "documentation_required": self.documentation_required,
            "board_organizations": self.board_organizations,
            "statute_citation": self.statute_citation,
            "notes": self.notes,
            "metadata": self.metadata,
        }


class SpecialPopulationRequirement(Base):
    """
    Special population-based CME requirements (geriatrics, specialty-specific).

    Tracks conditional CME requirements based on specialty, patient demographics,
    or practice type. For example, California requires certain physicians with
    >25% geriatric patients to complete geriatric medicine CME.

    Attributes:
        id: Primary key (UUID)
        requirement_id: Unique identifier
        state_code: Foreign key to state_cme_base_requirements
        provider_type: MD, DO, or BOTH
        specialty_type: Specialty affected (or NULL if population-based)
        population_criteria: Population definition (e.g., "25% of patients ≥65")
        hours_required: Additional hours (or NULL if percentage-based)
        percentage_of_total: Percentage of total CME (or NULL if fixed hours)
        topic_area: Subject matter required
        statute_citation: Legal reference
        notes: Additional details
    """

    __tablename__ = "special_population_requirements"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Unique identifier
    requirement_id = Column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique identifier"
    )

    # Foreign key to base requirement
    state_code = Column(
        String(10),
        ForeignKey("state_cme_base_requirements.state_code", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Links to state base requirements"
    )

    # Provider type
    provider_type = Column(
        String(10),
        nullable=False,
        comment="MD, DO, or BOTH"
    )

    # Specialty/population criteria
    specialty_type = Column(
        String(100),
        nullable=True,
        comment="Specialty affected (e.g., 'General Internal Medicine, Family Practice')"
    )
    population_criteria = Column(
        String(200),
        nullable=True,
        comment="Population definition (e.g., '25% of patients ≥65 years')"
    )

    # Hour requirements
    hours_required = Column(
        Decimal(4, 2),
        nullable=True,
        comment="Additional hours required (NULL if percentage-based)"
    )
    percentage_of_total = Column(
        Decimal(5, 2),
        nullable=True,
        comment="Percentage of total CME (NULL if fixed hours)"
    )

    # Topic area
    topic_area = Column(
        String(100),
        nullable=False,
        comment="Subject matter required (e.g., 'Geriatric Medicine')"
    )

    # Legal reference
    statute_citation = Column(
        Text,
        nullable=True,
        comment="Legal reference"
    )

    # Edge cases
    notes = Column(
        Text,
        nullable=True,
        comment="Additional details and exceptions"
    )

    # Metadata
    requirement_metadata = Column(
        JSONB,
        nullable=True,
        comment="Extensible metadata"
    )

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    base_requirement = relationship("StateCMEBaseRequirement", back_populates="special_requirements")

    # Constraints and indexes
    __table_args__ = (
        Index('idx_special_state_code', 'state_code'),
        Index('idx_special_specialty', 'specialty_type'),
    )

    def __repr__(self) -> str:
        return f"<SpecialPopulationRequirement(requirement_id={self.requirement_id}, topic={self.topic_area})>"

    def to_dict(self) -> dict:
        """Convert to dictionary for API responses and CSV export."""
        return {
            "id": str(self.id),
            "requirement_id": self.requirement_id,
            "state_code": self.state_code,
            "provider_type": self.provider_type,
            "specialty_type": self.specialty_type,
            "population_criteria": self.population_criteria,
            "hours_required": float(self.hours_required) if self.hours_required else None,
            "percentage_of_total": float(self.percentage_of_total) if self.percentage_of_total else None,
            "topic_area": self.topic_area,
            "statute_citation": self.statute_citation,
            "notes": self.notes,
            "metadata": self.metadata,
        }


class StateBoardContact(Base):
    """
    State medical board contact information.

    Reference data for state medical boards, including contact information
    and links to official guidance on CME requirements.

    Attributes:
        id: Primary key (UUID)
        state_code: Unique state/territory code
        board_name: Official board name
        board_abbreviation: Common abbreviation
        website_url: Official website
        cme_guidance_url: CME-specific page
        contact_email: Contact email
        phone: Contact phone
        last_verified: When info was last verified
        notes: Additional information
    """

    __tablename__ = "state_board_contacts"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # State code (unique)
    state_code = Column(
        String(10),
        nullable=False,
        unique=True,
        index=True,
        comment="State/territory code (links to base requirements)"
    )

    # Board information
    board_name = Column(
        String(200),
        nullable=False,
        comment="Official board name"
    )
    board_abbreviation = Column(
        String(20),
        nullable=True,
        comment="Common abbreviation (e.g., 'ALBME')"
    )

    # Contact information
    website_url = Column(
        String(500),
        nullable=True,
        comment="Official website URL"
    )
    cme_guidance_url = Column(
        String(500),
        nullable=True,
        comment="CME-specific guidance page URL"
    )
    contact_email = Column(
        String(100),
        nullable=True,
        comment="Contact email"
    )
    phone = Column(
        String(20),
        nullable=True,
        comment="Contact phone"
    )

    # Verification
    last_verified = Column(
        Date,
        nullable=False,
        default=datetime.utcnow,
        comment="When contact info was last verified"
    )

    # Additional info
    notes = Column(
        Text,
        nullable=True,
        comment="Additional information"
    )

    # Metadata
    requirement_metadata = Column(
        JSONB,
        nullable=True,
        comment="Extensible metadata"
    )

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Constraints and indexes
    __table_args__ = (
        Index('idx_board_state_code', 'state_code'),
    )

    def __repr__(self) -> str:
        return f"<StateBoardContact(state_code={self.state_code}, board={self.board_name})>"

    def to_dict(self) -> dict:
        """Convert to dictionary for API responses and CSV export."""
        return {
            "id": str(self.id),
            "state_code": self.state_code,
            "board_name": self.board_name,
            "board_abbreviation": self.board_abbreviation,
            "website_url": self.website_url,
            "cme_guidance_url": self.cme_guidance_url,
            "contact_email": self.contact_email,
            "phone": self.phone,
            "last_verified": self.last_verified.isoformat() if self.last_verified else None,
            "notes": self.notes,
            "metadata": self.metadata,
        }
