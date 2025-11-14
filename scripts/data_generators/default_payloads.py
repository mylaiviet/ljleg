"""
Deterministic seed payloads for CredentialMate development and testing.

The datasets in this module cover:
- 14 sample users (providers and admins) with realistic NPIs
- 42 medical licenses distributed across high-priority states
- 126 CME activities aligned to state requirements and provider specialties

All identifiers are derived from a stable UUID namespace so repeated runs
produce identical results. CME requirements are loaded from
`seed_data/state_requirements/cme_requirements.json` to keep renewal cycles
and metadata in sync with the latest research.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import calendar
import json
import uuid
from typing import Dict, Iterable, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_REQUIREMENTS_PATH = (
    REPO_ROOT / "seed_data" / "state_requirements" / "cme_requirements.json"
)

UUID_NAMESPACE = uuid.UUID("f3d9c2d4-4fb7-4f5d-9bf3-0e3205f66f3b")
REFERENCE_DATE = date(2025, 11, 1)


def _load_state_requirements() -> Dict[str, Dict[str, object]]:
    if STATE_REQUIREMENTS_PATH.exists():
        return json.loads(STATE_REQUIREMENTS_PATH.read_text())
    return {}


STATE_REQUIREMENTS = _load_state_requirements()


def _add_months(base: date, months: int) -> date:
    """Add months to a date without using external dependencies."""
    year = base.year + (base.month - 1 + months) // 12
    month = (base.month - 1 + months) % 12 + 1
    day = min(base.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _npi_check_digit(base_nine_digits: str) -> str:
    """Compute the NPI check digit using the Luhn algorithm with 80840 prefix."""
    prefix = "80840"
    digits = [int(x) for x in prefix + base_nine_digits]
    total = 0
    reverse = list(reversed(digits))
    for idx, value in enumerate(reverse, start=1):
        if idx % 2 == 0:
            doubled = value * 2
            total += doubled // 10 + doubled % 10
        else:
            total += value
    check_digit = (10 - (total % 10)) % 10
    return str(check_digit)


def _generate_npi(counter: int) -> str:
    """Return a 10-digit NPI beginning with 1-3 and carrying a valid checksum."""
    base = 130000000 + counter * 37
    nine_digits = f"{base:09d}"
    check = _npi_check_digit(nine_digits)
    return nine_digits + check


USER_PROFILES: List[Dict[str, object]] = [
    {
        "slug": "lauren-chen",
        "first_name": "Lauren",
        "last_name": "Chen",
        "email": "lauren.chen@example.com",
        "role": "provider",
        "specialty": "Internal Medicine",
        "primary_institution": "Delightful Healthcare - San Francisco",
        "home_state": "CA",
        "is_verified": True,
    },
    {
        "slug": "david-ramirez",
        "first_name": "David",
        "last_name": "Ramirez",
        "email": "david.ramirez@example.com",
        "role": "provider",
        "specialty": "Cardiology",
        "primary_institution": "Austin Heart Institute",
        "home_state": "TX",
        "is_verified": True,
    },
    {
        "slug": "priya-patel",
        "first_name": "Priya",
        "last_name": "Patel",
        "email": "priya.patel@example.com",
        "role": "provider",
        "specialty": "Family Medicine (NP)",
        "primary_institution": "Evergreen Family Clinic",
        "home_state": "WA",
        "is_verified": True,
    },
    {
        "slug": "marcus-lee",
        "first_name": "Marcus",
        "last_name": "Lee",
        "email": "marcus.lee@example.com",
        "role": "provider",
        "specialty": "Emergency Medicine (DO)",
        "primary_institution": "New York Presbyterian Hospital",
        "home_state": "NY",
        "is_verified": False,
    },
    {
        "slug": "sophia-nguyen",
        "first_name": "Sophia",
        "last_name": "Nguyen",
        "email": "sophia.nguyen@example.com",
        "role": "provider",
        "specialty": "Pediatrics",
        "primary_institution": "Children's Healthcare of Atlanta",
        "home_state": "GA",
        "is_verified": True,
    },
    {
        "slug": "james-walker",
        "first_name": "James",
        "last_name": "Walker",
        "email": "james.walker@example.com",
        "role": "provider",
        "specialty": "General Surgery",
        "primary_institution": "Northwestern Memorial Hospital",
        "home_state": "IL",
        "is_verified": True,
    },
    {
        "slug": "isabella-rossi",
        "first_name": "Isabella",
        "last_name": "Rossi",
        "email": "isabella.rossi@example.com",
        "role": "provider",
        "specialty": "Neurology",
        "primary_institution": "Massachusetts General Hospital",
        "home_state": "MA",
        "is_verified": True,
    },
    {
        "slug": "mohamed-ali",
        "first_name": "Mohamed",
        "last_name": "Ali",
        "email": "mohamed.ali@example.com",
        "role": "provider",
        "specialty": "Psychiatry",
        "primary_institution": "Henry Ford Health System",
        "home_state": "MI",
        "is_verified": True,
    },
    {
        "slug": "elena-petrova",
        "first_name": "Elena",
        "last_name": "Petrova",
        "email": "elena.petrova@example.com",
        "role": "provider",
        "specialty": "Obstetrics & Gynecology",
        "primary_institution": "Virginia Commonwealth University Health",
        "home_state": "VA",
        "is_verified": True,
    },
    {
        "slug": "lucas-martinez",
        "first_name": "Lucas",
        "last_name": "Martinez",
        "email": "lucas.martinez@example.com",
        "role": "provider",
        "specialty": "Oncology (DO)",
        "primary_institution": "Mayo Clinic Arizona",
        "home_state": "AZ",
        "is_verified": True,
    },
    {
        "slug": "danielle-sanders",
        "first_name": "Danielle",
        "last_name": "Sanders",
        "email": "danielle.sanders@example.com",
        "role": "provider",
        "specialty": "Physician Assistant - Internal Medicine",
        "primary_institution": "Duke University Hospital",
        "home_state": "NC",
        "is_verified": True,
    },
    {
        "slug": "victoria-hughes",
        "first_name": "Victoria",
        "last_name": "Hughes",
        "email": "victoria.hughes@example.com",
        "role": "provider",
        "specialty": "Nurse Practitioner - Primary Care",
        "primary_institution": "Sanford Health Fargo",
        "home_state": "ND",
        "is_verified": True,
    },
    {
        "slug": "brian-thompson",
        "first_name": "Brian",
        "last_name": "Thompson",
        "email": "brian.thompson@example.com",
        "role": "admin",
        "department": "Credentialing Operations",
        "primary_institution": "Delightful Healthcare HQ",
        "home_state": "IL",
        "is_verified": True,
    },
    {
        "slug": "hannah-kim",
        "first_name": "Hannah",
        "last_name": "Kim",
        "email": "hannah.kim@example.com",
        "role": "admin",
        "department": "Regulatory Compliance",
        "primary_institution": "Delightful Healthcare HQ",
        "home_state": "CA",
        "is_verified": True,
    },
]


def _build_users() -> Tuple[List[Dict[str, object]], Dict[str, str]]:
    payloads: List[Dict[str, object]] = []
    slug_to_id: Dict[str, str] = {}
    for index, profile in enumerate(USER_PROFILES):
        slug = str(profile["slug"])
        user_id = str(uuid.uuid5(UUID_NAMESPACE, f"user:{slug}"))
        slug_to_id[slug] = user_id
        npi = _generate_npi(index)

        metadata = {
            "home_state": profile.get("home_state"),
            "primary_institution": profile.get("primary_institution"),
        }
        if profile["role"] == "provider":
            metadata["specialty"] = profile.get("specialty")
        else:
            metadata["department"] = profile.get("department")

        payloads.append(
            {
                "id": user_id,
                "npi": npi,
                "email": profile["email"],
                "password": "TestPass123!",
                "first_name": profile["first_name"],
                "last_name": profile["last_name"],
                "role": profile["role"],
                "is_active": True,
                "is_verified": profile.get("is_verified", True),
                "user_metadata": metadata,
            }
        )
    return payloads, slug_to_id


def _state_cycle_months(state: str, default_years: int = 2) -> int:
    record = STATE_REQUIREMENTS.get(state, {})
    years = int(record.get("renewal_cycle_years", default_years) or default_years)
    return years * 12


def _state_cme_hours(state: str, default_hours: int = 40) -> int:
    record = STATE_REQUIREMENTS.get(state, {})
    return int(record.get("total_cme_hours_required", default_hours) or default_hours)


def _state_grace_days(state: str, default_days: int = 45) -> int:
    record = STATE_REQUIREMENTS.get(state, {})
    return int(record.get("grace_period_days", default_days) or default_days)


def _format_license_number(state: str, sequence: int, license_type: str) -> str:
    if state == "CA":
        return f"A{700000 + sequence:06d}"
    if state == "NY":
        return f"{200000 + sequence:06d}"
    if state == "TX":
        prefix = "A" if license_type != "NP" else "N"
        return f"{prefix}{30000 + sequence:05d}"
    if state == "FL":
        return f"ME{450000 + sequence:06d}"
    if state == "IL":
        return f"036-{7000 + sequence:04d}"
    if state == "PA":
        return f"MD{500000 + sequence:06d}"
    if state == "OH":
        return f"35.{9000 + sequence:05d}"
    if state == "MI":
        return f"43{6000 + sequence:05d}"
    if state == "GA":
        return f"GA{40000 + sequence:05d}"
    if state == "NC":
        return f"NC{150000 + sequence:06d}"
    if state == "NJ":
        return f"25MA0{8000 + sequence:04d}"
    if state == "MA":
        return f"MA{330000 + sequence:06d}"
    if state == "AZ":
        prefix = "D" if license_type == "DO" else "A"
        return f"{prefix}{15000 + sequence:05d}"
    return f"{state}-{50000 + sequence:05d}"


LICENSE_BLUEPRINTS: List[Dict[str, object]] = [
    # Lauren Chen
    {
        "user_slug": "lauren-chen",
        "state": "CA",
        "license_type": "MD",
        "issue": (2021, 6, 15),
        "status": "active",
        "metadata": {
            "practice_setting": "Primary clinic license",
            "status_detail": "primary_license",
        },
    },
    {
        "user_slug": "lauren-chen",
        "state": "OR",
        "license_type": "MD",
        "issue": (2020, 3, 20),
        "status": "active",
        "metadata": {
            "practice_setting": "Telehealth coverage",
            "status_detail": "telehealth",
        },
    },
    {
        "user_slug": "lauren-chen",
        "state": "NV",
        "license_type": "MD",
        "issue": (2017, 5, 1),
        "status": "expired",
        "metadata": {
            "status_detail": "expired_2023",
            "reinstatement_steps": ["Submit CME log", "Pay renewal fee"],
        },
    },
    {
        "user_slug": "lauren-chen",
        "state": "HI",
        "license_type": "MD",
        "issue": (2022, 9, 12),
        "status": "active",
        "metadata": {
            "practice_setting": "Locum tenens assignment",
            "status_detail": "secondary",
        },
    },
    # David Ramirez
    {
        "user_slug": "david-ramirez",
        "state": "TX",
        "license_type": "MD",
        "issue": (2019, 4, 8),
        "status": "active",
        "metadata": {
            "status_detail": "expiring_soon",
            "credentialing_contact": "tx.board@example.com",
        },
    },
    {
        "user_slug": "david-ramirez",
        "state": "NM",
        "license_type": "MD",
        "issue": (2021, 2, 1),
        "status": "active",
        "metadata": {
            "practice_setting": "Rural outreach clinic",
        },
    },
    {
        "user_slug": "david-ramirez",
        "state": "CO",
        "license_type": "MD",
        "issue": (2020, 11, 10),
        "status": "suspended",
        "metadata": {
            "status_detail": "awaiting_documentation",
            "suspension_notice": "Pending CME audit response",
        },
    },
    {
        "user_slug": "david-ramirez",
        "state": "OK",
        "license_type": "MD",
        "issue": (2018, 7, 6),
        "status": "active",
        "metadata": {
            "practice_setting": "Telecardiology coverage",
        },
    },
    # Priya Patel
    {
        "user_slug": "priya-patel",
        "state": "WA",
        "license_type": "NP",
        "issue": (2022, 1, 4),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Family practice",
        },
    },
    {
        "user_slug": "priya-patel",
        "state": "OR",
        "license_type": "NP",
        "issue": (2021, 3, 18),
        "status": "inactive",
        "metadata": {
            "status_detail": "inactive_requested",
            "notes": "Temporarily inactive during parental leave",
        },
    },
    {
        "user_slug": "priya-patel",
        "state": "ID",
        "license_type": "NP",
        "issue": (2020, 5, 9),
        "status": "active",
        "metadata": {
            "practice_setting": "Rural primary care clinic",
        },
    },
    # Marcus Lee
    {
        "user_slug": "marcus-lee",
        "state": "NY",
        "license_type": "DO",
        "issue": (2021, 8, 22),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Level I trauma center",
        },
    },
    {
        "user_slug": "marcus-lee",
        "state": "NJ",
        "license_type": "DO",
        "issue": (2020, 2, 17),
        "status": "active",
        "metadata": {
            "practice_setting": "Cross-state tele-emergency consults",
        },
    },
    {
        "user_slug": "marcus-lee",
        "state": "PA",
        "license_type": "DO",
        "issue": (2016, 10, 5),
        "status": "expired",
        "metadata": {
            "status_detail": "expired_2022",
            "reinstatement_steps": ["Submit CME transcript", "Fingerprinting"],
        },
    },
    {
        "user_slug": "marcus-lee",
        "state": "CT",
        "license_type": "DO",
        "issue": (2023, 1, 11),
        "status": "active",
        "metadata": {
            "practice_setting": "Telehealth consult coverage",
        },
    },
    # Sophia Nguyen
    {
        "user_slug": "sophia-nguyen",
        "state": "FL",
        "license_type": "MD",
        "issue": (2020, 1, 14),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Pediatric endocrinology clinic",
        },
    },
    {
        "user_slug": "sophia-nguyen",
        "state": "GA",
        "license_type": "MD",
        "issue": (2019, 9, 30),
        "status": "inactive",
        "metadata": {
            "status_detail": "converted_to_voluntary_inactive",
            "notes": "Relocated outside state; license kept inactive",
        },
    },
    {
        "user_slug": "sophia-nguyen",
        "state": "AL",
        "license_type": "MD",
        "issue": (2017, 6, 2),
        "status": "expired",
        "metadata": {
            "status_detail": "expired_2021",
            "reinstatement_steps": ["Overdue renewal fee", "CME attestation"],
        },
    },
    {
        "user_slug": "sophia-nguyen",
        "state": "SC",
        "license_type": "MD",
        "issue": (2022, 4, 5),
        "status": "active",
        "metadata": {
            "practice_setting": "Telehealth specialist",
        },
    },
    # James Walker
    {
        "user_slug": "james-walker",
        "state": "IL",
        "license_type": "MD",
        "issue": (2018, 3, 3),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Trauma surgery service",
        },
    },
    {
        "user_slug": "james-walker",
        "state": "WI",
        "license_type": "MD",
        "issue": (2019, 7, 21),
        "status": "active",
        "metadata": {
            "practice_setting": "Academic outreach",
        },
    },
    {
        "user_slug": "james-walker",
        "state": "IN",
        "license_type": "MD",
        "issue": (2016, 11, 29),
        "status": "inactive",
        "metadata": {
            "status_detail": "inactive_request_approved",
            "notes": "Inactive pending transition to Indiana facility",
        },
    },
    # Isabella Rossi
    {
        "user_slug": "isabella-rossi",
        "state": "MA",
        "license_type": "MD",
        "issue": (2019, 5, 24),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Academic medical center",
        },
    },
    {
        "user_slug": "isabella-rossi",
        "state": "NH",
        "license_type": "MD",
        "issue": (2020, 8, 19),
        "status": "active",
        "metadata": {
            "practice_setting": "Tele-neurology coverage",
        },
    },
    {
        "user_slug": "isabella-rossi",
        "state": "VT",
        "license_type": "MD",
        "issue": (2015, 1, 7),
        "status": "expired",
        "metadata": {
            "status_detail": "expired_2020",
            "reinstatement_steps": ["Submit CME log", "Board interview"],
        },
    },
    # Mohamed Ali
    {
        "user_slug": "mohamed-ali",
        "state": "MI",
        "license_type": "MD",
        "issue": (2017, 2, 14),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Behavioral health services",
        },
    },
    {
        "user_slug": "mohamed-ali",
        "state": "OH",
        "license_type": "MD",
        "issue": (2021, 6, 9),
        "status": "active",
        "metadata": {
            "practice_setting": "Regional telepsychiatry network",
        },
    },
    {
        "user_slug": "mohamed-ali",
        "state": "KY",
        "license_type": "MD",
        "issue": (2018, 10, 3),
        "status": "suspended",
        "metadata": {
            "status_detail": "pending_compliance_plan",
            "suspension_notice": "Awaiting documentation for supervision update",
        },
    },
    {
        "user_slug": "mohamed-ali",
        "state": "WV",
        "license_type": "MD",
        "issue": (2022, 2, 25),
        "status": "active",
        "metadata": {
            "practice_setting": "Telepsychiatry coverage",
        },
    },
    # Elena Petrova
    {
        "user_slug": "elena-petrova",
        "state": "VA",
        "license_type": "MD",
        "issue": (2018, 9, 17),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Academic medical center",
        },
    },
    {
        "user_slug": "elena-petrova",
        "state": "MD",
        "license_type": "MD",
        "issue": (2020, 4, 6),
        "status": "active",
        "metadata": {
            "practice_setting": "Perinatal telehealth program",
        },
    },
    {
        "user_slug": "elena-petrova",
        "state": "DC",
        "license_type": "MD",
        "issue": (2021, 7, 13),
        "status": "active",
        "metadata": {
            "practice_setting": "Regional maternal medicine consults",
        },
    },
    {
        "user_slug": "elena-petrova",
        "state": "DE",
        "license_type": "MD",
        "issue": (2016, 5, 18),
        "status": "expired",
        "metadata": {
            "status_detail": "expired_2020",
            "reinstatement_steps": ["Board CME audit", "Renewal fee"],
        },
    },
    # Lucas Martinez
    {
        "user_slug": "lucas-martinez",
        "state": "AZ",
        "license_type": "DO",
        "issue": (2019, 2, 2),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Oncology group practice",
        },
    },
    {
        "user_slug": "lucas-martinez",
        "state": "UT",
        "license_type": "DO",
        "issue": (2021, 9, 9),
        "status": "active",
        "metadata": {
            "practice_setting": "Mountain region outreach",
        },
    },
    {
        "user_slug": "lucas-martinez",
        "state": "CO",
        "license_type": "DO",
        "issue": (2016, 12, 5),
        "status": "inactive",
        "metadata": {
            "status_detail": "inactive_voluntary",
            "notes": "Inactive while relocating to Arizona",
        },
    },
    # Danielle Sanders
    {
        "user_slug": "danielle-sanders",
        "state": "NC",
        "license_type": "PA",
        "issue": (2020, 5, 27),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Internal medicine service",
        },
    },
    {
        "user_slug": "danielle-sanders",
        "state": "TN",
        "license_type": "PA",
        "issue": (2021, 3, 15),
        "status": "active",
        "metadata": {
            "practice_setting": "Hospitalist night coverage",
        },
    },
    {
        "user_slug": "danielle-sanders",
        "state": "VA",
        "license_type": "PA",
        "issue": (2018, 8, 1),
        "status": "inactive",
        "metadata": {
            "status_detail": "inactive_pending",
            "notes": "Will reactivate once transfer approved",
        },
    },
    # Victoria Hughes
    {
        "user_slug": "victoria-hughes",
        "state": "MN",
        "license_type": "NP",
        "issue": (2019, 11, 4),
        "status": "active",
        "metadata": {
            "status_detail": "primary_license",
            "practice_setting": "Primary care network",
        },
    },
    {
        "user_slug": "victoria-hughes",
        "state": "ND",
        "license_type": "NP",
        "issue": (2021, 1, 22),
        "status": "active",
        "metadata": {
            "practice_setting": "Telehealth coverage",
        },
    },
    {
        "user_slug": "victoria-hughes",
        "state": "SD",
        "license_type": "NP",
        "issue": (2017, 7, 30),
        "status": "inactive",
        "metadata": {
            "status_detail": "inactive_voluntary",
            "notes": "Inactive during transition to North Dakota practice",
        },
    },
]


def _build_licenses(slug_to_user: Dict[str, str]) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    payloads: List[Dict[str, object]] = []
    context: List[Dict[str, object]] = []
    for idx, blueprint in enumerate(LICENSE_BLUEPRINTS, start=1):
        user_slug = str(blueprint["user_slug"])
        user_id = slug_to_user[user_slug]
        state = str(blueprint["state"])
        license_type = str(blueprint["license_type"])
        issue_tuple = blueprint["issue"]
        issue_date = date(issue_tuple[0], issue_tuple[1], issue_tuple[2])
        renewal_months = _state_cycle_months(state)
        expiration_date = _add_months(issue_date, renewal_months)
        license_number = _format_license_number(state, idx, license_type)
        status = str(blueprint["status"])
        metadata = dict(blueprint.get("metadata", {}))
        metadata.setdefault("cme_hours_required", _state_cme_hours(state))
        metadata.setdefault("grace_period_days", _state_grace_days(state))

        if status == "active":
            while expiration_date <= REFERENCE_DATE:
                issue_date = _add_months(issue_date, renewal_months)
                expiration_date = _add_months(expiration_date, renewal_months)

        record = {
            "id": str(uuid.uuid5(UUID_NAMESPACE, f"license:{user_slug}:{state}:{idx}")),
            "user_id": user_id,
            "state": state,
            "license_number": license_number,
            "license_type": license_type,
            "issue_date": issue_date,
            "expiration_date": expiration_date,
            "status": status,
            "renewal_cycle_months": renewal_months,
            "license_metadata": metadata,
        }
        payloads.append(record)
        context.append(
            {
                "user_slug": user_slug,
                "user_id": user_id,
                "state": state,
                "status": status,
                "license_type": license_type,
                "renewal_cycle_months": renewal_months,
            }
        )
    return payloads, context


ACTIVITY_LIBRARY: List[Dict[str, object]] = [
    {
        "title": "Pain Management and Opioid Prescribing",
        "category": "Pain Management",
        "activity_type": "Online Course",
        "provider": "American Medical Association",
        "base_credits": 3.5,
        "delivery_mode": "self-paced",
        "tags": ["opioids", "pain", "compliance"],
    },
    {
        "title": "Cultural Competency in Clinical Practice",
        "category": "Cultural Competency",
        "activity_type": "Workshop",
        "provider": "Stanford CME",
        "base_credits": 2.0,
        "delivery_mode": "live",
        "tags": ["equity", "communication"],
    },
    {
        "title": "Ethics in Telemedicine",
        "category": "Ethics",
        "activity_type": "Self-Study",
        "provider": "Mayo Clinic CME",
        "base_credits": 1.5,
        "delivery_mode": "self-paced",
        "tags": ["telehealth", "policy"],
    },
    {
        "title": "Telehealth Best Practices Summit",
        "category": "Telehealth",
        "activity_type": "Conference",
        "provider": "Cleveland Clinic",
        "base_credits": 4.0,
        "delivery_mode": "live",
        "tags": ["virtual-care", "compliance"],
    },
    {
        "title": "Clinical Updates in Cardiology",
        "category": "Clinical",
        "activity_type": "Live Course",
        "provider": "American College of Cardiology",
        "base_credits": 3.0,
        "delivery_mode": "live",
        "tags": ["cardiology", "evidence-based"],
    },
    {
        "title": "Leadership in Healthcare Delivery",
        "category": "Leadership",
        "activity_type": "Workshop",
        "provider": "Johns Hopkins CME",
        "base_credits": 2.5,
        "delivery_mode": "live",
        "tags": ["leadership", "management"],
    },
    {
        "title": "Behavioral Health and Suicide Prevention",
        "category": "Mental Health",
        "activity_type": "Online Course",
        "provider": "American Psychiatric Association",
        "base_credits": 3.0,
        "delivery_mode": "self-paced",
        "tags": ["mental-health", "suicide-prevention"],
    },
    {
        "title": "Pediatric Emergency Medicine Review",
        "category": "Clinical",
        "activity_type": "Conference",
        "provider": "American Academy of Pediatrics",
        "base_credits": 4.5,
        "delivery_mode": "live",
        "tags": ["pediatrics", "emergency"],
    },
    {
        "title": "Infection Control for Outpatient Clinics",
        "category": "Infection Control",
        "activity_type": "Online Course",
        "provider": "Centers for Disease Control and Prevention",
        "base_credits": 2.0,
        "delivery_mode": "self-paced",
        "tags": ["infection-control"],
    },
    {
        "title": "Implicit Bias and Health Equity",
        "category": "Cultural Competency",
        "activity_type": "Workshop",
        "provider": "Harvard Medical School CME",
        "base_credits": 2.5,
        "delivery_mode": "live",
        "tags": ["implicit-bias", "equity"],
    },
    {
        "title": "Controlled Substance Prescribing",
        "category": "Opioid Prescribing",
        "activity_type": "Self-Study",
        "provider": "DEA Diversion Control Division",
        "base_credits": 2.0,
        "delivery_mode": "self-paced",
        "tags": ["controlled-substances"],
    },
    {
        "title": "Quality Improvement Bootcamp",
        "category": "Quality Improvement",
        "activity_type": "Workshop",
        "provider": "Institute for Healthcare Improvement",
        "base_credits": 3.0,
        "delivery_mode": "live",
        "tags": ["quality", "process"],
    },
    {
        "title": "Telehealth Regulatory Compliance",
        "category": "Telehealth",
        "activity_type": "Self-Study",
        "provider": "American Telemedicine Association",
        "base_credits": 1.5,
        "delivery_mode": "self-paced",
        "tags": ["telehealth", "regulation"],
    },
    {
        "title": "Women's Health Symposium",
        "category": "Clinical",
        "activity_type": "Conference",
        "provider": "American College of Obstetricians and Gynecologists",
        "base_credits": 3.5,
        "delivery_mode": "live",
        "tags": ["obgyn", "women-health"],
    },
    {
        "title": "Advanced Neurology Grand Rounds",
        "category": "Clinical",
        "activity_type": "Grand Rounds",
        "provider": "Massachusetts General Hospital",
        "base_credits": 1.0,
        "delivery_mode": "live",
        "tags": ["neurology", "grand-rounds"],
    },
    {
        "title": "Ethical Decision-Making Workshop",
        "category": "Ethics",
        "activity_type": "Workshop",
        "provider": "Cleveland Clinic",
        "base_credits": 2.0,
        "delivery_mode": "live",
        "tags": ["ethics", "case-study"],
    },
    {
        "title": "Telepsychiatry Clinical Skills",
        "category": "Mental Health",
        "activity_type": "Online Course",
        "provider": "American Psychiatric Association",
        "base_credits": 2.5,
        "delivery_mode": "self-paced",
        "tags": ["telehealth", "mental-health"],
    },
    {
        "title": "Cardiovascular Imaging Advances",
        "category": "Clinical",
        "activity_type": "Live Course",
        "provider": "American Heart Association",
        "base_credits": 2.5,
        "delivery_mode": "live",
        "tags": ["cardiology", "imaging"],
    },
]


def _build_cme_activities(
    slug_to_user: Dict[str, str],
    licenses: Iterable[Dict[str, object]],
) -> List[Dict[str, object]]:
    activities: List[Dict[str, object]] = []
    library_size = len(ACTIVITY_LIBRARY)
    user_profile_lookup = {profile["slug"]: profile for profile in USER_PROFILES}

    for index, license_ctx in enumerate(licenses):
        user_slug = license_ctx["user_slug"]
        user_id = license_ctx["user_id"]
        state = license_ctx["state"]
        license_status = license_ctx["status"]
        profile = user_profile_lookup[user_slug]

        for slot in range(3):
            template = ACTIVITY_LIBRARY[(index * 3 + slot) % library_size]
            year = 2023 + ((index + slot) % 3)
            month = ((index * 2 + slot * 3) % 12) + 1
            day = min(5 + ((index + slot) % 20), 28)
            completion_date = date(year, month, day).isoformat()
            credits = round(template["base_credits"] + 0.25 * ((index + slot) % 4), 1)

            activity_state = state if slot < 2 else None
            state_suffix = state if activity_state else "Multi-State"
            title = f"{template['title']} ({state_suffix} {year})"
            activity_id = str(
                uuid.uuid5(
                    UUID_NAMESPACE,
                    f"activity:{user_slug}:{state}:{index}:{slot}",
                )
            )
            certificate_url = f"https://credentialmate.dev/certificates/{activity_id}.pdf"

            notes = (
                f"{profile['first_name']} {profile['last_name']} completed this "
                f"{template['activity_type'].lower()} for {state} renewal requirements."
            )
            if not activity_state:
                notes = (
                    f"{profile['first_name']} uses this activity for multi-state CME credit "
                    "tracking."
                )

            activities.append(
                {
                    "id": activity_id,
                    "user_id": user_id,
                    "title": title,
                    "provider": template["provider"],
                    "activity_type": template["activity_type"],
                    "category": template["category"],
                    "credits": credits,
                    "completion_date": completion_date,
                    "state": activity_state,
                    "certificate_url": certificate_url,
                    "notes": notes,
                    "cme_metadata": {
                        "delivery_mode": template["delivery_mode"],
                        "focus_areas": template["tags"],
                        "license_status_at_completion": license_status,
                        "hours_reported": credits,
                    },
                }
            )
    return activities


DEFAULT_USERS, _USER_SLUG_TO_ID = _build_users()
DEFAULT_LICENSES, _LICENSE_CONTEXT = _build_licenses(_USER_SLUG_TO_ID)
DEFAULT_CME_ACTIVITIES = _build_cme_activities(_USER_SLUG_TO_ID, _LICENSE_CONTEXT)
