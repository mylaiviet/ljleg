"""
Populate CME Requirements Database

This script populates the database with comprehensive CME requirements data
from all 50 states + territories (67 medical boards total).

Usage:
    python -m app.scripts.populate_cme_data

Author: Claude Code
"""

import sys
import uuid
import logging
from pathlib import Path
from datetime import date
from decimal import Decimal

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Disable SQLAlchemy logging to avoid Windows encoding issues
logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)

from app.core.database import SessionLocal
from app.models.cme_requirements import (
    StateCMEBaseRequirement,
    ContentSpecificCME,
    ExemptionEquivalent,
    SpecialPopulationRequirement,
    StateBoardContact
)
from app.scripts.cme_data_comprehensive import get_all_state_requirements, get_state_board_contacts


def populate_state_requirements(db):
    """Populate state CME requirements."""
    print("="*70)
    print("POPULATING STATE CME REQUIREMENTS")
    print("="*70)

    states_data = get_all_state_requirements()
    print(f"\nProcessing {len(states_data)} state/board combinations...\n")

    for state_data in states_data:
        try:
            # Check if already exists
            existing = db.query(StateCMEBaseRequirement).filter_by(
                state_code=state_data['state_code']
            ).first()

            if existing:
                print(f"  [SKIP] Skipping {state_data['state_name']} ({state_data['state_code']}) - already exists")
                continue

            # Create base requirement
            base_req = StateCMEBaseRequirement(
                id=uuid.uuid4(),
                state_code=state_data['state_code'],
                state_name=state_data['state_name'],
                board_type=state_data['board_type'],
                provider_type=state_data['provider_type'],
                substantial_cme_required=state_data['substantial_cme_required'],
                cme_equivalent_accepted=state_data['cme_equivalent_accepted'],
                total_hours_required=state_data.get('total_hours_required'),
                renewal_period_months=state_data['renewal_period_months'],
                hours_per_year_equivalent=(
                    Decimal(state_data['total_hours_required']) / Decimal(state_data['renewal_period_months'] / 12)
                    if state_data.get('total_hours_required') else None
                ),
                min_category1_hours=state_data.get('min_category1_hours'),
                category1_percentage=state_data.get('category1_percentage'),
                max_category2_hours=state_data.get('max_category2_hours'),
                rollover_allowed=state_data.get('rollover_allowed', False),
                max_rollover_hours=state_data.get('max_rollover_hours'),
                accreditation_required=state_data.get('accreditation_required'),
                effective_date=state_data.get('effective_date'),
                last_updated=date.today(),
                statute_citation=state_data.get('statute_citation'),
                board_guidance_url=state_data.get('board_guidance_url'),
                notes=state_data.get('notes'),
            )

            db.add(base_req)
            print(f"  [OK] Added base requirement: {state_data['state_name']} ({state_data['state_code']})")

            # Create content-specific requirements
            content_count = 0
            for idx, content_req in enumerate(state_data.get('content_requirements', []), 1):
                content_cme = ContentSpecificCME(
                    id=uuid.uuid4(),
                    requirement_id=f"{state_data['state_code']}-{content_req['topic_category']}-{idx:03d}",
                    state_code=state_data['state_code'],
                    board_type=state_data['board_type'],
                    provider_type=state_data['provider_type'],
                    topic_category=content_req['topic_category'],
                    topic_subcategory=content_req.get('topic_subcategory'),
                    hours_required=content_req['hours_required'],
                    requirement_type=content_req['requirement_type'],
                    frequency_months=content_req.get('frequency_months'),
                    frequency_description=content_req.get('frequency_description'),
                    conditional=content_req.get('conditional', False),
                    condition_type=content_req.get('condition_type'),
                    condition_description=content_req.get('condition_description'),
                    applies_to_new_licensees=content_req.get('applies_to_new_licensees', False),
                    new_licensee_timeframe=content_req.get('new_licensee_timeframe'),
                    effective_date=content_req.get('effective_date'),
                    statute_citation=content_req.get('statute_citation'),
                    notes=content_req.get('notes'),
                )
                db.add(content_cme)
                content_count += 1

            if content_count > 0:
                print(f"    [OK] Added {content_count} content-specific requirement(s)")

            # Create exemptions
            exemption_count = 0
            for idx, exemption in enumerate(state_data.get('exemptions', []), 1):
                exemption_obj = ExemptionEquivalent(
                    id=uuid.uuid4(),
                    exemption_id=f"{state_data['state_code']}-EQUIV-{idx:03d}",
                    state_code=state_data['state_code'],
                    board_type=state_data['board_type'],
                    exemption_type=exemption['exemption_type'],
                    exemption_category=exemption['exemption_category'],
                    description=exemption['description'],
                    credit_hours_granted=exemption.get('credit_hours_granted'),
                    full_exemption=exemption.get('full_exemption', False),
                    conditions=exemption.get('conditions'),
                    documentation_required=exemption.get('documentation_required'),
                    board_organizations=exemption.get('board_organizations'),
                    statute_citation=exemption.get('statute_citation'),
                )
                db.add(exemption_obj)
                exemption_count += 1

            if exemption_count > 0:
                print(f"    [OK] Added {exemption_count} exemption(s)/equivalent(s)")

            # Create special population requirements
            special_count = 0
            for idx, special_req in enumerate(state_data.get('special_requirements', []), 1):
                special_obj = SpecialPopulationRequirement(
                    id=uuid.uuid4(),
                    requirement_id=f"{state_data['state_code']}-SPECIAL-{idx:03d}",
                    state_code=state_data['state_code'],
                    provider_type=state_data['provider_type'],
                    specialty_type=special_req.get('specialty_type'),
                    population_criteria=special_req.get('population_criteria'),
                    hours_required=special_req.get('hours_required'),
                    percentage_of_total=special_req.get('percentage_of_total'),
                    topic_area=special_req['topic_area'],
                    statute_citation=special_req.get('statute_citation'),
                    notes=special_req.get('notes'),
                )
                db.add(special_obj)
                special_count += 1

            if special_count > 0:
                print(f"    [OK] Added {special_count} special population requirement(s)")

            db.commit()
            print(f"  [OK] Committed all data for {state_data['state_name']}\n")

        except Exception as e:
            print(f"  [ERROR] Error processing {state_data['state_name']}: {e}")
            db.rollback()
            raise

    print(f"\n{'='*70}")
    print(f"[SUCCESS] Successfully populated {len(states_data)} state/board combinations")
    print(f"{'='*70}\n")


