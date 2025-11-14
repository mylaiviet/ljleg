"""
Compliance scenario seed data for CredentialMate testing.

This module provides test users with specific compliance states:
- Compliant: All CME requirements met, licenses valid >90 days
- At-Risk: Licenses valid but CME incomplete OR licenses expiring soon
- Non-Compliant: Licenses expiring soon AND CME incomplete
- Expired: Licenses already expired

Author: Claude Code (completing Codex task SEED-002)
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import json
import uuid
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_REQUIREMENTS_PATH = (
    REPO_ROOT / "seed_data" / "state_requirements" / "cme_requirements.json"
)

UUID_NAMESPACE = uuid.UUID("c0411ab3-5c34-4310-b5ee-d4eaf0154ee0")
TODAY = date.today()


def _load_state_requirements() -> Dict[str, Dict[str, object]]:
    """Load state CME requirements."""
    if STATE_REQUIREMENTS_PATH.exists():
        return json.loads(STATE_REQUIREMENTS_PATH.read_text())
    return {}


STATE_REQUIREMENTS = _load_state_requirements()


# ===== Compliance Scenario Users =====

COMPLIANCE_SCENARIO_USERS: List[Dict[str, object]] = [
    # ===== DEMO USER - Perfect Compliance =====
    {
        "slug": "demo-user",
        "first_name": "Demo",
        "last_name": "User",
        "email": "demo@credentialmate.com",
        "role": "provider",
        "specialty": "Internal Medicine",
        "primary_institution": "Demo Healthcare Center",
        "home_state": "CA",
        "is_verified": True,
        "scenario": "perfect_demo",
        "description": "Perfect compliance across all states - demo user for presentations"
    },

    # ===== COMPLIANT USERS =====
    {
        "slug": "alex-compliant",
        "first_name": "Alex",
        "last_name": "Compliant",
        "email": "alex.compliant@example.com",
        "role": "provider",
        "specialty": "Family Medicine",
        "primary_institution": "Compliant Medical Group",
        "home_state": "CA",
        "is_verified": True,
        "scenario": "fully_compliant",
        "description": "All CME complete, licenses valid >1 year"
    },
    {
        "slug": "sarah-green",
        "first_name": "Sarah",
        "last_name": "Green",
        "email": "sarah.green@example.com",
        "role": "provider",
        "specialty": "Pediatrics",
        "primary_institution": "Green Pediatric Associates",
        "home_state": "NY",
        "is_verified": True,
        "scenario": "compliant_multi_state",
        "description": "Compliant in multiple states (NY, NJ, CT)"
    },

    # ===== AT-RISK USERS =====
    {
        "slug": "jamie-yellow",
        "first_name": "Jamie",
        "last_name": "Yellow",
        "email": "jamie.yellow@example.com",
        "role": "provider",
        "specialty": "Emergency Medicine",
        "primary_institution": "Yellow Emergency Group",
        "home_state": "TX",
        "is_verified": True,
        "scenario": "at_risk_expiring_soon",
        "description": "License expiring in 60 days, CME complete"
    },
    {
        "slug": "morgan-partial",
        "first_name": "Morgan",
        "last_name": "Partial",
        "email": "morgan.partial@example.com",
        "role": "provider",
        "specialty": "Psychiatry",
        "primary_institution": "Partial Compliance Clinic",
        "home_state": "FL",
        "is_verified": True,
        "scenario": "at_risk_partial_cme",
        "description": "License valid >1 year but CME only 75% complete"
    },

    # ===== NON-COMPLIANT USERS =====
    {
        "slug": "riley-red",
        "first_name": "Riley",
        "last_name": "Red",
        "email": "riley.red@example.com",
        "role": "provider",
        "specialty": "Cardiology",
        "primary_institution": "Red Alert Medical",
        "home_state": "TX",
        "is_verified": True,
        "scenario": "non_compliant_urgent",
        "description": "License expires in 30 days, CME only 40% complete - URGENT"
    },
    {
        "slug": "casey-critical",
        "first_name": "Casey",
        "last_name": "Critical",
        "email": "casey.critical@example.com",
        "role": "provider",
        "specialty": "Surgery",
        "primary_institution": "Critical Care Surgical",
        "home_state": "CA",
        "is_verified": True,
        "scenario": "non_compliant_critical",
        "description": "License expires in 15 days, CME only 20% complete - CRITICAL"
    },

    # ===== EXPIRED USERS =====
    {
        "slug": "taylor-expired",
        "first_name": "Taylor",
        "last_name": "Expired",
        "email": "taylor.expired@example.com",
        "role": "provider",
        "specialty": "Neurology",
        "primary_institution": "Expired Neurology Associates",
        "home_state": "NY",
        "is_verified": True,
        "scenario": "expired_license",
        "description": "License expired 30 days ago - needs immediate renewal"
    },
]


# ===== License Generation Functions =====

def generate_compliance_licenses(user_data: Dict, counter: int) -> List[Dict]:
    """Generate licenses based on compliance scenario."""
    scenario = user_data.get("scenario", "default")
    home_state = user_data["home_state"]
    user_id = str(uuid.uuid5(UUID_NAMESPACE, user_data["slug"]))

    licenses = []

    if scenario == "perfect_demo":
        # Demo user: CA, TX, NY licenses - all perfect
        for state in ["CA", "TX", "NY"]:
            licenses.append({
                "state": state,
                "license_type": "MD",
                "issue_date": TODAY - timedelta(days=365),
                "expiration_date": TODAY + timedelta(days=500),  # 16 months out
                "status": "active",
                "renewal_cycle_months": 24
            })

    elif scenario == "fully_compliant":
        # CA license, expires in 400 days
        licenses.append({
            "state": home_state,
            "license_type": "MD",
            "issue_date": TODAY - timedelta(days=330),
            "expiration_date": TODAY + timedelta(days=400),
            "status": "active",
            "renewal_cycle_months": 24
        })

    elif scenario == "compliant_multi_state":
        # NY, NJ, CT licenses - all compliant
        for state in ["NY", "NJ", "CT"]:
            licenses.append({
                "state": state,
                "license_type": "MD",
                "issue_date": TODAY - timedelta(days=300),
                "expiration_date": TODAY + timedelta(days=450),
                "status": "active",
                "renewal_cycle_months": 24
            })

    elif scenario == "at_risk_expiring_soon":
        # TX license, expires in 60 days
        licenses.append({
            "state": home_state,
            "license_type": "MD",
            "issue_date": TODAY - timedelta(days=670),
            "expiration_date": TODAY + timedelta(days=60),
            "status": "active",
            "renewal_cycle_months": 24
        })

    elif scenario == "at_risk_partial_cme":
        # FL license, expires in 400 days but CME incomplete
        licenses.append({
            "state": home_state,
            "license_type": "MD",
            "issue_date": TODAY - timedelta(days=300),
            "expiration_date": TODAY + timedelta(days=400),
            "status": "active",
            "renewal_cycle_months": 24
        })

    elif scenario == "non_compliant_urgent":
        # TX license, expires in 30 days
        licenses.append({
            "state": home_state,
            "license_type": "MD",
            "issue_date": TODAY - timedelta(days=700),
            "expiration_date": TODAY + timedelta(days=30),
            "status": "active",
            "renewal_cycle_months": 24
        })

    elif scenario == "non_compliant_critical":
        # CA license, expires in 15 days
        licenses.append({
            "state": home_state,
            "license_type": "MD",
            "issue_date": TODAY - timedelta(days=715),
            "expiration_date": TODAY + timedelta(days=15),
            "status": "active",
            "renewal_cycle_months": 24
        })

    elif scenario == "expired_license":
        # NY license, expired 30 days ago
        licenses.append({
            "state": home_state,
            "license_type": "MD",
            "issue_date": TODAY - timedelta(days=760),
            "expiration_date": TODAY - timedelta(days=30),
            "status": "expired",
            "renewal_cycle_months": 24
        })

    # Add license_number to each
    for i, lic in enumerate(licenses):
        lic["license_number"] = f"{lic['state']}{counter:06d}{i:02d}"
        lic["user_id"] = user_id

    return licenses


def generate_compliance_cme_activities(user_data: Dict, licenses: List[Dict]) -> List[Dict]:
    """Generate CME activities based on compliance scenario."""
    scenario = user_data.get("scenario", "default")
    user_id = str(uuid.uuid5(UUID_NAMESPACE, user_data["slug"]))

    activities = []

    for license in licenses:
        state = license["state"]
        state_req = STATE_REQUIREMENTS.get(state, {})
        total_required = state_req.get("total_cme_hours_required", 50)

        if scenario == "perfect_demo":
            # 100% complete + extra
            activities.extend(_generate_activities(user_id, state, total_required * 1.2, "Complete"))

        elif scenario == "fully_compliant":
            # 100% complete
            activities.extend(_generate_activities(user_id, state, total_required, "Complete"))

        elif scenario == "compliant_multi_state":
            # 100% complete for all states
            activities.extend(_generate_activities(user_id, state, total_required, "Complete"))

        elif scenario == "at_risk_expiring_soon":
            # 100% complete (but license expiring)
            activities.extend(_generate_activities(user_id, state, total_required, "Complete"))

        elif scenario == "at_risk_partial_cme":
            # 75% complete
            activities.extend(_generate_activities(user_id, state, total_required * 0.75, "Partial"))

        elif scenario == "non_compliant_urgent":
            # 40% complete
            activities.extend(_generate_activities(user_id, state, total_required * 0.4, "Incomplete"))

        elif scenario == "non_compliant_critical":
            # 20% complete
            activities.extend(_generate_activities(user_id, state, total_required * 0.2, "Critical"))

        elif scenario == "expired_license":
            # 60% complete (never finished)
            activities.extend(_generate_activities(user_id, state, total_required * 0.6, "Never Finished"))

    return activities


def _generate_activities(user_id: str, state: str, total_credits: float, status: str) -> List[Dict]:
    """Generate CME activities to reach a target credit amount."""
    activities = []
    remaining = total_credits
    activity_count = 0

    # Get state categories if available
    state_req = STATE_REQUIREMENTS.get(state, {})
    categories = state_req.get("categories", {})

    # Mandatory categories first
    mandatory_cats = [(name, info) for name, info in categories.items()
                     if isinstance(info, dict) and info.get("mandatory", False)]

    for cat_name, cat_info in mandatory_cats:
        cat_required = cat_info.get("hours_required", 0)
        if remaining > 0 and cat_required > 0:
            # Give credits for this category
            credits_to_give = min(cat_required, remaining)
            activities.append({
                "user_id": user_id,
                "title": f"{cat_name} Course - {state}",
                "provider": "AMA" if cat_name != "General CME" else "ACCME",
                "activity_type": "Course",
                "category": cat_name,
                "credits": credits_to_give,
                "completion_date": TODAY - timedelta(days=30 * (activity_count + 1)),
                "state": state,
                "notes": f"{status} - Mandatory category"
            })
            remaining -= credits_to_give
            activity_count += 1

    # Fill remaining with general CME
    while remaining > 5:
        credits = min(10, remaining)
        activities.append({
            "user_id": user_id,
            "title": f"General CME Activity {activity_count + 1} - {state}",
            "provider": "ACCME",
            "activity_type": "Conference" if activity_count % 2 == 0 else "Course",
            "category": "General CME",
            "credits": credits,
            "completion_date": TODAY - timedelta(days=20 * (activity_count + 1)),
            "state": state,
            "notes": status
        })
        remaining -= credits
        activity_count += 1

    # Add any final small amount
    if remaining > 0:
        activities.append({
            "user_id": user_id,
            "title": f"Additional CME - {state}",
            "provider": "State Medical Association",
            "activity_type": "Self-Study",
            "category": "General CME",
            "credits": remaining,
            "completion_date": TODAY - timedelta(days=10),
            "state": state,
            "notes": status
        })

    return activities


# ===== Export Functions =====

def generate_all_compliance_data() -> Dict[str, List[Dict]]:
    """Generate all compliance scenario data."""
    all_users = []
    all_licenses = []
    all_activities = []

    for counter, user_profile in enumerate(COMPLIANCE_SCENARIO_USERS, start=5000):
        # Generate user
        user_id = str(uuid.uuid5(UUID_NAMESPACE, user_profile["slug"]))
        npi = f"15{counter:08d}"  # Simple NPI for test users

        user = {
            "id": user_id,
            "npi": npi,
            "email": user_profile["email"],
            "password": "TestPass123!",
            "first_name": user_profile["first_name"],
            "last_name": user_profile["last_name"],
            "role": user_profile["role"],
            "is_active": True,
            "is_verified": user_profile.get("is_verified", True),
            "user_metadata": {
                "home_state": user_profile["home_state"],
                "primary_institution": user_profile["primary_institution"],
                "specialty": user_profile["specialty"],
                "compliance_scenario": user_profile.get("scenario", "unknown"),
                "scenario_description": user_profile.get("description", "")
            }
        }
        all_users.append(user)

        # Generate licenses
        licenses = generate_compliance_licenses(user_profile, counter)
        all_licenses.extend(licenses)

        # Generate CME activities
        activities = generate_compliance_cme_activities(user_profile, licenses)
        all_activities.extend(activities)

    return {
        "users": all_users,
        "licenses": all_licenses,
        "cme_activities": all_activities
    }


if __name__ == "__main__":
    data = generate_all_compliance_data()

    print(f"\nGenerated Compliance Scenario Data:")
    print(f"  Users: {len(data['users'])}")
    print(f"  Licenses: {len(data['licenses'])}")
    print(f"  CME Activities: {len(data['cme_activities'])}")

    print(f"\nScenarios:")
    for user in data['users']:
        scenario = user['user_metadata'].get('compliance_scenario', 'unknown')
        desc = user['user_metadata'].get('scenario_description', '')
        print(f"  - {user['email']}: {scenario}")
        print(f"    {desc}")
