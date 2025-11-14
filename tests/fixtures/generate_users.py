#!/usr/bin/env python3
"""
Generate fake users for CredentialMate testing.

Usage:
    python generate_users.py --count 100 --output ../../seed_data/users.json

All generated data is fake and for testing only.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

try:
    from faker import Faker
except ImportError as exc:  # pragma: no cover - dependency guard
    print("ERROR: Faker library is required. Install with `pip install faker`.", file=sys.stderr)
    raise SystemExit(1) from exc


LOGGER = logging.getLogger("credentialmate.fixtures.users")


@dataclass(frozen=True)
class RoleDistribution:
    providers: float = 0.80
    admins: float = 0.15
    delegates: float = 0.05

    def counts(self, total: int) -> Dict[str, int]:
        """Calculate integer counts per role while preserving totals."""
        if total < 0:
            raise ValueError("Total user count must be non-negative")
        base = {
            "provider": int(total * self.providers),
            "admin": int(total * self.admins),
        }
        assigned = base["provider"] + base["admin"]
        base["delegate"] = max(total - assigned, 0)
        # Adjust for rounding differences to match total precisely
        while sum(base.values()) < total:
            base["provider"] += 1
        while sum(base.values()) > total and base["delegate"] > 0:
            base["delegate"] -= 1
        return base


def configure_logging(verbose: bool) -> None:
    """Configure module-level logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def generate_user(fake: Faker, role: str) -> Dict[str, Any]:
    """Generate a single fake user record."""
    profile_specialties = [
        "Family Medicine",
        "Internal Medicine",
        "Pediatrics",
        "General Surgery",
        "Psychiatry",
        "Emergency Medicine",
    ]
    return {
        "email": fake.unique.email(domain="example.test"),
        "first_name": fake.first_name(),
        "last_name": fake.last_name(),
        "npi": str(fake.random_number(digits=10, fix_len=True)),
        "role": role,
        "phone": fake.phone_number(),
        "address": {
            "street": fake.street_address(),
            "city": fake.city(),
            "state": fake.state_abbr(include_territories=False),
            "zip": fake.zipcode(),
        },
        "created_at": fake.iso8601(),
        "is_active": True,
        "metadata": {
            "specialty": fake.random_element(profile_specialties),
            "years_in_practice": fake.random_int(min=1, max=40),
        },
    }


def write_output(path: Path, payload: Dict[str, Any]) -> None:
    """Write generated payload to disk with basic error handling."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2)
            stream.write("\n")
    except OSError as exc:
        LOGGER.error("Failed to write fixture file %s: %s", path, exc)
        raise


def parse_args(argv: List[str]) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description="Generate fake CredentialMate user fixtures.")
    parser.add_argument("--count", type=int, default=100, help="Number of users to generate (default: 100)")
    parser.add_argument("--output", default="users.json", help="Destination JSON file path")
    parser.add_argument("--seed", type=int, help="Optional random seed for deterministic data")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging output")
    return parser.parse_args(argv)


def main(argv: List[str]) -> int:
    """Generate user fixtures and persist them to disk."""
    args = parse_args(argv)
    configure_logging(args.verbose)

    if args.count < 1:
        LOGGER.error("User count must be at least 1 (received %s)", args.count)
        return 1

    fake = Faker("en_US")
    if args.seed is not None:
        LOGGER.debug("Using random seed: %s", args.seed)
        Faker.seed(args.seed)
        fake.seed_instance(args.seed)

    distribution = RoleDistribution()
    try:
        counts = distribution.counts(args.count)
    except ValueError as exc:
        LOGGER.error("Invalid configuration: %s", exc)
        return 1

    LOGGER.info(
        "Generating %s users -> providers: %s, admins: %s, delegates: %s",
        args.count,
        counts["provider"],
        counts["admin"],
        counts["delegate"],
    )

    users: List[Dict[str, Any]] = []
    for role, total in counts.items():
        for _ in range(total):
            users.append(generate_user(fake, role))

    output = {
        "users": users,
        "metadata": {
            "total_count": len(users),
            "generated_at": fake.iso8601(),
            "note": "FAKE DATA - FOR TESTING ONLY",
        },
    }

    try:
        write_output(Path(args.output), output)
    except OSError:
        return 1

    LOGGER.info("Generated %s fake users -> %s", len(users), args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