def populate_board_contacts(db):
    """Populate state board contact information."""
    print("="*70)
    print("POPULATING STATE BOARD CONTACTS")
    print("="*70)

    contacts_data = get_state_board_contacts()
    print(f"\nProcessing {len(contacts_data)} board contact records...\n")

    for contact_data in contacts_data:
        try:
            # Check if already exists
            existing = db.query(StateBoardContact).filter_by(
                state_code=contact_data['state_code']
            ).first()

            if existing:
                print(f"  [SKIP] Skipping {contact_data['state_code']} - already exists")
                continue

            contact = StateBoardContact(
                id=uuid.uuid4(),
                state_code=contact_data['state_code'],
                board_name=contact_data['board_name'],
                board_abbreviation=contact_data.get('board_abbreviation'),
                website_url=contact_data.get('website_url'),
                cme_guidance_url=contact_data.get('cme_guidance_url'),
                contact_email=contact_data.get('contact_email'),
                phone=contact_data.get('phone'),
                last_verified=contact_data.get('last_verified', date.today()),
                notes=contact_data.get('notes'),
            )

            db.add(contact)
            print(f"  [OK] Added contact: {contact_data['board_name']}")

        except Exception as e:
            print(f"  [ERROR] Error processing contact for {contact_data['state_code']}: {e}")
            db.rollback()
            raise

    db.commit()
    print(f"\n{'='*70}")
    print(f"[SUCCESS] Successfully populated {len(contacts_data)} board contacts")
    print(f"{'='*70}\n")


def main():
    """Main entry point."""
    print("\n" + "="*70)
    print("CME REQUIREMENTS DATABASE POPULATION")
    print("="*70)
    print("\nThis script will populate the database with comprehensive CME")
    print("requirements data from the FSMB document.\n")

    # Create database session
    db = SessionLocal()

    try:
        # Populate state requirements
        populate_state_requirements(db)

        # Populate board contacts
        populate_board_contacts(db)

        # Summary statistics
        print("\n" + "="*70)
        print("DATABASE POPULATION SUMMARY")
        print("="*70)

        base_count = db.query(StateCMEBaseRequirement).count()
        content_count = db.query(ContentSpecificCME).count()
        exemption_count = db.query(ExemptionEquivalent).count()
        special_count = db.query(SpecialPopulationRequirement).count()
        contact_count = db.query(StateBoardContact).count()

        print(f"\nRecords created:")
        print(f"  - State base requirements:      {base_count:>4}")
        print(f"  - Content-specific requirements: {content_count:>4}")
        print(f"  - Exemptions/equivalents:        {exemption_count:>4}")
        print(f"  - Special population requirements: {special_count:>4}")
        print(f"  - Board contacts:                {contact_count:>4}")
        print(f"  {'-'*35}")
        print(f"  TOTAL:                           {base_count + content_count + exemption_count + special_count + contact_count:>4}")

        print("\n" + "="*70)
        print("[SUCCESS] CME REQUIREMENTS DATA POPULATION COMPLETE")
        print("="*70 + "\n")

    except Exception as e:
        print(f"\n[FATAL ERROR] Fatal error: {e}")
        raise
    finally:
        db.close()


if __name__ == '__main__':
    main()
