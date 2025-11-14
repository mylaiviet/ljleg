#!/usr/bin/env python3
"""
TDD Workflow Enforcement Pre-Commit Hook

Prevents commits to production code without corresponding TDD phase logs.
Enforces the Red-Green-Refactor workflow for all feature/bug work.

Usage:
    pre-commit hook (automatic via .pre-commit-config.yaml)
    Manual: python scripts/enforce_tdd_workflow.py <changed_files>

Exit Codes:
    0 - TDD workflow followed or not applicable
    1 - TDD workflow violated (blocks commit)
"""

import os
import sys
import json
import csv
from pathlib import Path
from datetime import datetime, timedelta

# Project root
PROJECT_ROOT = Path(__file__).parent.parent

# TDD state file
TDD_STATE_FILE = PROJECT_ROOT / ".tdd_reports" / "tdd_phase_state.json"

# TASKS.md file
TASKS_FILE = PROJECT_ROOT / "TASKS.md"

# TRACKERS.csv file
TRACKERS_FILE = PROJECT_ROOT / ".orchestration" / "TRACKERS.csv"


def is_test_file(filepath: str) -> bool:
    """Check if file is a test file"""
    return "test_" in filepath or "_test.py" in filepath or "/tests/" in filepath


def is_production_code(filepath: str) -> bool:
    """Check if file is production code (not test, not script)"""
    # Exclude test files
    if is_test_file(filepath):
        return False

    # Exclude scripts, migrations, config
    excluded_patterns = [
        "/scripts/",
        "/migrations/",
        "/alembic/",
        "config.py",
        "settings.py",
        "__init__.py"
    ]

    for pattern in excluded_patterns:
        if pattern in filepath:
            return False

    # Include backend application code
    if "backend/app/" in filepath and filepath.endswith(".py"):
        return True

    return False


def get_recent_tdd_activity() -> dict:
    """Check if TDD phases have been logged recently (within last 24 hours)"""
    if not TDD_STATE_FILE.exists():
        return {"has_activity": False, "phase": None, "timestamp": None}

    try:
        with open(TDD_STATE_FILE, "r") as f:
            state = json.load(f)

        # Check last update timestamp
        last_update = state.get("last_update")
        if not last_update:
            return {"has_activity": False, "phase": None, "timestamp": None}

        # Parse timestamp
        last_update_dt = datetime.fromisoformat(last_update)
        now = datetime.now()

        # Check if within last 24 hours
        time_since_update = now - last_update_dt
        if time_since_update > timedelta(hours=24):
            return {"has_activity": False, "phase": None, "timestamp": last_update}

        # Get current phase
        current_phase = state.get("phase", "UNKNOWN")

        return {
            "has_activity": True,
            "phase": current_phase,
            "timestamp": last_update,
            "time_since": str(time_since_update)
        }

    except Exception as e:
        print(f"⚠️  Warning: Could not read TDD state: {e}")
        return {"has_activity": False, "phase": None, "timestamp": None}


def check_active_session() -> bool:
    """Check if there's an active session in SESSIONS.csv"""
    sessions_file = PROJECT_ROOT / ".orchestration" / "SESSIONS.csv"

    if not sessions_file.exists():
        return False

    try:
        with open(sessions_file, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Check if session is Active
                if row.get("Status") == "Active":
                    return True
        return False
    except Exception as e:
        print(f"⚠️  Warning: Could not read SESSIONS.csv: {e}")
        return False


def check_recent_trackers() -> bool:
    """Check if there are recent trackers (within last 7 days)"""
    if not TRACKERS_FILE.exists():
        return False

    try:
        with open(TRACKERS_FILE, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            now = datetime.now()

            for row in reader:
                created_at = row.get("Created_At")
                if not created_at:
                    continue

                # Parse timestamp
                try:
                    created_dt = datetime.fromisoformat(created_at)
                    time_since = now - created_dt

                    # Check if within last 7 days
                    if time_since < timedelta(days=7):
                        return True
                except ValueError:
                    continue

        return False
    except Exception as e:
        print(f"⚠️  Warning: Could not read TRACKERS.csv: {e}")
        return False


def main():
    """Main enforcement logic"""
    # Get changed files from arguments
    changed_files = sys.argv[1:]

    if not changed_files:
        # No files to check
        sys.exit(0)

    # Filter for production code files
    production_files = [f for f in changed_files if is_production_code(f)]

    if not production_files:
        # No production code changes, allow commit
        print("✅ No production code changes detected")
        sys.exit(0)

    print(f"\n🔍 Checking TDD workflow for {len(production_files)} production file(s)...")
    for f in production_files:
        print(f"   - {f}")

    # Check for TDD activity
    tdd_activity = get_recent_tdd_activity()

    # Check for active session
    has_active_session = check_active_session()

    # Check for recent trackers
    has_recent_trackers = check_recent_trackers()

    # Determine if TDD workflow was followed
    workflow_followed = False

    if tdd_activity["has_activity"]:
        print(f"✅ TDD activity detected: Phase {tdd_activity['phase']}")
        print(f"   Last update: {tdd_activity['timestamp']}")
        print(f"   Time since: {tdd_activity.get('time_since', 'unknown')}")
        workflow_followed = True

    if has_active_session:
        print("✅ Active session detected in SESSIONS.csv")
        workflow_followed = True

    if has_recent_trackers:
        print("✅ Recent tracker activity detected")
        workflow_followed = True

    # If no TDD workflow evidence, block commit
    if not workflow_followed:
        print("\n❌ TDD WORKFLOW VIOLATION DETECTED")
        print("\n" + "="*70)
        print("🚨 COMMIT BLOCKED: Production code changes without TDD workflow")
        print("="*70)
        print("\nYou are attempting to commit production code changes without")
        print("following the mandatory TDD workflow.")
        print("\nRequired steps BEFORE committing production code:")
        print("  1. Start a session: /start")
        print("  2. View TDD dashboard: python scripts/tdd_dashboard.py --open")
        print("  3. Write failing tests FIRST (RED phase)")
        print("  4. Log RED phase: /phase")
        print("  5. Implement code to pass tests (GREEN phase)")
        print("  6. Log GREEN phase: /phase")
        print("  7. Refactor code (REFACTOR phase)")
        print("  8. Log REFACTOR phase: /phase")
        print("\nTo fix this:")
        print("  - Run '/start' to begin a tracked session")
        print("  - Run '/tdd' to view test dashboard")
        print("  - Write tests BEFORE production code")
        print("  - Use '/phase' to log TDD phase transitions")
        print("\nTo bypass this check (NOT RECOMMENDED):")
        print("  git commit --no-verify")
        print("="*70)
        sys.exit(1)

    print("\n✅ TDD workflow followed - commit allowed")
    sys.exit(0)


if __name__ == "__main__":
    main()
