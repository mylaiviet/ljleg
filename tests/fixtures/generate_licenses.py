#!/usr/bin/env python3
"""
Generate fake medical license fixtures for CredentialMate testing.

Usage:
    python generate_licenses.py --count 200 --output ../../seed_data/licenses.json

All generated data is fake and for testing only.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections import OrderedDict
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List, Sequence

try:
    from faker import Faker
except ImportError as exc:  # pragma: no cover - dependency guard
    print("ERROR: Faker library is required. Install with `pip install faker`.", file=sys.stderr)
    raise SystemExit(1) from exc


LOGGER = logging.getLogger("credentialmate.fixtures.licenses")

DEFAULT_STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MO", "MS", "MT", "NC", "ND", "NE", "NH",
    "NJ", "NM", "NV", "NY", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV", "WY",
]


def configure_logging(verbose: bool) -> None:
    """Initialize logging outputs."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def load_state_codes(fake: Faker, source_path: str | None) -> List[str]:
    """Load state codes from JSON source or fall back to defaults."""
    if not source_path:
        return DEFAULT_STATES

    path = Path(source_path)
    if not path.exists():
        LOGGER.warning("State source %s not found. Using default state list.", source_path)
        return DEFAULT_STATES

    try:
        with path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        LOGGER.warning("Unable to read state source %s (%s). Using default list.", source_path, exc)
        return DEFAULT_STATES

    states = [item["state_code"] for item in data.get("states", []) if "state_code" in item]
    if not states:
        LOGGER.warning("State source %s did not contain codes. Using default list.", source_path)
        return DEFAULT_STATES

    LOGGER.debug("Loaded %s state codes from %s", len(states), source_path)
    return states


def random_status(fake: Faker) -> str:
    """Return a weighted random license status."""
    weights = OrderedDict(
        [
            ("active", 0.75),
            ("expired", 0.10),
            ("pending", 0.08),
            ("suspended", 0.04),
            ("inactive", 0.03),
        ]
    )
    return fake.random_element(elements=weights)


def generate_license(fake: Faker, state_codes: Sequence[str], *, user_id: int | None = None) -> Dict[str, Any]:
    """Generate a single fake medical license record."""
    state = fake.random_element(state_codes)
    issue_date = fake.date_between(start_date="-10y", end_date="-30d")
    renewal_cycle = fake.random_element([365, 730, 1095])
    expiration_date = issue_date + timedelta(days=renewal_cycle)

    license_types = ["MD", "DO", "APRN Collaborator", "Telemedicine Limited"]
    return {
        "user_id": user_id or fake.random_int(min=1, max=100),
        "state": state,
        "license_number": f"{state}-{fake.random_number(digits=7, fix_len=True)}",
        "license_type": fake.random_element(license_types),
        "status": random_status(fake),
        "issue_date": issue_date.isoformat(),
        "expiration_date": expiration_date.isoformat(),
        "is_primary": fake.boolean(chance_of_getting_true=35),
        "metadata": {
            "board_certified": fake.boolean(chance_of_getting_true=80),
            "specialty": fake.random_element(
                ["Family Medicine", "Internal Medicine", "Pediatrics", "Surgery", "Psychiatry", "Emergency Medicine"]
            ),
            "note": "FAKE DATA - FOR TESTING ONLY",
        },
    }


def write_output(path: Path, payload: Dict[str, Any]) -> None:
    """Persist generated licenses to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2)
            stream.write("\n")
    except OSError as exc:
        LOGGER.error("Failed to write fixture file %s: %s", path, exc)
        raise


def parse_args(argv: List[str]) -> argparse.Namespace:
    """Parse CLI arguments for license generation."""
    parser = argparse.ArgumentParser(description="Generate fake medical license fixtures.")
    parser.add_argument("--count", type=int, default=200, help="Number of license records to generate (default: 200)")
    parser.add_argument("--output", default="licenses.json", help="Destination JSON file path")
    parser.add_argument(
        "--state-source",
        help="Optional path to state requirements JSON to align license state codes (default: built-in list)",
    )
    parser.add_argument("--seed", type=int, help="Optional random seed for deterministic data")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging output")
    return parser.parse_args(argv)


def main(argv: List[str]) -> int:
    """Entry point for license generation."""
    args = parse_args(argv)
    configure_logging(args.verbose)

    if args.count < 1:
        LOGGER.error("License count must be at least 1 (received %s)", args.count)
        return 1

    fake = Faker("en_US")
    if args.seed is not None:
        LOGGER.debug("Using random seed: %s", args.seed)
        Faker.seed(args.seed)
        fake.seed_instance(args.seed)

    state_codes = load_state_codes(fake, args.state_source)

    LOGGER.info("Generating %s licenses using %s state codes", args.count, len(state_codes))
    licenses: List[Dict[str, Any]] = [generate_license(fake, state_codes) for _ in range(args.count)]

    payload = {
        "licenses": licenses,
        "metadata": {
            "total_count": len(licenses),
            "generated_at": fake.iso8601(),
            "note": "FAKE DATA - FOR TESTING ONLY",
        },
    }

    try:
        write_output(Path(args.output), payload)
    except OSError:
        return 1

    LOGGER.info("Generated %s fake licenses -> %s", len(licenses), args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
