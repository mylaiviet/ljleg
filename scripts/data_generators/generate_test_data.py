#!/usr/bin/env python3
"""
Generate deterministic CredentialMate fixtures for TDD scenarios.

The goal is to provide predictable datasets that make assertions trivial for
unit and integration tests. Each generator returns Python dictionaries that
mirror production schemas but uses fully fake data.

Usage examples:
    python scripts/seed_data/generate_test_data.py licenses --output seed_data/licenses_test.json
    python scripts/seed_data/generate_test_data.py users --pretty
    python scripts/seed_data/generate_test_data.py cme --stdout
"""

from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List


def generate_test_users_for_tdd() -> List[Dict[str, Any]]:
    """Return deterministic user fixtures aligned with DATABASE-SCHEMA.md."""
    today = date(2025, 1, 15)
    return [
        {
            "id": "test-user-alice",
            "npi": "1234567890",
            "email": "alice.provider@example.com",
            "hashed_password": "$2b$12$examplehashforaliceprovider",  # Not a real bcrypt hash
            "first_name": "Alice",
            "last_name": "Provider",
            "role": "provider",
            "is_active": True,
            "is_verified": True,
            "created_at": f"{today}T08:00:00Z",
            "updated_at": f"{today}T08:00:00Z",
        },
        {
            "id": "test-user-bob",
            "npi": "9876543210",
            "email": "bob.pending@example.com",
            "hashed_password": "$2b$12$examplehashforbobpending",
            "first_name": "Bob",
            "last_name": "Pending",
            "role": "provider",
            "is_active": True,
            "is_verified": False,
            "created_at": f"{today - timedelta(days=30)}T09:15:00Z",
            "updated_at": f"{today - timedelta(days=5)}T12:45:00Z",
        },
        {
            "id": "test-user-admin",
            "npi": "4444555566",
            "email": "admin@example.com",
            "hashed_password": "$2b$12$examplehashforadminuser",
            "first_name": "Casey",
            "last_name": "Admin",
            "role": "admin",
            "is_active": True,
            "is_verified": True,
            "created_at": f"{today - timedelta(days=120)}T10:20:00Z",
            "updated_at": f"{today - timedelta(days=1)}T16:05:00Z",
        },
    ]


def generate_test_licenses_for_tdd() -> List[Dict[str, Any]]:
    """
    Generate deterministic licenses for TDD assertions.

    Features:
    - Predictable IDs (test-license-{n})
    - Known states (CA, TX, NY, FL) to cover multiple compliance rules
    - Consistent expiration dates for future/past boundary checks
    - Edge cases: expired license, pending activation, suspended status
    """
    today = date(2025, 1, 15)
    return [
        {
            "id": "test-license-1",
            "user_id": "test-user-alice",
            "state": "CA",
            "license_number": "A123456",
            "license_type": "MD",
            "issue_date": str(today - timedelta(days=365 * 3)),
            "expiration_date": str(today + timedelta(days=365)),
            "status": "active",
            "renewal_cycle_months": 24,
        },
        {
            "id": "test-license-2",
            "user_id": "test-user-alice",
            "state": "TX",
            "license_number": "TX987654",
            "license_type": "MD",
            "issue_date": str(today - timedelta(days=365 * 5)),
            "expiration_date": str(today - timedelta(days=14)),
            "status": "expired",
            "renewal_cycle_months": 12,
        },
        {
            "id": "test-license-3",
            "user_id": "test-user-bob",
            "state": "NY",
            "license_number": "NY246810",
            "license_type": "DO",
            "issue_date": str(today - timedelta(days=365)),
            "expiration_date": str(today + timedelta(days=60)),
            "status": "active",
            "renewal_cycle_months": 36,
        },
        {
            "id": "test-license-4",
            "user_id": "test-user-bob",
            "state": "FL",
            "license_number": "FL112233",
            "license_type": "PA",
            "issue_date": str(today - timedelta(days=200)),
            "expiration_date": str(today + timedelta(days=10)),
            "status": "inactive",
            "renewal_cycle_months": 24,
        },
        {
            "id": "test-license-5",
            "user_id": "test-user-admin",
            "state": "WA",
            "license_number": "WA556677",
            "license_type": "MD",
            "issue_date": str(today - timedelta(days=365 * 8)),
            "expiration_date": str(today + timedelta(days=730)),
            "status": "suspended",
            "renewal_cycle_months": 24,
            "metadata": {
                "suspension_reason": "Audit pending verification",
                "reinstatement_eligibility": str(today + timedelta(days=90)),
            },
        },
    ]


def generate_test_cme_activities_for_tdd() -> List[Dict[str, Any]]:
    """Return CME activity fixtures covering state-specific and general credits."""
    today = date(2025, 1, 15)
    return [
        {
            "id": "test-cme-1",
            "user_id": "test-user-alice",
            "title": "California Opioid Stewardship",
            "provider": "CME Institute",
            "activity_type": "Course",
            "category": "pain_management",
            "credits": 4.0,
            "completion_date": str(today - timedelta(days=30)),
            "state": "CA",
            "notes": "Satisfies CA pain management requirement.",
        },
        {
            "id": "test-cme-2",
            "user_id": "test-user-alice",
            "title": "General Internal Medicine Review",
            "provider": "BoardVitals",
            "activity_type": "Self-Study",
            "category": "general",
            "credits": 20.0,
            "completion_date": str(today - timedelta(days=120)),
        },
        {
            "id": "test-cme-3",
            "user_id": "test-user-bob",
            "title": "Texas Ethics and Professional Responsibility",
            "provider": "Texas Medical Board",
            "activity_type": "Seminar",
            "category": "ethics",
            "credits": 2.0,
            "completion_date": str(today - timedelta(days=10)),
            "state": "TX",
        },
        {
            "id": "test-cme-4",
            "user_id": "test-user-bob",
            "title": "Telehealth Best Practices",
            "provider": "Online CME Hub",
            "activity_type": "Webinar",
            "category": "general",
            "credits": 3.5,
            "completion_date": str(today - timedelta(days=5)),
        },
        {
            "id": "test-cme-5",
            "user_id": "test-user-admin",
            "title": "Leadership for Medical Directors",
            "provider": "Leadership CME",
            "activity_type": "Conference",
            "category": "leadership",
            "credits": 6.0,
            "completion_date": str(today - timedelta(days=200)),
        },
    ]


DATASET_FACTORIES = {
    "users": generate_test_users_for_tdd,
    "licenses": generate_test_licenses_for_tdd,
    "cme": generate_test_cme_activities_for_tdd,
}


def serialise_dataset(dataset: Iterable[Dict[str, Any]], pretty: bool) -> str:
    indent = 2 if pretty else None
    return json.dumps(list(dataset), indent=indent)


def parse_cli(argv: List[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate deterministic CredentialMate fixtures for testing.")
    parser.add_argument(
        "fixture",
        choices=sorted(DATASET_FACTORIES.keys()),
        help="Which dataset to generate.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path to write JSON output.",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON output with indentation.",
    )
    parser.add_argument(
        "--stdout",
        action="store_true",
        help="Force printing JSON to stdout even when --output is provided.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    args = parse_cli(argv)
    factory = DATASET_FACTORIES[args.fixture]
    data = factory()
    payload = serialise_dataset(data, args.pretty)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
        print(f"✅ Generated {args.fixture} fixture → {args.output}")
        if not args.stdout:
            return 0

    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
