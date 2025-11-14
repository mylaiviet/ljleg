#!/usr/bin/env python3
"""
Generate fake CME activity fixtures for CredentialMate testing.

Usage:
    python generate_activities.py --count 500 --output ../../seed_data/activities.json

All generated data is fake and for testing only.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence

try:
    from faker import Faker
except ImportError as exc:  # pragma: no cover - dependency guard
    print("ERROR: Faker library is required. Install with `pip install faker`.", file=sys.stderr)
    raise SystemExit(1) from exc


LOGGER = logging.getLogger("credentialmate.fixtures.activities")

CATEGORIES = [
    "General",
    "Pain Management",
    "Ethics",
    "Cultural Competency",
    "Opioid Prescribing",
    "Geriatrics",
    "Patient Safety",
    "Telehealth",
]

COURSE_TYPES = [
    "Live Course",
    "Online Webinar",
    "Conference",
    "Journal Article",
    "Self-Study",
    "Virtual Workshop",
]

ACCREDITATION_TYPES = [
    "AMA PRA Category 1",
    "AAFP Prescribed",
    "AOA Category 1",
    "ACCME Accredited",
]


def configure_logging(verbose: bool) -> None:
    """Configure logging output for the script."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def load_state_codes(source_path: str | None) -> List[str]:
    """Load state codes from requirements JSON if provided."""
    if not source_path:
        return []

    path = Path(source_path)
    if not path.exists():
        LOGGER.warning("State source %s not found. Falling back to Faker state abbreviations.", source_path)
        return []

    try:
        with path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        LOGGER.warning("Unable to read state source %s (%s). Falling back to Faker.", source_path, exc)
        return []

    states = [item["state_code"] for item in data.get("states", []) if "state_code" in item]
    LOGGER.debug("Loaded %s state codes from %s", len(states), source_path)
    return states


def random_hours(fake: Faker, minimum: float, maximum: float) -> float:
    """Generate a CME hour value rounded to the nearest tenth."""
    value = fake.random.uniform(minimum, maximum)
    return round(value, 1)


def generate_activity(fake: Faker, state_codes: Sequence[str], *, user_id: int | None = None) -> Dict[str, Any]:
    """Generate a single fake CME activity record."""
    activity_date = fake.date_between(start_date="-2y", end_date="today")
    state_reported = (
        fake.random_element(state_codes) if state_codes else fake.state_abbr(include_territories=False)
    )

    return {
        "user_id": user_id or fake.random_int(min=1, max=100),
        "course_name": f"{fake.catch_phrase()} Medical Program",
        "provider": fake.company(),
        "activity_date": activity_date.isoformat(),
        "hours": random_hours(fake, minimum=0.5, maximum=20.0),
        "category": fake.random_element(CATEGORIES),
        "course_type": fake.random_element(COURSE_TYPES),
        "accreditation_type": fake.random_element(ACCREDITATION_TYPES),
        "state_reported_to": state_reported,
        "certificate_url": None,
        "notes": fake.sentence(nb_words=12),
        "created_at": fake.iso8601(),
        "metadata": {
            "delivery_format": fake.random_element(["Live", "On-Demand", "Hybrid"]),
            "note": "FAKE DATA - FOR TESTING ONLY",
        },
    }


def write_output(path: Path, payload: Dict[str, Any]) -> None:
    """Persist generated activities to the specified location."""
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
    parser = argparse.ArgumentParser(description="Generate fake CME activity fixtures.")
    parser.add_argument("--count", type=int, default=500, help="Number of activities to generate (default: 500)")
    parser.add_argument("--output", default="activities.json", help="Destination JSON file path")
    parser.add_argument(
        "--state-source",
        help="Optional path to state requirements JSON to align reported states (default: Faker random states)",
    )
    parser.add_argument("--seed", type=int, help="Optional random seed for deterministic data")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging output")
    return parser.parse_args(argv)


def main(argv: List[str]) -> int:
    """Entry point for activity generation."""
    args = parse_args(argv)
    configure_logging(args.verbose)

    if args.count < 1:
        LOGGER.error("Activity count must be at least 1 (received %s)", args.count)
        return 1

    fake = Faker("en_US")
    if args.seed is not None:
        LOGGER.debug("Using random seed: %s", args.seed)
        Faker.seed(args.seed)
        fake.seed_instance(args.seed)

    state_codes = load_state_codes(args.state_source)

    suffix = f" using {len(state_codes)} state codes" if state_codes else ""
    LOGGER.info("Generating %s activities%s", args.count, suffix)
    activities: List[Dict[str, Any]] = [generate_activity(fake, state_codes) for _ in range(args.count)]

    payload = {
        "activities": activities,
        "metadata": {
            "total_count": len(activities),
            "generated_at": fake.iso8601(),
            "note": "FAKE DATA - FOR TESTING ONLY",
        },
    }

    try:
        write_output(Path(args.output), payload)
    except OSError:
        return 1

    LOGGER.info("Generated %s fake activities -> %s", len(activities), args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
