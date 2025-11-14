#!/usr/bin/env python3
"""
Pre-commit validation hook
Ensures an active session exists before allowing commits

Usage: Called by git pre-commit hook
Returns: 0 if session exists, 1 if blocked
"""

import csv
import sys
from pathlib import Path


def check_active_session() -> bool:
    """
    Check if there's an active (In Progress) session in SESSIONS.csv

    Returns:
        bool: True if active session exists, False otherwise
    """
    csv_path = Path('.orchestration/SESSIONS.csv')

    if not csv_path.exists():
        print("[ERROR] SESSIONS.csv not found")
        return False

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            sessions = list(reader)

        # Check for sessions with "In Progress" or "Active" status
        active_sessions = [
            s for s in sessions
            if s.get('Status', '').lower() in ['in progress', 'active', 'in_progress']
        ]

        return len(active_sessions) > 0

    except Exception as e:
        print(f"[ERROR] Failed to read SESSIONS.csv: {e}")
        return False


def main():
    """
    Main entry point for pre-commit hook
    """
    if check_active_session():
        # Active session exists, allow commit
        sys.exit(0)
    else:
        # No active session, block commit
        print("")
        print("=" * 70)
        print("COMMIT BLOCKED: No active session found")
        print("=" * 70)
        print("")
        print("You must start a session before committing:")
        print("  python scripts/credctl.py session start \"Session description\"")
        print("")
        print("Or use the /start slash command if available")
        print("")
        print("This ensures all work is properly tracked and documented.")
        print("=" * 70)
        print("")
        sys.exit(1)


if __name__ == '__main__':
    main()
